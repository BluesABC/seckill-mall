#!/usr/bin/env python3
"""Exercise the real Compose replacement/rollback using disposable containers."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import time
from unittest.mock import patch
import uuid

import deploy_release as release

APP = ("const fs=require('fs');"
       "if(!fs.existsSync('/fixture/sentinel'))fs.writeFileSync('/fixture/sentinel','retained');"
       "require('http').createServer((q,s)=>s.end('ok')).listen(3000,'127.0.0.1');")

def docker(*args):
    return subprocess.check_output(["docker", *args], text=True).strip()

def experiment(project, base_image):
    services = ("order","seckill") if project == "seckill-mall" else ("app","worker")
    revision = uuid.uuid4().hex + uuid.uuid4().hex[:8]
    prefix = "rollback-fixture-" + revision[:12]
    old_tag = prefix + ":old"
    good_tag = prefix + ":good"
    bad_tag = prefix + ":bad"
    created_tags = [old_tag, good_tag, bad_tag]
    container_id = None
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=prefix) as directory:
        root = Path(directory)
        compose = root/"compose.json"
        args = ["compose","-p",prefix,"-f",str(compose)]
        try:
            # Produce distinct image IDs without modifying or rebuilding the base image.
            container_id = docker("create",base_image,"node","-e",APP)
            for tag, bad in ((old_tag,0),(good_tag,0),(bad_tag,1)):
                docker("commit","--change",f"ENV FIXTURE_BAD={bad}",
                       "--change",f"LABEL fixture={tag}",container_id,tag)
            docker("rm",container_id)
            container_id = None
            config = {"services": {}, "volumes": {"data": {}}}
            for service in services:
                config["services"][service] = {
                    "image":old_tag,"user":"0:0","command":["node","-e",APP],
                    "network_mode":"none","mem_limit":"96m","pids_limit":64,
                    "volumes":["data:/fixture"],
                    "healthcheck":{"test":["CMD","node","-e","process.exit(Number(process.env.FIXTURE_BAD||0))"],
                                   "interval":"1s","timeout":"2s","retries":2}
                }
            compose.write_text(json.dumps(config),encoding="utf-8")
            docker(*args,"up","-d","--wait","--wait-timeout","30")
            old_id=docker("image","inspect",old_tag,"--format","{{.Id}}")
            images={}
            for service, tag in zip(services,(good_tag,bad_tag)):
                target=f"{project}-release-{service}:{revision}"
                docker("tag",tag,target)
                created_tags.append(target)
                images[service]=target
                created_tags.append(f"{project}-rollback-{service}:{revision}")
            manifest={"project":project,"revision":revision,"images":images,
                      "migrations":{"fixture":"verified"},"transport":"registry",
                      "registry_images":dict(images)}
            incoming=root/"incoming"/project/revision
            incoming.mkdir(parents=True)
            (incoming/"release.json").write_text(json.dumps(manifest),encoding="utf-8")
            # The registry and schema preflight are separately tested. Only their data sources
            # are substituted here; production replacement, wait, and rollback run real Docker.
            with patch.object(release,"SERVICES",{project:list(services)}), \
                 patch.object(release,"applied_migrations",return_value=manifest["migrations"]), \
                 patch.object(release,"service_config",return_value=(["docker",*args],old_id)), \
                 patch.object(release,"pull_registry"):
                try:
                    release.deploy(project,revision,root)
                except RuntimeError as error:
                    if "rollback attempted" not in str(error):
                        raise
                else:
                    raise AssertionError("Unhealthy candidate did not fail")
            result=json.loads((root/"releases"/f"{project}-{revision}"/"result.json").read_text())
            assert result["status"]=="failed" and result["rollback_failed"]==[], result
            for service in services:
                instance=docker(*args,"ps","-q",service)
                actual=docker("inspect",instance,"--format","{{.Image}} {{.State.Health.Status}}")
                assert actual==old_id+" healthy", (service,actual)
                assert docker("exec",instance,"cat","/fixture/sentinel")=="retained"
            print(json.dumps({"project":project,"rollback":"passed","restored":list(services),
                              "volume":"retained","elapsed_seconds":round(time.monotonic()-start,2)}),flush=True)
        finally:
            if compose.exists():
                subprocess.run(["docker",*args,"down","-v","--remove-orphans"],check=True,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            if container_id:
                subprocess.run(["docker","rm",container_id],check=True,stdout=subprocess.DEVNULL)
            for tag in created_tags:
                subprocess.run(["docker","image","rm",tag],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("project",choices=("seckill-mall","learning-workbench"))
    parser.add_argument("--base-image",default="node:24-bookworm-slim")
    args=parser.parse_args()
    experiment(args.project,args.base_image)
