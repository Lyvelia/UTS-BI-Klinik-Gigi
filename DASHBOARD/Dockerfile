FROM python:3.12-slim

ENV TZ=Asia/Makassar

WORKDIR /app

COPY DASHBOARD/requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir -r /tmp/requirements.txt

CMD ["streamlit", "run", "/app/DASHBOARD/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]