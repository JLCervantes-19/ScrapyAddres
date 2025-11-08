# Guía de Instalación - Proyecto ADRES

## 1. Configurar entorno virtual de Python

Es **altamente recomendable** usar un entorno virtual para evitar conflictos de dependencias:

```bash
# Crear entorno virtual
python3 -m venv venv

# Activar entorno virtual
# En macOS/Linux:
source venv/bin/activate

# En Windows:
venv\Scripts\activate
```

## 2. Instalar dependencias

Una vez activado el entorno virtual, instala todas las dependencias:

```bash
pip install -r requirements.txt
```

Esto instalará:
- `selenium` - Automatización del navegador
- `webdriver-manager` - Gestión automática de ChromeDriver
- `pillow` - Procesamiento de imágenes
- `anticaptcha-official` - Servicio de resolución de CAPTCHA
- `pytesseract` - OCR (opcional)
- `python-dotenv` - Gestión de variables de entorno

## 3. Configurar variables de entorno

```bash
# Copiar el archivo de ejemplo
cp .env.example .env

# Editar el archivo .env con tu editor favorito
nano .env  # o vim, code, etc.
```

Configurar al menos:
```
ANTICAPTCHA_API_KEY=tu_api_key_aqui
```

## 4. Configurar VSCode para usar el entorno virtual

Para que Pylance reconozca las dependencias instaladas:

### Opción 1: Selector de intérprete (Recomendado)

1. Presiona `Cmd+Shift+P` (macOS) o `Ctrl+Shift+P` (Windows/Linux)
2. Escribe "Python: Select Interpreter"
3. Selecciona el intérprete del entorno virtual: `./venv/bin/python`

### Opción 2: Configuración de workspace

Crea/edita `.vscode/settings.json`:

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/venv/bin/python",
  "python.analysis.typeCheckingMode": "strict",
  "python.analysis.extraPaths": [
    "${workspaceFolder}/src"
  ]
}
```

## 5. Verificar instalación

```bash
# Verificar que las dependencias estén instaladas
pip list

# Debería mostrar todas las librerías de requirements.txt
```

## 6. Ejecutar la aplicación

```bash
python app.py
```

## Solución de problemas

### Error: "No se ha podido resolver la importación"

**Causa**: VSCode no está usando el entorno virtual correcto.

**Solución**:
1. Asegúrate de haber activado el entorno virtual
2. Recarga VSCode: `Cmd+Shift+P` → "Developer: Reload Window"
3. Verifica el intérprete seleccionado en la barra inferior de VSCode

### Error: ChromeDriver no encontrado

**Solución**: El proyecto usa `webdriver-manager` que descarga automáticamente el driver correcto la primera vez que se ejecuta. Asegúrate de tener Chrome instalado.

### Error: API key inválida

**Solución**: Verifica que tu archivo `.env` tenga la API key correcta de Anti-Captcha.

## Type Checking con mypy (Opcional)

Si deseas verificar los tipos estáticos:

```bash
pip install mypy
mypy src/
```

## Estructura del proyecto tras instalación

```
ScrapyAddres/
├── venv/                  # Entorno virtual (generado)
├── src/                   # Código fuente
├── adres_output/          # Resultados (generado)
├── debug/                 # Debug info (generado)
├── logs/                  # Logs (generado)
├── .env                   # Variables de entorno (crear desde .env.example)
├── .env.example           # Plantilla
├── requirements.txt       # Dependencias
└── app.py                # Punto de entrada
```
