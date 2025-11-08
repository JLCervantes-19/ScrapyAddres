# ScrapyAddres 🚀

**Automatización de consultas ADRES** con resolución de CAPTCHA (automática y manual) y soporte multi-navegador.

[![Python](https://img.shields.io/badge/Python-3.13-blue)](https://www.python.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue)](https://www.docker.com/)
[![Type Hints](https://img.shields.io/badge/Type%20Hints-Strict-green)](https://docs.python.org/3/library/typing.html)

## ✨ Características

- 🌐 **Multi-navegador**: Soporta Chrome, Firefox, Edge y Safari
- 🤖 **CAPTCHA automático**: Integración con Anti-Captcha API
- 👤 **CAPTCHA manual**: GUI intuitiva si falla la resolución automática
- 📊 **Logging estructurado**: Logs en consola y archivos con timestamps
- 🔒 **Seguro**: Manejo de credenciales con variables de entorno
- 🐳 **Docker**: Completamente portable y fácil de desplegar
- 🎯 **Type hints estrictos**: Código mantenible y auto-documentado
- 🛡️ **Robusto**: Múltiples estrategias de escritura con reintentos

## 🚀 Inicio Rápido

### Opción 1: Docker (Recomendado)

```bash
# Construir y ejecutar
docker-compose run --rm scrapy-adres

# O usar el script helper
./run-docker.sh
```

### Opción 2: Instalación Local

```bash
# 1. Crear entorno virtual
python3.13 -m venv venv
source venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar (opcional)
cp .env.example .env
# Editar .env con tu ANTICAPTCHA_API_KEY

# 4. Ejecutar
python app.py
```

## 📋 Requisitos

### Localmente
- Python 3.13+ con tkinter
- Uno de: Chrome, Firefox, Edge o Safari
- (Opcional) Cuenta de [Anti-Captcha](https://anti-captcha.com/)

### Con Docker
- Docker + Docker Compose
- ¡Eso es todo! Todo lo demás viene en el contenedor

## 📖 Documentación

- [**INSTALACION.md**](INSTALACION.md) - Guía completa de instalación local
- [**DOCKER.md**](DOCKER.md) - Guía de uso con Docker
- [**run-docker.sh**](run-docker.sh) - Script helper interactivo

## 🏗️ Arquitectura

```
ScrapyAddres/
├── app.py                 # Punto de entrada (70 líneas)
├── src/                   # Código fuente modular
│   ├── config.py          # Configuración centralizada
│   ├── logger.py          # Sistema de logging
│   ├── browser.py         # Automatización multi-navegador
│   ├── captcha_solver.py  # Resolución de CAPTCHA
│   ├── gui.py             # Interfaz gráfica
│   └── adres_client.py    # Orquestador principal
├── Dockerfile             # Imagen Docker optimizada
├── docker-compose.yml     # Orquestación de servicios
└── requirements.txt       # Dependencias Python
```

## 🎯 Ejemplo de Uso

```python
from src.adres_client import ADRESClient

# Crear cliente
client = ADRESClient(anticaptcha_api_key="tu_key")

# Realizar consulta
resultado = client.consultar_eps("1006881471")

if resultado["success"]:
    print(f"Texto: {resultado['text']}")
    print(f"Guardado en: {resultado['text_path']}")
```

## 🔧 Configuración

Variables de entorno (`.env`):

```env
# Anti-Captcha (opcional para resolución automática)
ANTICAPTCHA_API_KEY=tu_api_key_aqui

# Portal ADRES
ADRES_URL=https://www.adres.gov.co/consulte-su-eps

# Cédula por defecto (opcional)
DEFAULT_CEDULA=

# Modo headless (sin GUI)
HEADLESS=false

# Timeouts
BROWSER_TIMEOUT=15
```

## 📊 Logging

Los logs se guardan automáticamente:

```
logs/adres_YYYYMMDD.log  # Logs diarios
adres_output/            # Resultados exitosos
debug/                   # Info de debug si hay errores
```

Ejemplo de log:
```
[2025-11-07 20:26:20] INFO ✓ Navegador Chrome iniciado exitosamente
[2025-11-07 20:26:28] INFO Cédula escrita exitosamente
[2025-11-07 20:26:29] INFO CAPTCHA guardado
[2025-11-07 20:26:42] INFO CAPTCHA ingresado
[2025-11-07 20:26:43] INFO Consulta completada
```

## 🛠️ Desarrollo

### Agregar un nuevo navegador

```python
# En src/browser.py
def _start_nuevo_navegador() -> Any:
    """Inicia NuevoNavegador."""
    options = webdriver.NuevoNavegadorOptions()
    # ... configuración ...
    return webdriver.NuevoNavegador(options=options)

# Agregar a browsers_to_try en start_browser()
```

### Ejecutar tests

```bash
# Type checking
mypy src/

# Linting
pylint src/

# Tests (cuando se agreguen)
pytest tests/
```

## 🐛 Troubleshooting

### "cannot find Chrome binary"

**Solución local:**
```bash
brew install --cask google-chrome
```

**Solución Docker:** Ya incluido en la imagen

### GUI del CAPTCHA no se muestra

**En Docker:** Usa VNC para ver la GUI
```bash
docker-compose --profile debug up vnc-server
# Conectar con VNC viewer a localhost:5900
```

**Localmente:** Verifica que tkinter esté instalado
```bash
python -c "import tkinter; print('OK')"
```

### Safari no funciona

Habilita "Allow Remote Automation":
```bash
safaridriver --enable
```

O simplemente usa Chrome/Firefox que funcionan out-of-the-box.

## 📈 Roadmap

- [ ] Tests unitarios
- [ ] CI/CD con GitHub Actions
- [ ] Soporte para consultas por lotes
- [ ] API REST
- [ ] Dashboard web
- [ ] Soporte para más servicios de CAPTCHA

## 🤝 Contribuciones

Las contribuciones son bienvenidas! Por favor:

1. Fork el proyecto
2. Crea una rama (`git checkout -b feature/amazing`)
3. Commit tus cambios (`git commit -m 'Add amazing feature'`)
4. Push a la rama (`git push origin feature/amazing`)
5. Abre un Pull Request

## 📝 Licencia

Este proyecto es para fines educativos.

## 🙏 Agradecimientos

- [Selenium](https://www.selenium.dev/) - Automatización web
- [Anti-Captcha](https://anti-captcha.com/) - Resolución de CAPTCHA
- [webdriver-manager](https://github.com/SergeyPirogov/webdriver_manager) - Gestión de drivers

---

**Desarrollado con ❤️ usando Python 3.13 y type hints estrictos**

¿Problemas? Revisa la [documentación](INSTALACION.md) o abre un [issue](../../issues).
