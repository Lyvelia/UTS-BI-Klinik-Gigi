FROM python:3.12-slim

ENV TZ=Asia/Makassar

WORKDIR /app

COPY NOTEBOOK/requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir -r /tmp/requirements.txt

CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root", "--IdentityProvider.token=", "--ServerApp.root_dir=/app/NOTEBOOK"]