# Dockerfile para ScrapyAddres
# Imagen base con Python 3.13
FROM python:3.13-slim-bookworm

# Metadatos
LABEL maintainer="ScrapyAddres"
LABEL description="Automatización de consultas ADRES con resolución de CAPTCHA"

# Variables de entorno
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive \
    DISPLAY=:99

# Instalar dependencias del sistema necesarias para Chrome y GUI
RUN apt-get update && apt-get install -y \
    # Chrome y dependencias
    wget \
    gnupg \
    ca-certificates \
    apt-transport-https \
    # GUI dependencies (Xvfb para tkinter sin pantalla)
    xvfb \
    x11vnc \
    xdotool \
    # Dependencias de imagen
    libjpeg-dev \
    zlib1g-dev \
    # Limpieza
    && rm -rf /var/lib/apt/lists/*

# Instalar Google Chrome
RUN wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update \
    && apt-get install -y google-chrome-stable \
    && rm -rf /var/lib/apt/lists/*

# Crear directorio de trabajo
WORKDIR /app

# Copiar requirements primero (para aprovechar cache de Docker)
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copiar el código fuente
COPY . .

# Crear directorios necesarios
RUN mkdir -p logs adres_output debug

# Usuario no-root para seguridad
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

# Script de inicio que configura Xvfb para GUI
COPY --chown=appuser:appuser <<'EOF' /app/entrypoint.sh
#!/bin/bash
set -e

# Iniciar Xvfb para soportar GUI (tkinter)
Xvfb :99 -screen 0 1024x768x24 > /dev/null 2>&1 &
export DISPLAY=:99

# Esperar a que Xvfb esté listo
sleep 2

# Ejecutar la aplicación
exec python app.py "$@"
EOF

RUN chmod +x /app/entrypoint.sh

# Puerto para VNC (opcional, para debug de GUI)
EXPOSE 5900

ENTRYPOINT ["/app/entrypoint.sh"]
