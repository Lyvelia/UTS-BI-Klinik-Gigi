#!/bin/sh

. /root/runtime.env

cd /app

echo "=================================================="
/usr/local/bin/python /app/ETL/etl.py