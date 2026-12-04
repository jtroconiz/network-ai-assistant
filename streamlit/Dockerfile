FROM python:3.11-slim

WORKDIR /app

COPY streamlit/requirements.lock .
RUN pip install --no-cache-dir --upgrade "pip>=25.2" "setuptools>=80.9.0" \
    && pip install --no-cache-dir -r requirements.lock

COPY topology/inventory_loader.py ./inventory_loader.py
COPY topology/profiles/             ./topology/profiles/
COPY topology/cloud/                ./topology/cloud/
COPY topology/incidents/            ./topology/incidents/
COPY docs/diagrams/                 ./docs/diagrams/
COPY .streamlit/                    ./.streamlit/
COPY streamlit/app/ ./

EXPOSE 8501

CMD ["streamlit", "run", "main.py", "--server.port=8501", "--server.address=0.0.0.0"]
