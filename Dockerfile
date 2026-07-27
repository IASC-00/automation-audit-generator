# Reconstructed 2026-07-27 from the running apps-audit image after an rsync --delete
# removed the original (it lived only on the server, never in the app repo).
# Verified against: python 3.12.13, WORKDIR /app, uvicorn app.main:app on :8000,
# which is what Caddy proxies to (audit.iswain.dev -> audit:8000).
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
