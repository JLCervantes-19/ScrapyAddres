# Guía de Uso con Docker

Esta guía explica cómo ejecutar el proyecto ScrapyAddres usando Docker para máxima portabilidad.

## 🐳 Requisitos Previos

- [Docker](https://www.docker.com/get-started) instalado
- [Docker Compose](https://docs.docker.com/compose/install/) instalado
- (Opcional) Cuenta de [Anti-Captcha](https://anti-captcha.com/) para resolución automática

## 🚀 Inicio Rápido

### 1. Configurar variables de entorno

```bash
# Copiar el archivo de ejemplo
cp .env.example .env

# Editar con tu API key (opcional)
nano .env
```

Configurar en `.env`:
```env
ANTICAPTCHA_API_KEY=tu_api_key_aqui
```

### 2. Construir la imagen Docker

```bash
docker-compose build
```

### 3. Ejecutar la aplicación

#### Opción A: Modo interactivo (recomendado)

```bash
docker-compose run --rm scrapy-adres
```

Esto te permitirá ingresar la cédula interactivamente.

#### Opción B: Con variable de entorno

```bash
# Configurar cédula en .env
echo "DEFAULT_CEDULA=1006881471" >> .env

# Ejecutar
docker-compose up
```

## 📋 Comandos Útiles

### Ver logs en tiempo real

```bash
docker-compose logs -f scrapy-adres
```

### Limpiar contenedores y volúmenes

```bash
docker-compose down -v
```

### Reconstruir la imagen

```bash
docker-compose build --no-cache
```

### Ejecutar bash dentro del contenedor

```bash
docker-compose run --rm scrapy-adres /bin/bash
```

## 🔍 Debugging con VNC

Para ver la interfaz gráfica (útil para debugging del CAPTCHA):

### 1. Iniciar servicio VNC

```bash
docker-compose --profile debug up vnc-server
```

### 2. Conectar con cliente VNC

- **Host:** `localhost:5900`
- **Password:** (ninguna)

Clientes VNC recomendados:
- macOS: [RealVNC Viewer](https://www.realvnc.com/en/connect/download/viewer/)
- Windows: [TightVNC](https://www.tightvnc.com/)
- Linux: `vncviewer localhost:5900`

## 📂 Estructura de Volúmenes

Los siguientes directorios se montan como volúmenes para persistir datos:

```
ScrapyAddres/
├── adres_output/     # Resultados de consultas
├── logs/             # Archivos de log
└── debug/            # Información de debug
```

Los datos persisten entre ejecuciones del contenedor.

## ⚙️ Variables de Entorno

| Variable | Descripción | Por Defecto |
|----------|-------------|-------------|
| `ANTICAPTCHA_API_KEY` | API key de Anti-Captcha | - |
| `ADRES_URL` | URL del portal ADRES | https://www.adres.gov.co/consulte-su-eps |
| `DEFAULT_CEDULA` | Cédula por defecto | - |
| `HEADLESS` | Ejecutar Chrome sin GUI | false |
| `BROWSER_TIMEOUT` | Timeout del navegador (s) | 15 |

## 🐛 Troubleshooting

### Error: "cannot find Chrome binary"

Este error **NO debería ocurrir** en Docker, ya que Chrome se instala automáticamente. Si ocurre:

```bash
# Reconstruir imagen
docker-compose build --no-cache
```

### La GUI del CAPTCHA no se muestra

En Docker, la GUI se ejecuta en Xvfb (framebuffer virtual). Opciones:

1. **Usar VNC** para ver la GUI (ver sección de debugging)
2. **Configurar API key** para resolución automática sin GUI

### Problemas de permisos

```bash
# Asegurar permisos correctos
chmod -R 755 adres_output logs debug
```

### Contenedor se queda colgado

```bash
# Detener contenedores
docker-compose down

# Limpiar todo y reiniciar
docker-compose down -v
docker-compose build --no-cache
docker-compose run --rm scrapy-adres
```

## 🔒 Seguridad

### Buenas Prácticas

1. **Nunca** incluyas el archivo `.env` en el repositorio
2. Usa variables de entorno para datos sensibles
3. El contenedor corre con usuario `appuser` (no-root) para seguridad
4. Los logs pueden contener información sensible - protégelos

### Límites de Recursos

El `docker-compose.yml` incluye límites por defecto:

```yaml
limits:
  cpus: '2'
  memory: 2G
```

Ajústalos según tus necesidades.

## 📊 Monitoreo

### Ver uso de recursos

```bash
docker stats scrapy-adres
```

### Inspeccionar contenedor

```bash
docker inspect scrapy-adres
```

## 🔄 Actualización

### Actualizar el código

```bash
# Pull cambios
git pull

# Reconstruir imagen
docker-compose build

# Ejecutar nueva versión
docker-compose run --rm scrapy-adres
```

## 🌐 Producción

### Docker Swarm / Kubernetes

Para despliegues en producción, considera:

1. **Usar orquestadores**: Docker Swarm o Kubernetes
2. **Secrets management**: Docker secrets o Kubernetes secrets
3. **Health checks**: Agregar endpoints de salud
4. **Monitoring**: Prometheus, Grafana, etc.

### Ejemplo de health check en Dockerfile

```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python -c "import sys; sys.exit(0)" || exit 1
```

## 📝 Notas Adicionales

### Modo Headless

Para ejecutar completamente sin GUI:

```bash
# En .env
HEADLESS=true
ANTICAPTCHA_API_KEY=tu_api_key  # Requerido en modo headless
```

### Personalización

Puedes montar tu propio código para desarrollo:

```yaml
# En docker-compose.yml (descomentar)
volumes:
  - ./src:/app/src
  - ./app.py:/app/app.py
```

Esto permite editar código sin reconstruir la imagen.

## 🆘 Soporte

Si encuentras problemas:

1. Revisa los logs: `docker-compose logs -f`
2. Verifica que Docker esté corriendo: `docker ps`
3. Comprueba los archivos de debug en `./debug/`
4. Revisa los logs de la aplicación en `./logs/`

---

**¿Prefieres instalación local?** Ver [INSTALACION.md](INSTALACION.md)
