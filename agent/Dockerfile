FROM python:3.11-slim

WORKDIR /app

COPY requirements.lock .
RUN pip install --no-cache-dir --upgrade "pip>=25.2" "setuptools>=80.9.0" \
    && pip install --no-cache-dir -r requirements.lock

COPY app/ ./app/

EXPOSE 8100

CMD ["python", "-m", "app.server"]
