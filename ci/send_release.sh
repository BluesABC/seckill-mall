#!/usr/bin/env bash
# 仅在受信任main发布作业中运行；SSH主机公钥固定，拒绝密码与未知主机。
set -euo pipefail
project="$1"
[[ "$project" == seckill-mall || "$project" == learning-workbench ]]
[[ "$GITHUB_SHA" =~ ^[0-9a-f]{40}$ ]]
[[ "$DEPLOY_USER" =~ ^[a-z][a-z0-9-]+$ ]]
[[ "$DEPLOY_HOST" =~ ^[a-zA-Z0-9.-]+$ ]]
[[ "$DEPLOY_PORT" =~ ^[0-9]+$ ]]
umask 077
mkdir -p "$HOME/.ssh"
printf '%s\n' "$DEPLOY_SSH_KEY" > "$HOME/.ssh/deploy_key"
printf '%s\n' "$DEPLOY_KNOWN_HOSTS" > "$HOME/.ssh/known_hosts"
trap 'rm -f "$HOME/.ssh/deploy_key" build/release/images.tar.gz' EXIT
files=(build/release/release.json)
transport="$(python3 -c 'import json; print(json.load(open("build/release/release.json")).get("transport","bundle"))')"
if [[ "$transport" == bundle ]]; then
  openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -in build/release/images.tar.gz.enc -out build/release/images.tar.gz -pass env:RELEASE_BUNDLE_KEY
  files+=(build/release/images.tar.gz)
elif [[ "$transport" != registry ]]; then
  exit 2
fi
target="/var/lib/project-deploy/incoming/$project/$GITHUB_SHA"
options=(-i "$HOME/.ssh/deploy_key" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -o ConnectTimeout=20)
ssh "${options[@]}" -p "$DEPLOY_PORT" "$DEPLOY_USER@$DEPLOY_HOST" "mkdir -m 700 -p '$target'"
scp "${options[@]}" -P "$DEPLOY_PORT" "${files[@]}" "$DEPLOY_USER@$DEPLOY_HOST:$target/"
ssh "${options[@]}" -p "$DEPLOY_PORT" "$DEPLOY_USER@$DEPLOY_HOST" "status=0; sudo -n /usr/local/lib/project-deploy.py '$project' '$GITHUB_SHA' || status=\$?; rm -f '$target/images.tar.gz'; exit \$status"
