#!/bin/bash
# Start the official single-host OceanSeek deployment, without monitoring, and create a tenant.
set -euo pipefail
sudo rm -rf /usr/local/lib/android /usr/share/dotnet /opt/ghc &
sudo fallocate -l 8G /mnt/oceanseek.swap && sudo chmod 600 /mnt/oceanseek.swap
sudo mkswap /mnt/oceanseek.swap >/dev/null && sudo swapon /mnt/oceanseek.swap
sudo sysctl -qw fs.aio-max-nr=1048576 vm.max_map_count=655360
(sudo apt-get update -qq && sudo apt-get install -y -qq fuse3 libfuse2t64 mysql-client >/dev/null 2>&1; pip install -q pymysql) &
mkdir -p "$RUNNER_TEMP/db"; cd "$RUNNER_TEMP/db"
curl -fsSL "https://raw.githubusercontent.com/oceanbase/docker-images/1419dedb6fa4801775941511a5b6c17311d599d1/oceanseek/compose.yaml" -o compose.yaml
timeout 1000 docker compose up -d --quiet-pull observer-bootstrap 2>&1 | tail -3
timeout 600 docker compose wait observer-bootstrap
wait
password=$(docker compose exec -T observer cat /run/secrets/ob_root_password | tr -d '\r\n')
echo "::add-mask::$password"
echo "OB_PW=$password" >> "$GITHUB_ENV"
MYSQL_PWD=$password mysql -h127.0.0.1 -P32881 -uroot@sys -e "
  CREATE RESOURCE UNIT u MAX_CPU 2, MEMORY_SIZE '4G', DATA_DISK_SIZE '6G';
  CREATE RESOURCE POOL p UNIT='u', UNIT_NUM=1;
  CREATE TENANT fs RESOURCE_POOL_LIST=('p') SET ob_tcp_invited_nodes='%', ob_compatibility_mode='mysql';"
for _ in $(seq 120); do
  mysql -h127.0.0.1 -P32881 -uroot@fs -e 'SELECT VERSION()' 2>/dev/null && break
  sleep 1
done
uname -r; nproc; free -m | head -2
