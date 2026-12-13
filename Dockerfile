FROM node:22-bookworm-slim AS frontend

WORKDIR /build

COPY frontend/package*.json ./
RUN npm ci --include=dev

COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim

WORKDIR /srv/backend

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY --from=frontend /build/dist /srv/frontend/dist

EXPOSE 10000

CMD ["sh", "-c", "python -m app.seed_demo && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
