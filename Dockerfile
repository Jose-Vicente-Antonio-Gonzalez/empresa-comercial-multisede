FROM node:22-alpine AS compilacion_frontend
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /aplicacion
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ENTORNO=publico MODO_DEMO=0 PORT=10000
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY ejecutar.py ./
COPY --from=compilacion_frontend /frontend/dist/ ./frontend/dist/
EXPOSE 10000
CMD ["python","ejecutar.py","--publicado"]
