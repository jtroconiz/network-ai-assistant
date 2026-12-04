FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends openssh-client iputils-ping && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.lock .
RUN pip install --no-cache-dir --upgrade "pip>=25.2" "setuptools>=80.9.0" \
    && pip install --no-cache-dir -r requirements.lock

COPY . .

EXPOSE 5000

CMD ["python", "network_mcp_server.py"]
