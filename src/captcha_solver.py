#!/usr/bin/env python3
"""
Módulo para resolución de CAPTCHA usando múltiples métodos.
Proporciona funciones para resolver CAPTCHA de forma automática con OCR y Anti-Captcha.
"""
from typing import Optional
import re
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
from anticaptchaofficial.imagecaptcha import imagecaptcha
from pathlib import Path
from .config import ANTICAPTCHA_API_KEY
from .logger import logger


class CaptchaSolver:
    """Resuelve CAPTCHA usando múltiples métodos: OCR local y Anti-Captcha API."""

    def __init__(self, api_key: Optional[str] = None) -> None:
        """
        Inicializa el resolver de CAPTCHA.

        Args:
            api_key: API key de Anti-Captcha. Si no se proporciona, usa la del config.
        """
        self.api_key: Optional[str] = api_key or ANTICAPTCHA_API_KEY
        if not self.api_key:
            logger.warning("No se proporcionó API key de Anti-Captcha")

    def solve(self, captcha_image_path: str) -> Optional[str]:
        """
        Resuelve un CAPTCHA usando múltiples métodos en orden de prioridad:
        1. OCR local con Tesseract (gratis, rápido)
        2. Anti-Captcha API (de pago, más preciso)

        Args:
            captcha_image_path: Ruta a la imagen del CAPTCHA

        Returns:
            Texto del CAPTCHA resuelto, o None si todos los métodos fallan
        """
        # Método 1: Intentar OCR local primero (gratis)
        logger.info("Intentando resolución con OCR local (Tesseract)...")
        ocr_result = self._solve_with_tesseract(captcha_image_path)
        if ocr_result:
            logger.info(f"✓ CAPTCHA resuelto con OCR local: {ocr_result}")
            return ocr_result

        # Método 2: Si OCR falla, intentar Anti-Captcha (si hay API key)
        if self.api_key:
            logger.info("OCR local falló, intentando con Anti-Captcha API...")
            api_result = self._solve_with_anticaptcha(captcha_image_path)
            if api_result:
                return api_result

        logger.warning("Todos los métodos de resolución automática fallaron")
        return None

    def _solve_with_tesseract(self, image_path: str) -> Optional[str]:
        """
        Resuelve CAPTCHA usando Tesseract OCR local.

        Aplica preprocesamiento para mejorar la precisión:
        - Conversión a escala de grises
        - Aumento de contraste
        - Binarización
        - Filtro de reducción de ruido

        Args:
            image_path: Ruta a la imagen del CAPTCHA

        Returns:
            Texto del CAPTCHA o None si falla
        """
        try:
            # Cargar imagen
            img = Image.open(image_path)

            # Preprocesamiento para mejorar OCR
            # 1. Convertir a escala de grises
            img = img.convert('L')

            # 2. Aumentar contraste
            enhancer = ImageEnhance.Contrast(img)
            img = enhancer.enhance(2.0)

            # 3. Aplicar threshold (binarización)
            img = img.point(lambda x: 0 if x < 128 else 255, '1')

            # 4. Reducir ruido
            img = img.filter(ImageFilter.MedianFilter())

            # 5. Ampliar imagen (ayuda a Tesseract)
            img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)

            # Configuración de Tesseract para solo dígitos
            custom_config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'

            # Extraer texto
            text = pytesseract.image_to_string(img, config=custom_config)

            # Limpiar resultado (solo números)
            text = re.sub(r'[^0-9]', '', text)

            if text and len(text) >= 3:  # CAPTCHA típicamente tiene 4-6 dígitos
                logger.debug(f"Tesseract extrajo: {text}")
                return text
            else:
                logger.debug(f"Tesseract no pudo extraer dígitos válidos: '{text}'")
                return None

        except Exception as e:
            logger.debug(f"Error en OCR con Tesseract: {e}")
            return None

    def _solve_with_anticaptcha(self, captcha_image_path: str) -> Optional[str]:
        """
        Resuelve CAPTCHA usando Anti-Captcha API.

        Args:
            captcha_image_path: Ruta a la imagen del CAPTCHA

        Returns:
            Texto del CAPTCHA resuelto, o None si falla
        """
        if not self.api_key:
            logger.warning("No se puede usar Anti-Captcha sin API key")
            return None

        try:
            solver = imagecaptcha()
            solver.set_verbose(1)
            solver.set_key(self.api_key)
            solver.set_numeric(1)  # Solo números

            logger.info(f"Enviando CAPTCHA a Anti-Captcha: {captcha_image_path}")
            captcha_text = solver.solve_and_return_solution(captcha_image_path)

            if captcha_text != 0:
                logger.info(f"✓ CAPTCHA resuelto con Anti-Captcha: {captcha_text}")
                return captcha_text
            else:
                logger.error(f"Error al resolver CAPTCHA: {solver.error_code}")
                return None

        except Exception as e:
            logger.exception(f"Excepción al usar Anti-Captcha: {e}")
            return None
