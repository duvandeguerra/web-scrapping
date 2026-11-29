# Imagen base ligera con Python
FROM python:3.14-slim

# Sin archivos .pyc, logs sin búfer y puerto por defecto (Render lo reemplaza)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# Dependencias primero: si no cambian, Docker reutiliza esta capa en cada build
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt

# Código de la aplicación y páginas de listado guardadas
COPY scraping ./scraping
COPY app ./app
COPY html/*_p*.html ./html/

# El CSV se genera dentro de la imagen a partir de las páginas: datos reproducibles
RUN python -m scraping.pipeline
COPY datos/fichas_selenium.json ./datos/

# Se ejecuta con un usuario sin privilegios
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
# Gunicorn es el servidor de producción; WEB_CONCURRENCY define el número de procesos
CMD gunicorn --bind 0.0.0.0:${PORT} --access-logfile - "app:create_app()"