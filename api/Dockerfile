FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
      graphviz \
      ca-certificates \
      curl \
    && rm -rf /var/lib/apt/lists/*

ARG D2_VERSION=0.6.8
RUN curl -fsSL "https://github.com/terrastruct/d2/releases/download/v${D2_VERSION}/d2-v${D2_VERSION}-linux-amd64.tar.gz" -o /tmp/d2.tgz \
    && tar -xzf /tmp/d2.tgz -C /tmp \
    && install -m 0755 "/tmp/d2-v${D2_VERSION}/bin/d2" /usr/local/bin/d2 \
    && rm -rf /tmp/d2.tgz "/tmp/d2-v${D2_VERSION}"

COPY api/requirements.lock .
RUN pip install --no-cache-dir --upgrade "pip>=25.2" "setuptools>=80.9.0" \
    && pip install --no-cache-dir -r requirements.lock

COPY api/main.py api/topology_d2.py api/topology_models.py ./
COPY topology/__init__.py ./topology/__init__.py
COPY topology/inventory_loader.py ./topology/inventory_loader.py
COPY topology/profiles/             ./topology/profiles/
COPY topology/sample_inventory.json ./topology/sample_inventory.json
COPY topology/mock_inventory.json  ./topology/mock_inventory.json
COPY topology/icons/               ./topology/icons/

EXPOSE 8000

CMD ["python", "main.py"]
