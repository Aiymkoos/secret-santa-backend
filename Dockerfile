FROM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ENV VITE_API_URL= VITE_USE_MOCKS=false
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=frontend /frontend/dist ./frontend/dist

# миграции, при SEED_DEMO=1 демо-данные, при RUN_BACKGROUND=1 бот и уведомления; порт из $PORT (Render/Railway) или 8000
CMD ["./start.sh"]
