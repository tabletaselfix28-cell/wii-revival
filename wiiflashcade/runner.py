"""Arranque interno de FlashCade.

Pega el servidor original en wiiflashcade/servidor.py. Este adaptador espera
que ese módulo exponga Manejador y las funciones de preparación indicadas.
No ejecuta el servidor original en el puerto público de Replit.
"""
import threading
from http.server import ThreadingHTTPServer

_started = False
_lock = threading.Lock()

def start():
    global _started
    with _lock:
        if _started:
            return
        _started = True

    try:
        from . import servidor
    except ImportError as exc:
        print("[FlashCade] Falta wiiflashcade/servidor.py:", exc)
        return

    # El servidor original compartido define Manejador. Si tiene una función
    # preparar(), la ejecutamos para crear carpetas/cargar cachés.
    preparar = getattr(servidor, "preparar", None)
    if callable(preparar):
        preparar()

    handler = getattr(servidor, "Manejador", None)
    if handler is None:
        print("[FlashCade] No se encontró Manejador en servidor.py.")
        return

    httpd = ThreadingHTTPServer(("127.0.0.1", 8081), handler)
    print("[FlashCade] Servidor interno listo en 127.0.0.1:8081")
    httpd.serve_forever()
