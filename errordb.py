"""
tk_errors.py
Muestra errores críticos de inicio con una ventana tkinter y termina el proceso.
"""

import tkinter as tk
from tkinter import messagebox
import sys


def errordb(titulo: str, mensaje: str):
    """Muestra un messagebox de error y cierra la aplicación."""
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(title=titulo, message=mensaje)
    root.destroy()
    sys.exit(1)