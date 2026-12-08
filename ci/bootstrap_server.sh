#!/usr/bin/env bash
# 由已有管理员SSH执行一次；脚本路径、sudo规则与发布历史均由root持有。
set -euo pipefail
[[ "$EUID" == 0 ]]
project="$1"
public_key_file="$2"
case "$project" in
  seckill-mall) account=deploy-mall;;
  learning-workbench) account=deploy-learning;;
  *) exit 2;;
esac
test -d "/opt/$project"
python3 --version
docker compose version
command -v flock >/dev/null
id "$account" >/dev/null 2>&1 || useradd --create-home --shell /bin/bash "$account"
install -d -m 700 -o "$account" -g "$account" "/home/$account/.ssh"
printf 'restrict %s\n' "$(cat "$public_key_file")" > "/home/$account/.ssh/authorized_keys"
chown "$account:$account" "/home/$account/.ssh/authorized_keys"
chmod 600 "/home/$account/.ssh/authorized_keys"
install -d -m 711 /var/lib/project-deploy /var/lib/project-deploy/incoming
install -d -m 700 /var/lib/project-deploy/releases
install -d -m 700 -o "$account" -g "$account" "/var/lib/project-deploy/incoming/$project"
install -m 755 "$(dirname "$0")/deploy_release.py" /usr/local/lib/project-deploy.py
printf '%s ALL=(root) NOPASSWD: /usr/local/lib/project-deploy.py %s *\n' "$account" "$project" > "/etc/sudoers.d/$account"
chmod 440 "/etc/sudoers.d/$account"
visudo -cf "/etc/sudoers.d/$account"
echo "Installed restricted deployment account for $project; no business container changed."
