#!/usr/bin/env python3
"""
Configuración centralizada de la aplicación ADRES.
Carga variables de entorno y define constantes del proyecto.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# Directorios del proyecto
BASE_DIR = Path(__file__).parent.parent
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "adres_output"))
DEBUG_DIR = Path(os.getenv("DEBUG_DIR", "debug"))

# Crear directorios si no existen
OUTPUT_DIR.mkdir(exist_ok=True)
DEBUG_DIR.mkdir(exist_ok=True)

# Configuración ADRES
ADRES_URL = os.getenv("ADRES_URL", "https://www.adres.gov.co/consulte-su-eps")
DEFAULT_CEDULA = os.getenv("DEFAULT_CEDULA", "")

# Configuración Anti-Captcha
ANTICAPTCHA_API_KEY = os.getenv("ANTICAPTCHA_API_KEY")

# Configuración del navegador
BROWSER_TIMEOUT = int(os.getenv("BROWSER_TIMEOUT", "15"))
HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"

# Selectores CSS/XPath
SELECTORS = {
    "cedula_input_id": "txtNumDoc",
    "cedula_input_name": "numeroDocumento",
    "cedula_input_xpath": "//input[contains(@placeholder, 'Número de documento')]",
    "captcha_image_id": "Capcha_CaptchaImageUP",
    "captcha_input_id": "Capcha_CaptchaTextBox",
    "submit_button_id": "btnConsultar",
    "submit_button_xpath": "//input[@type='submit' and contains(@value,'Consultar')]"
}

# Configuración de timeouts y reintentos
WRITE_TIMEOUT = 30
CAPTCHA_TIMEOUT = 12
BROWSER_CLOSE_DELAY = 8
