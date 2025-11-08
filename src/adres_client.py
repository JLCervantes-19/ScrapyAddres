#!/usr/bin/env python3
"""
Cliente principal para consultas ADRES.
Orquesta el proceso completo de consulta: navegación, CAPTCHA y extracción.
"""
import time
from typing import Optional, Dict, Any
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .config import (
    ADRES_URL,
    OUTPUT_DIR,
    DEBUG_DIR,
    BROWSER_CLOSE_DELAY,
    SELECTORS
)
from .logger import logger
from .browser import (
    start_browser,
    capture_element_screenshot,
    escribir_cedula,
    encontrar_input_captcha,
    enviar_formulario,
    esperar_y_cambiar_a_resultado
)
from .captcha_solver import CaptchaSolver
from .gui import get_captcha_from_user


class ADRESClient:
    """Cliente para realizar consultas al portal ADRES."""

    def __init__(self, anticaptcha_api_key: Optional[str] = None) -> None:
        """
        Inicializa el cliente ADRES.

        Args:
            anticaptcha_api_key: API key de Anti-Captcha (opcional)
        """
        self.driver: Optional[webdriver.Chrome] = None
        self.captcha_solver: CaptchaSolver = CaptchaSolver(anticaptcha_api_key)

    def consultar_eps(self, cedula: str) -> Dict[str, Any]:
        """
        Realiza una consulta de EPS para una cédula específica.

        Args:
            cedula: Número de cédula a consultar

        Returns:
            dict con información del resultado:
                - success: bool indicando si la consulta fue exitosa
                - text: texto del resultado
                - screenshot_path: ruta del screenshot
                - text_path: ruta del archivo de texto
                - error: mensaje de error si falló
        """
        logger.info(f"="*60)
        logger.info(f"Iniciando consulta para cédula: {cedula}")
        logger.info(f"="*60)

        try:
            # Iniciar navegador
            self.driver = start_browser()
            wait = WebDriverWait(self.driver, 15)

            # Navegar a ADRES
            logger.info(f"Navegando a: {ADRES_URL}")
            self.driver.get(ADRES_URL)
            time.sleep(2)

            # Escribir cédula
            escribir_cedula(self.driver, cedula)

            # Capturar y resolver CAPTCHA
            captcha_value = self._resolver_captcha(wait)
            if captcha_value is None:
                logger.warning("Resolución del CAPTCHA cancelada")
                return {"success": False, "error": "CAPTCHA cancelado"}

            # Ingresar CAPTCHA
            self._ingresar_captcha(captcha_value)

            # Enviar formulario
            ventanas_antes = enviar_formulario(self.driver)

            # Esperar y cambiar a resultados
            esperar_y_cambiar_a_resultado(self.driver, ventanas_antes)
            time.sleep(2)

            # Extraer resultados
            return self._extraer_resultados(cedula)

        except Exception as e:
            logger.exception(f"Error durante la consulta: {e}")
            self._guardar_debug_error()
            return {"success": False, "error": str(e)}

        finally:
            self._cerrar_navegador()

    def _resolver_captcha(self, wait: WebDriverWait) -> Optional[str]:
        """
        Captura y resuelve el CAPTCHA (automático o manual).

        Args:
            wait: WebDriverWait instance

        Returns:
            Valor del CAPTCHA resuelto, o None si se cancela
        """
        # Capturar imagen del CAPTCHA
        captcha_img = wait.until(
            EC.presence_of_element_located((By.ID, SELECTORS["captcha_image_id"]))
        )
        captcha_path = OUTPUT_DIR / "captcha_temp.png"
        capture_element_screenshot(self.driver, captcha_img, captcha_path)
        logger.info(f"CAPTCHA guardado en: {captcha_path}")

        # Intentar resolver automáticamente
        captcha_value = self.captcha_solver.solve(str(captcha_path))

        # Si falla, pedir al usuario
        if not captcha_value:
            logger.info("Mostrando GUI para resolución manual del CAPTCHA")
            captcha_value = get_captcha_from_user(str(captcha_path))

        return captcha_value

    def _ingresar_captcha(self, captcha_value: str) -> None:
        """
        Ingresa el valor del CAPTCHA en el formulario.

        Args:
            captcha_value: Valor del CAPTCHA a ingresar

        Raises:
            RuntimeError: Si no se encuentra el input del CAPTCHA
        """
        captcha_input = encontrar_input_captcha(self.driver)
        if captcha_input is None:
            timestamp = int(time.time())
            screenshot = DEBUG_DIR / f"no_captcha_input_{timestamp}.png"
            html = DEBUG_DIR / f"page_no_captcha_input_{timestamp}.html"

            self.driver.save_screenshot(str(screenshot))
            with open(html, "w", encoding="utf-8") as f:
                f.write(self.driver.page_source)

            raise RuntimeError(f"No se encontró el input del CAPTCHA. Debug: {screenshot}")

        try:
            captcha_input.clear()
        except:
            pass

        captcha_input.send_keys(captcha_value)
        logger.info("CAPTCHA ingresado en el formulario")
        time.sleep(0.2)

    def _extraer_resultados(self, cedula: str) -> Dict[str, Any]:
        """
        Extrae y guarda los resultados de la consulta.

        Args:
            cedula: Número de cédula consultada

        Returns:
            dict con la información del resultado
        """
        body_text = self.driver.find_element(By.TAG_NAME, "body").text

        # Guardar archivos
        text_path = OUTPUT_DIR / f"resultado_{cedula}.txt"
        screenshot_path = OUTPUT_DIR / f"resultado_{cedula}.png"

        with open(text_path, "w", encoding="utf-8") as f:
            f.write(body_text)

        self.driver.save_screenshot(str(screenshot_path))

        logger.info(f"Resultado guardado en: {text_path}")
        logger.info(f"Screenshot guardado en: {screenshot_path}")

        return {
            "success": True,
            "text": body_text,
            "text_path": str(text_path),
            "screenshot_path": str(screenshot_path)
        }

    def _guardar_debug_error(self) -> None:
        """Guarda información de debug cuando ocurre un error."""
        if not self.driver:
            return

        try:
            timestamp = int(time.time())
            screenshot = DEBUG_DIR / f"error_{timestamp}.png"
            html = DEBUG_DIR / f"page_error_{timestamp}.html"

            self.driver.save_screenshot(str(screenshot))
            with open(html, "w", encoding="utf-8") as f:
                f.write(self.driver.page_source)

            logger.info(f"Debug guardado: {screenshot}, {html}")
        except Exception as e:
            logger.error(f"No se pudo guardar información de debug: {e}")

    def _cerrar_navegador(self) -> None:
        """Cierra el navegador después de un delay."""
        if not self.driver:
            return

        logger.info(f"Cerrando navegador en {BROWSER_CLOSE_DELAY} segundos...")
        try:
            time.sleep(BROWSER_CLOSE_DELAY)
        except KeyboardInterrupt:
            logger.info("Cierre interrumpido por el usuario")

        try:
            self.driver.quit()
            logger.info("Navegador cerrado")
        except Exception as e:
            logger.error(f"Error al cerrar navegador: {e}")
