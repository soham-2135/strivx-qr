#!/bin/sh
# Run daily from the root-owned /opt/strivx checkout. Backups contain private data.
set -eu
cd /opt/strivx
umask 077
mkdir -p /var/backups/strivx
stamp=$(date -u +%Y%m%dT%H%M%SZ)
target="/var/backups/strivx/$stamp"
mkdir "$target"
docker compose -f docker-compose.yml -f docker-compose.production.yml exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB"' > "$target/database.dump.tmp"
mv "$target/database.dump.tmp" "$target/database.dump"
docker compose -f docker-compose.yml -f docker-compose.production.yml exec -T backend tar -C /data -czf - logos > "$target/logos.tar.gz"
# Retain at least 14 full days. Each file is confined to the fixed backup root.
find /var/backups/strivx -type f -mtime +14 -delete
find /var/backups/strivx -mindepth 1 -type d -empty -delete
echo "Backup complete: $stamp"
