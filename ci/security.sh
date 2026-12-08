#!/usr/bin/env bash
# 固定扫描器版本；PR扫描工作树，不向PR提供任何生产Secret。
set -euo pipefail
if [[ "${1:-}" != images ]]; then
  docker run --rm -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:b109bc5f8f76a38196a3e413704fc5b9e3c32360bce4e4b603bd6f45b3721dbb dir /repo --redact --exit-code 1
else
  shift
  for image in "$@"; do
    docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "$HOME/.cache/trivy:/root/.cache/" aquasec/trivy:0.77.0 image --exit-code 1 --severity CRITICAL --ignore-unfixed --no-progress "$image"
  done
fi
