FROM python:3.12-slim

ENV TZ=Asia/Makassar

RUN apt-get update \
    && apt-get install -y --no-install-recommends cron tzdata \
    && ln -snf /usr/share/zoneinfo/Asia/Makassar /etc/localtime \
    && echo "Asia/Makassar" > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY ETL/requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir -r /tmp/requirements.txt

CMD ["sh", "/app/ETL/entrypoint.sh"]