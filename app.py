#!/usr/bin/env python3
# app.py
# Automatización ADRES (human-in-the-loop) - escribe cédula, muestra captcha en GUI para que el humano lo resuelva,
# luego envía el formulario y captura resultados.
# Requisitos: pip install selenium webdriver-manager pillow anticaptcha-official

import os
import io
import time
import threading
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import ttk, messagebox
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
import pytesseract
from anticaptchaofficial.imagecaptcha import imagecaptcha

# ---------- Configuración ----------
OUTPUT_DIR = os.path.join(os.getcwd(), "adres_output")
DEBUG_DIR = os.path.join(os.getcwd(), "debug")
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(DEBUG_DIR, exist_ok=True)

URL = "https://www.adres.gov.co/consulte-su-eps"
DEFAULT_CEDULA = ""  # Puedes poner aquí una cédula por defecto, o dejar vacío para pedir por input
# -----------------------------------

# ---------- GUI para mostrar CAPTCHA ----------
class CaptchaGUI:
    def __init__(self, image_path, on_submit):
        self.root = tk.Tk()
        self.root.title("Resolver CAPTCHA - ADRES")
        self.on_submit = on_submit

        # Cargar imagen
        img = Image.open(image_path)
        # Si imagen es muy grande, escalar a un ancho máximo razonable
        max_w = 800
        if img.width > max_w:
            ratio = max_w / img.width
            img = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS)

        self.tkimg = ImageTk.PhotoImage(img)
        lbl = ttk.Label(self.root, image=self.tkimg)
        lbl.pack(padx=8, pady=8)

        frm = ttk.Frame(self.root)
        frm.pack(padx=8, pady=(0,8), fill="x")
        ttk.Label(frm, text="Ingrese los números del CAPTCHA:").pack(anchor="w")
        self.entry = ttk.Entry(frm, font=("Segoe UI", 14))
        self.entry.pack(fill="x", pady=6)
        self.entry.focus()

        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(padx=8, pady=(0,12))
        submit_btn = ttk.Button(btn_frame, text="Enviar", command=self._submit)
        submit_btn.grid(row=0, column=0, padx=6)
        cancel_btn = ttk.Button(btn_frame, text="Cancelar", command=self._cancel)
        cancel_btn.grid(row=0, column=1, padx=6)

        self.entry.bind("<Return>", lambda e: self._submit())
        # Mantener la ventana arriba inicialmente
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))

    def _submit(self):
        value = self.entry.get().strip()
        if not value:
            messagebox.showwarning("Aviso", "Ingresa el código del CAPTCHA antes de enviar.")
            return
        self.on_submit(value)
        self.root.destroy()

    def _cancel(self):
        self.on_submit(None)
        self.root.destroy()

    def show(self):
        self.root.mainloop()

# ---------- Funciones Selenium ----------
def start_browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    # visible (no headless) para facilitar depuración y visualización
    # options.add_argument("--headless")  # NO usar headless aquí
    # opciones para reducir detección de automatización
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def capture_captcha_element(driver, element, save_path):
    png = element.screenshot_as_png
    image = Image.open(io.BytesIO(png))
    image.save(save_path)
    return save_path

def escribir_cedula_robusto(driver, cedula, timeout=30, debug_folder=DEBUG_DIR):
    wait = WebDriverWait(driver, timeout)
    os.makedirs(debug_folder, exist_ok=True)

    # Verificar si el campo está dentro de un iframe
    def switch_to_frame_with_element():
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        for iframe in iframes:
            driver.switch_to.frame(iframe)
            try:
                if driver.find_element(By.ID, "txtNumDoc"):
                    return True
            except:
                driver.switch_to.default_content()
        return False

    if not switch_to_frame_with_element():
        driver.switch_to.default_content()

    # Localizadores alternativos
    locators = [
        (By.ID, "txtNumDoc"),
        (By.NAME, "numeroDocumento"),
        (By.XPATH, "//input[contains(@placeholder, 'Número de documento')]")
    ]

    # Intentar encontrar el elemento con diferentes localizadores
    el = None
    for locator in locators:
        try:
            el = wait.until(EC.presence_of_element_located(locator))
            el = wait.until(EC.visibility_of_element_located(locator))
            break
        except Exception as e:
            continue

    if not el:
        screenshot = os.path.join(debug_folder, "no_element_present.png")
        driver.save_screenshot(screenshot)
        with open(os.path.join(debug_folder, "page_source_no_element.html"), "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        raise RuntimeError(f"No se encontró el campo de cédula. Captura: {screenshot}")

    # Intentos variados
    attempts = ["click_then_send", "actionchains_send", "char_by_char", "js_set_value"]
    last_exc = None

    for attempt in attempts:
        try:
            if attempt == "click_then_send":
                try:
                    el.click()
                except (ElementClickInterceptedException, ElementNotInteractableException):
                    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
                    time.sleep(0.2)
                    el.click()
                el.clear()
                time.sleep(0.05)
                el.send_keys(cedula)
                val = driver.execute_script("return arguments[0].value;", el)
                if str(val).strip() == str(cedula):
                    return True
                else:
                    last_exc = Exception(f"Valor tras send_keys='{val}' no coincide con '{cedula}'")

            elif attempt == "actionchains_send":
                ac = ActionChains(driver)
                ac.move_to_element(el).click().send_keys(cedula).perform()
                val = driver.execute_script("return arguments[0].value;", el)
                if str(val).strip() == str(cedula):
                    return True
                else:
                    last_exc = Exception(f"ActionChains no escribió correctamente, valor='{val}'")

            elif attempt == "char_by_char":
                el.click()
                el.clear()
                for char in cedula:
                    el.send_keys(char)
                    time.sleep(0.1)
                val = driver.execute_script("return arguments[0].value;", el)
                if str(val).strip() == str(cedula):
                    return True
                else:
                    last_exc = Exception(f"Char-by-char no escribió correctamente, valor='{val}'")

            elif attempt == "js_set_value":
                js = """
                arguments[0].focus();
                arguments[0].value = arguments[1];
                var ev = new Event('input', { bubbles: true });
                arguments[0].dispatchEvent(ev);
                var ev2 = new Event('change', { bubbles: true });
                arguments[0].dispatchEvent(ev2);
                return arguments[0].value;
                """
                val = driver.execute_script(js, el, str(cedula))
                if str(val).strip() == str(cedula):
                    return True
                else:
                    last_exc = Exception(f"JS set value devolvió '{val}'")

        except StaleElementReferenceException as e:
            last_exc = e
            try:
                el = driver.find_element(By.ID, "txtNumDoc")
            except:
                pass
        except Exception as e:
            last_exc = e
        time.sleep(0.2)

    timestamp = int(time.time())
    screenshot = os.path.join(debug_folder, f"write_failed_{timestamp}.png")
    page_src = os.path.join(debug_folder, f"page_source_{timestamp}.html")
    driver.save_screenshot(screenshot)
    with open(page_src, "w", encoding="utf-8") as f:
        f.write(driver.page_source)

    raise RuntimeError(f"No se pudo escribir la cédula tras intentos. Última excepción: {last_exc}. Capturas: {screenshot}, {page_src}")

def encontrar_input_captcha(driver):
    # Intento de localización común; ajustar si la página cambia
    try:
        return driver.find_element(By.ID, "Capcha_CaptchaTextBox")
    except:
        # fallback: primer input visible que no sea txtNumDoc
        inputs = driver.find_elements(By.XPATH, "//input[@type='text' or @type='tel' or @type='number']")
        for inp in inputs:
            if inp.get_attribute("id") != "txtNumDoc" and inp.is_displayed():
                return inp
    return None

def resolver_captcha_con_anticaptcha(captcha_path):
    try:
        solver = imagecaptcha()
        solver.set_verbose(1)
        solver.set_key("d057f1ebb8c4334baf6441dffb519a10")  # Reemplaza con tu API Key

        # Configuración opcional
        solver.set_numeric(1)  # Solo números

        # Resolver CAPTCHA
        captcha_text = solver.solve_and_return_solution(captcha_path)
        if captcha_text != 0:
            print(f"[+] CAPTCHA resuelto automáticamente: {captcha_text}")
            return captcha_text
        else:
            print(f"[!] Error al resolver CAPTCHA: {solver.error_code}")
            return None
    except Exception as e:
        print(f"[!] Excepción al usar Anti-Captcha: {e}")
        return None

def ejecutar_consulta_con_human_in_loop(cedula):
    driver = None
    try:
        driver = start_browser()
        wait = WebDriverWait(driver, 15)
        driver.get(URL)
        time.sleep(2)

        # escribir cedula
        escribir_cedula_robusto(driver, cedula)

        # capturar captcha
        captcha_img = wait.until(EC.presence_of_element_located((By.ID, "Capcha_CaptchaImageUP")))
        captcha_path = os.path.join(OUTPUT_DIR, "captcha_temp.png")
        capture_captcha_element(driver, captcha_img, captcha_path)
        print(f"[+] CAPTCHA guardado en: {captcha_path}")

        # Intentar resolver CAPTCHA con Anti-Captcha
        captcha_value = resolver_captcha_con_anticaptcha(captcha_path)

        if not captcha_value:
            # Si no se pudo resolver automáticamente, mostrar GUI para que humano lo resuelva
            captcha_value_container = {"value": None}
            def on_submit(val):
                captcha_value_container["value"] = val

            gui = CaptchaGUI(captcha_path, on_submit)
            gui.show()
            captcha_value = captcha_value_container["value"]

        if captcha_value is None:
            print("Operador canceló la resolución del CAPTCHA. Abortando.")
            return None

        # encontrar input captcha
        captcha_input = encontrar_input_captcha(driver)
        if captcha_input is None:
            # guardar debug y abortar
            ts = int(time.time())
            sshot = os.path.join(DEBUG_DIR, f"no_captcha_input_{ts}.png")
            driver.save_screenshot(sshot)
            with open(os.path.join(DEBUG_DIR, f"page_no_captcha_input_{ts}.html"), "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            raise RuntimeError(f"No se encontró el input del CAPTCHA. Captura: {sshot}")

        # escribir captcha
        try:
            captcha_input.clear()
        except:
            pass
        captcha_input.send_keys(captcha_value)
        time.sleep(0.2)

        # click en Consultar
        try:
            btn = driver.find_element(By.ID, "btnConsultar")
        except:
            btn = driver.find_element(By.XPATH, "//input[@type='submit' and contains(@value,'Consultar')]")
        ventanas_antes = driver.window_handles.copy()
        btn.click()
        print("[+] Click en Consultar realizado")

        # esperar nueva ventana o iframe
        timeout = 12
        waited = 0
        nueva = False
        while waited < timeout:
            time.sleep(1)
            waited += 1
            if len(driver.window_handles) > len(ventanas_antes):
                nueva = True
                break

        if nueva:
            # cambiar a la nueva ventana
            for h in driver.window_handles:
                if h not in ventanas_antes:
                    driver.switch_to.window(h)
                    break
        else:
            # intentar detectar iframe con contenido
            try:
                iframes = driver.find_elements(By.TAG_NAME, "iframe")
                for fr in iframes:
                    driver.switch_to.frame(fr)
                    body = driver.find_element(By.TAG_NAME, "body")
                    if len(body.text.strip()) > 20:
                        break
                    driver.switch_to.default_content()
            except Exception:
                pass

        time.sleep(2)
        # extraer resultados
        body_text = driver.find_element(By.TAG_NAME, "body").text
        out_txt = os.path.join(OUTPUT_DIR, f"resultado_{cedula}.txt")
        with open(out_txt, "w", encoding="utf-8") as f:
            f.write(body_text)

        screenshot_path = os.path.join(OUTPUT_DIR, f"resultado_{cedula}.png")
        driver.save_screenshot(screenshot_path)

        print(f"[+] Resultado guardado en: {out_txt}")
        print(f"[+] Screenshot guardado en: {screenshot_path}")
        return body_text

    except Exception as e:
        print("ERROR:", e)
        # fallback: guardar screenshot y page source para debug
        try:
            ts = int(time.time())
            sshot = os.path.join(DEBUG_DIR, f"error_{ts}.png")
            driver.save_screenshot(sshot)
            with open(os.path.join(DEBUG_DIR, f"page_error_{ts}.html"), "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            print(f"[i] Capturas de debug: {sshot}, page_error_{ts}.html")
        except:
            pass
        return None
    finally:
        if driver:
            print("Cerrando navegador en 8 segundos...")
            try:
                time.sleep(8)
            except KeyboardInterrupt:
                pass
            try:
                driver.quit()
            except:
                pass

# ---------- Main ----------
if __name__ == "__main__":
    print("="*60)
    print("CONSULTA EPS - ADRES (human-in-the-loop)")
    print("="*60)
    cedula = DEFAULT_CEDULA or input("Ingresa número de cédula (Enter para usar ejemplo 1006881471): ").strip()
    if not cedula:
        cedula = "1006881471"
        print(f"Usando: {cedula}")

    if not cedula.isdigit():
        print("La cédula debe contener solo números. Abortando.")
        exit(1)

    resultado = ejecutar_consulta_con_human_in_loop(cedula)
    if resultado:
        print("\n==> Consulta completada. Revisa la carpeta 'adres_output' para resultados.")
    else:
        print("\n==> La consulta no pudo completarse. Revisa la carpeta 'debug' para más información.")



