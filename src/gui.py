#!/usr/bin/env python3
"""
Módulo de interfaz gráfica para resolución manual de CAPTCHA.
Proporciona una ventana Tkinter para que el usuario ingrese el CAPTCHA.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional, Any, Dict
from PIL import Image, ImageTk
from pathlib import Path


class CaptchaGUI:
    """
    Interfaz gráfica para resolución manual de CAPTCHA.

    Muestra una imagen del CAPTCHA y solicita al usuario que ingrese
    los caracteres que ve en la imagen.
    """

    def __init__(self, image_path: str, on_submit: Callable[[Optional[str]], None]) -> None:
        """
        Inicializa la GUI del CAPTCHA.

        Args:
            image_path: Ruta a la imagen del CAPTCHA
            on_submit: Callback que se ejecuta cuando el usuario envía el CAPTCHA
        """
        self.root = tk.Tk()
        self.root.title("Resolver CAPTCHA - ADRES")
        self.on_submit = on_submit

        # Cargar y mostrar imagen del CAPTCHA
        self._load_and_display_image(image_path)

        # Crear frame de entrada
        self._create_input_frame()

        # Crear botones
        self._create_buttons()

        # Configurar ventana
        self.entry.bind("<Return>", lambda e: self._submit())
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))

    def _load_and_display_image(self, image_path: str) -> None:
        """Carga y muestra la imagen del CAPTCHA escalada si es necesaria."""
        img = Image.open(image_path)

        # Escalar imagen si es muy grande
        max_width = 800
        if img.width > max_width:
            ratio = max_width / img.width
            new_size = (int(img.width * ratio), int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)

        self.tkimg = ImageTk.PhotoImage(img)
        label = ttk.Label(self.root, image=self.tkimg)
        label.pack(padx=8, pady=8)

    def _create_input_frame(self) -> None:
        """Crea el frame con el campo de entrada del CAPTCHA."""
        frame = ttk.Frame(self.root)
        frame.pack(padx=8, pady=(0, 8), fill="x")

        ttk.Label(frame, text="Ingrese los números del CAPTCHA:").pack(anchor="w")

        self.entry = ttk.Entry(frame, font=("Segoe UI", 14))
        self.entry.pack(fill="x", pady=6)
        self.entry.focus()

    def _create_buttons(self) -> None:
        """Crea los botones de Enviar y Cancelar."""
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(padx=8, pady=(0, 12))

        submit_btn = ttk.Button(btn_frame, text="Enviar", command=self._submit)
        submit_btn.grid(row=0, column=0, padx=6)

        cancel_btn = ttk.Button(btn_frame, text="Cancelar", command=self._cancel)
        cancel_btn.grid(row=0, column=1, padx=6)

    def _submit(self) -> None:
        """Maneja el envío del CAPTCHA ingresado por el usuario."""
        value = self.entry.get().strip()
        if not value:
            messagebox.showwarning(
                "Aviso",
                "Ingresa el código del CAPTCHA antes de enviar."
            )
            return

        self.on_submit(value)
        self.root.destroy()

    def _cancel(self) -> None:
        """Maneja la cancelación de la resolución del CAPTCHA."""
        self.on_submit(None)
        self.root.destroy()

    def show(self) -> None:
        """Muestra la ventana y espera interacción del usuario."""
        self.root.mainloop()


def get_captcha_from_user(captcha_image_path: str) -> Optional[str]:
    """
    Muestra una GUI para que el usuario resuelva el CAPTCHA manualmente.

    Args:
        captcha_image_path: Ruta a la imagen del CAPTCHA

    Returns:
        El texto del CAPTCHA ingresado por el usuario, o None si se cancela
    """
    result_container: Dict[str, Optional[str]] = {"value": None}

    def on_submit(value: Optional[str]) -> None:
        result_container["value"] = value

    gui = CaptchaGUI(captcha_image_path, on_submit)
    gui.show()

    return result_container["value"]
