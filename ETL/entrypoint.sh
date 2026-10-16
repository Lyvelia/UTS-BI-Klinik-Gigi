#!/bin/sh

cat > /root/runtime.env <<ENV
export SOURCE_HOST="${SOURCE_HOST}"
export SOURCE_PORT="${SOURCE_PORT}"
export SOURCE_DB="${SOURCE_DB}"
export SOURCE_USER="${SOURCE_USER}"
export SOURCE_PASSWORD="${SOURCE_PASSWORD}"

export TARGET_HOST="${TARGET_HOST}"
export TARGET_PORT="${TARGET_PORT}"
export TARGET_DB="${TARGET_DB}"
export TARGET_USER="${TARGET_USER}"
export TARGET_PASSWORD="${TARGET_PASSWORD}"
ENV

chmod 600 /root/runtime.env

mkdir -p /app/ETL/logs
sed 's/\r$//' /app/ETL/crontab > /etc/cron.d/klinik-etl
chmod 0644 /etc/cron.d/klinik-etl

echo "Cron scheduler aktif"
echo "Jadwal ETL:"
cat /etc/cron.d/klinik-etl

cron -f