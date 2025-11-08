#!/usr/bin/env python3
"""
Módulo de automatización del navegador con Selenium.
Contiene funciones para interactuar con el sitio web de ADRES.
"""
import io
import time
from pathlib import Path
from typing import Optional, List, Any, Callable, Dict
from PIL import Image
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    StaleElementReferenceException,
    ElementNotInteractableException,
    ElementClickInterceptedException,
    TimeoutException,
)
from selenium.webdriver import ActionChains
from webdriver_manager.chrome import ChromeDriverManager

from .config import (
    BROWSER_TIMEOUT,
    HEADLESS,
    SELECTORS,
    WRITE_TIMEOUT,
    DEBUG_DIR,
    CAPTCHA_TIMEOUT
)
from .logger import logger

# Type alias para las estrategias de escritura
StrategyFunc = Callable[[Any, Any, str], bool]


def start_browser() -> Any:
    """
    Inicia una instancia del navegador disponible (Chrome, Firefox, Edge, Safari).
    Intenta en orden: Chrome -> Firefox -> Edge -> Safari

    Returns:
        Driver del navegador configurado
    """
    browsers_to_try = [
        ("Chrome", _start_chrome),
        ("Firefox", _start_firefox),
        ("Edge", _start_edge),
        ("Safari", _start_safari)
    ]

    last_error = None
    for browser_name, start_func in browsers_to_try:
        try:
            logger.info(f"Intentando iniciar {browser_name}...")
            driver = start_func()
            logger.info(f"✓ Navegador {browser_name} iniciado exitosamente")
            return driver
        except Exception as e:
            logger.debug(f"No se pudo iniciar {browser_name}: {e}")
            last_error = e
            continue

    # Si llegamos aquí, ningún navegador funcionó
    raise RuntimeError(
        f"No se pudo iniciar ningún navegador. "
        f"Asegúrate de tener instalado Chrome, Firefox, Edge o Safari. "
        f"Último error: {last_error}"
    )


def _start_chrome() -> webdriver.Chrome:
    """Inicia Chrome."""
    from webdriver_manager.chrome import ChromeDriverManager

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    if HEADLESS:
        options.add_argument("--headless")

    # Opciones para reducir detección de automatización
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)

    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def _start_firefox() -> Any:
    """Inicia Firefox."""
    from webdriver_manager.firefox import GeckoDriverManager

    options = webdriver.FirefoxOptions()

    if HEADLESS:
        options.add_argument("--headless")

    service = Service(GeckoDriverManager().install())
    return webdriver.Firefox(service=service, options=options)


def _start_edge() -> Any:
    """Inicia Edge."""
    from webdriver_manager.microsoft import EdgeChromiumDriverManager

    options = webdriver.EdgeOptions()
    options.add_argument("--start-maximized")

    if HEADLESS:
        options.add_argument("--headless")

    service = Service(EdgeChromiumDriverManager().install())
    return webdriver.Edge(service=service, options=options)


def _start_safari() -> Any:
    """Inicia Safari (solo macOS)."""
    import platform

    if platform.system() != "Darwin":
        raise RuntimeError("Safari solo está disponible en macOS")

    # Safari no soporta headless mode
    return webdriver.Safari()


def capture_element_screenshot(driver: webdriver.Chrome, element: Any, save_path: Path) -> Path:
    """
    Captura screenshot de un elemento específico.

    Args:
        driver: Driver de Selenium
        element: Elemento web a capturar
        save_path: Ruta donde guardar la imagen

    Returns:
        Path del archivo guardado
    """
    png = element.screenshot_as_png
    image = Image.open(io.BytesIO(png))
    image.save(save_path)
    logger.debug(f"Screenshot del elemento guardado en: {save_path}")
    return save_path


def _switch_to_frame_with_element(driver: webdriver.Chrome, element_id: str) -> bool:
    """
    Intenta cambiar a un iframe que contenga el elemento buscado.

    Args:
        driver: Driver de Selenium
        element_id: ID del elemento a buscar

    Returns:
        True si se encontró el elemento en un iframe
    """
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    for iframe in iframes:
        try:
            driver.switch_to.frame(iframe)
            if driver.find_element(By.ID, element_id):
                return True
        except:
            driver.switch_to.default_content()
    return False


def escribir_cedula(driver: webdriver.Chrome, cedula: str, timeout: Optional[int] = None) -> bool:
    """
    Escribe la cédula en el formulario usando múltiples estrategias.

    Args:
        driver: Driver de Selenium
        cedula: Número de cédula a escribir
        timeout: Timeout en segundos (usa WRITE_TIMEOUT por defecto)

    Returns:
        True si se escribió exitosamente

    Raises:
        RuntimeError: Si no se pudo escribir la cédula
    """
    timeout = timeout or WRITE_TIMEOUT
    wait = WebDriverWait(driver, timeout)

    logger.info(f"Intentando escribir cédula: {cedula}")

    # Verificar si el campo está dentro de un iframe
    if not _switch_to_frame_with_element(driver, SELECTORS["cedula_input_id"]):
        driver.switch_to.default_content()

    # Localizadores alternativos
    locators = [
        (By.ID, SELECTORS["cedula_input_id"]),
        (By.NAME, SELECTORS["cedula_input_name"]),
        (By.XPATH, SELECTORS["cedula_input_xpath"])
    ]

    # Intentar encontrar el elemento
    element: Optional[Any] = None
    for locator in locators:
        try:
            element = wait.until(EC.presence_of_element_located(locator))
            element = wait.until(EC.visibility_of_element_located(locator))
            logger.debug(f"Elemento encontrado con locator: {locator}")
            break
        except Exception:
            continue

    if not element:
        _save_debug_info(driver, "no_element_present")
        raise RuntimeError("No se encontró el campo de cédula")

    # Estrategias de escritura
    strategies: Dict[str, StrategyFunc] = {
        "click_and_send": _strategy_click_and_send,
        "action_chains": _strategy_action_chains,
        "char_by_char": _strategy_char_by_char,
        "javascript": _strategy_javascript
    }

    last_exception: Optional[Exception] = None

    for strategy_name, strategy_func in strategies.items():
        try:
            logger.debug(f"Intentando estrategia: {strategy_name}")
            if strategy_func(driver, element, cedula):
                logger.info(f"Cédula escrita exitosamente con estrategia: {strategy_name}")
                return True
        except StaleElementReferenceException as e:
            last_exception = e
            # Reintentar obtener el elemento
            try:
                element = driver.find_element(By.ID, SELECTORS["cedula_input_id"])
            except:
                pass
        except Exception as e:
            last_exception = e
            logger.debug(f"Estrategia {strategy_name} falló: {e}")

        time.sleep(0.2)

    # Si llegamos aquí, todas las estrategias fallaron
    _save_debug_info(driver, "write_failed")
    raise RuntimeError(
        f"No se pudo escribir la cédula tras múltiples intentos. "
        f"Última excepción: {last_exception}"
    )


def _strategy_click_and_send(driver: webdriver.Chrome, element: Any, text: str) -> bool:
    """Estrategia: Click y send_keys."""
    try:
        element.click()
    except (ElementClickInterceptedException, ElementNotInteractableException):
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
        time.sleep(0.2)
        element.click()

    element.clear()
    time.sleep(0.05)
    element.send_keys(text)

    value = driver.execute_script("return arguments[0].value;", element)
    return str(value).strip() == str(text)


def _strategy_action_chains(driver: webdriver.Chrome, element: Any, text: str) -> bool:
    """Estrategia: ActionChains."""
    ac = ActionChains(driver)
    ac.move_to_element(element).click().send_keys(text).perform()

    value = driver.execute_script("return arguments[0].value;", element)
    return str(value).strip() == str(text)


def _strategy_char_by_char(driver: webdriver.Chrome, element: Any, text: str) -> bool:
    """Estrategia: Escribir carácter por carácter."""
    element.click()
    element.clear()

    for char in text:
        element.send_keys(char)
        time.sleep(0.1)

    value = driver.execute_script("return arguments[0].value;", element)
    return str(value).strip() == str(text)


def _strategy_javascript(driver: webdriver.Chrome, element: Any, text: str) -> bool:
    """Estrategia: JavaScript directo."""
    js = """
    arguments[0].focus();
    arguments[0].value = arguments[1];
    var ev = new Event('input', { bubbles: true });
    arguments[0].dispatchEvent(ev);
    var ev2 = new Event('change', { bubbles: true });
    arguments[0].dispatchEvent(ev2);
    return arguments[0].value;
    """
    value = driver.execute_script(js, element, str(text))
    return str(value).strip() == str(text)


def encontrar_input_captcha(driver: webdriver.Chrome) -> Optional[Any]:
    """
    Encuentra el campo de entrada del CAPTCHA.

    Args:
        driver: Driver de Selenium

    Returns:
        Elemento web del input del CAPTCHA, o None si no se encuentra
    """
    try:
        element = driver.find_element(By.ID, SELECTORS["captcha_input_id"])
        logger.debug("Input de CAPTCHA encontrado")
        return element
    except:
        # Fallback: buscar primer input visible que no sea txtNumDoc
        inputs = driver.find_elements(
            By.XPATH,
            "//input[@type='text' or @type='tel' or @type='number']"
        )
        for inp in inputs:
            if inp.get_attribute("id") != SELECTORS["cedula_input_id"] and inp.is_displayed():
                logger.debug("Input de CAPTCHA encontrado (fallback)")
                return inp

    logger.warning("No se encontró el input del CAPTCHA")
    return None


def enviar_formulario(driver: webdriver.Chrome) -> List[str]:
    """
    Hace click en el botón de consultar.

    Args:
        driver: Driver de Selenium

    Returns:
        Lista de handles de ventanas antes del click
    """
    try:
        btn = driver.find_element(By.ID, SELECTORS["submit_button_id"])
    except:
        btn = driver.find_element(By.XPATH, SELECTORS["submit_button_xpath"])

    ventanas_antes = driver.window_handles.copy()
    btn.click()
    logger.info("Click en botón Consultar realizado")

    return ventanas_antes


def esperar_y_cambiar_a_resultado(driver: webdriver.Chrome, ventanas_antes: List[str]) -> bool:
    """
    Espera a que se abra una nueva ventana o iframe con resultados.

    Args:
        driver: Driver de Selenium
        ventanas_antes: Lista de handles de ventanas antes de enviar

    Returns:
        True si se encontraron resultados
    """
    waited = 0
    nueva_ventana = False

    # Esperar nueva ventana
    while waited < CAPTCHA_TIMEOUT:
        time.sleep(1)
        waited += 1
        if len(driver.window_handles) > len(ventanas_antes):
            nueva_ventana = True
            break

    if nueva_ventana:
        # Cambiar a la nueva ventana
        for handle in driver.window_handles:
            if handle not in ventanas_antes:
                driver.switch_to.window(handle)
                logger.info("Cambiado a nueva ventana con resultados")
                break
        return True
    else:
        # Intentar detectar iframe con contenido
        try:
            iframes = driver.find_elements(By.TAG_NAME, "iframe")
            for iframe in iframes:
                driver.switch_to.frame(iframe)
                body = driver.find_element(By.TAG_NAME, "body")
                if len(body.text.strip()) > 20:
                    logger.info("Resultados encontrados en iframe")
                    return True
                driver.switch_to.default_content()
        except Exception as e:
            logger.debug(f"No se encontraron iframes con contenido: {e}")

    return False


def _save_debug_info(driver: webdriver.Chrome, prefix: str) -> None:
    """Guarda información de debug (screenshot y HTML)."""
    timestamp = int(time.time())
    screenshot_path = DEBUG_DIR / f"{prefix}_{timestamp}.png"
    html_path = DEBUG_DIR / f"page_{prefix}_{timestamp}.html"

    driver.save_screenshot(str(screenshot_path))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(driver.page_source)

    logger.error(f"Debug guardado: {screenshot_path}, {html_path}")
