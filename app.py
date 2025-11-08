#!/usr/bin/env python3
"""
Aplicación principal para consultas ADRES.
Automatización del portal ADRES con resolución de CAPTCHA (automática y manual).
"""
import sys
from pathlib import Path

# Agregar src al path para imports
sys.path.insert(0, str(Path(__file__).parent))

from src.config import DEFAULT_CEDULA
from src.logger import logger
from src.adres_client import ADRESClient


def main():
    """Función principal de la aplicación."""
    print("=" * 60)
    print("CONSULTA EPS - ADRES")
    print("=" * 60)

    # Solicitar cédula
    cedula_input = DEFAULT_CEDULA or input(
        "Ingresa número de cédula (Enter para usar ejemplo 1006881471): "
    ).strip()

    if not cedula_input:
        cedula_input = "1006881471"
        print(f"Usando: {cedula_input}")

    # Validar que solo contenga dígitos
    if not cedula_input.isdigit():
        logger.error("La cédula debe contener solo números")
        print("ERROR: La cédula debe contener solo números. Abortando.")
        sys.exit(1)

    # Crear cliente y realizar consulta
    client = ADRESClient()
    resultado = client.consultar_eps(cedula_input)

    # Mostrar resultado
    print("\n" + "=" * 60)
    if resultado["success"]:
        print("CONSULTA COMPLETADA EXITOSAMENTE")
        print(f"Archivo de texto: {resultado['text_path']}")
        print(f"Screenshot: {resultado['screenshot_path']}")
        print("=" * 60)
        logger.info("Consulta completada exitosamente")
    else:
        print("LA CONSULTA NO PUDO COMPLETARSE")
        print(f"Error: {resultado.get('error', 'Desconocido')}")
        print("Revisa la carpeta 'debug' y 'logs' para más información.")
        print("=" * 60)
        logger.error("Consulta fallida")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Aplicación interrumpida por el usuario")
        print("\n\nAplicación interrumpida por el usuario.")
        sys.exit(0)
    except Exception as e:
        logger.exception(f"Error inesperado: {e}")
        print(f"\nERROR INESPERADO: {e}")
        sys.exit(1)
