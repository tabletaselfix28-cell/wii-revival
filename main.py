import os
import threading
import time
from urllib.parse import urljoin

import requests
from flask import Flask, Response, abort, redirect, render_template, request

app = Flask(__name__)
FLASHCADE_INTERNAL = "http://127.0.0.1:8081"
FLASHCADE_PREFIX = "/flashcade"

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/health")
def health():
    return {"status": "ok", "service": "Wii Revival"}

@app.route("/flashcade", defaults={"path": ""}, methods=["GET", "HEAD", "POST"])
@app.route("/flashcade/<path:path>", methods=["GET", "HEAD", "POST"])
def flashcade_proxy(path):
    # Mantiene todo el tráfico bajo /flashcade; FlashCade escucha solo en localhost.
    target = f"{FLASHCADE_INTERNAL}/{path}"
    if request.query_string:
        target += "?" + request.query_string.decode("latin-1")
    try:
        upstream = requests.request(
            method=request.method,
            url=target,
            headers={
                k: v for k, v in request.headers.items()
                if k.lower() not in ("host", "content-length")
            },
            data=request.get_data(),
            cookies=request.cookies,
            allow_redirects=False,
            timeout=(5, 90),
            stream=True,
        )
    except requests.RequestException:
        return Response(
            "Wii FlashCade todavía no está iniciado. Revisa el registro del servidor.",
            status=503,
            content_type="text/plain; charset=utf-8",
        )

    excluded = {"content-encoding", "content-length", "transfer-encoding", "connection"}
    headers = [(k, v) for k, v in upstream.headers.items() if k.lower() not in excluded]

    # Reescribe redirecciones absolutas/relativas para que la Wii permanezca bajo /flashcade.
    location = upstream.headers.get("Location")
    if location:
        if location.startswith(FLASHCADE_PREFIX):
            pass
        elif location.startswith("/"):
            headers = [(k, v) for k, v in headers if k.lower() != "location"]
            headers.append(("Location", FLASHCADE_PREFIX + location))
        else:
            headers = [(k, v) for k, v in headers if k.lower() != "location"]
            headers.append(("Location", FLASHCADE_PREFIX + "/" + location.lstrip("/")))

    content_type = upstream.headers.get("Content-Type", "")
    body = upstream.content
    # Las páginas antiguas de FlashCade usan rutas absolutas (/lista, /img, etc.).
    # Solo reescribimos HTML/CSS; no tocamos los binarios SWF ni las imágenes.
    if "text/html" in content_type or "text/css" in content_type:
        encoding = upstream.encoding or "utf-8"
        try:
            text = body.decode(encoding, errors="replace")
            for old in ('href="/', "src=\"/", "action=\"/", "url(/", "url('/", 'url("/'):
                new = old.replace("/", FLASHCADE_PREFIX + "/", 1)
                text = text.replace(old, new)
            body = text.encode(encoding, errors="replace")
        except (LookupError, UnicodeError):
            pass

    return Response(body, status=upstream.status_code, headers=headers)

def start_flashcade():
    # Runner separado: el servidor público Flask usa el puerto PORT de Replit.
    # FlashCade queda aislado en 127.0.0.1:8081.
    from wiiflashcade.runner import start
    start()

if __name__ == "__main__":
    threading.Thread(target=start_flashcade, daemon=True).start()
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port, threaded=True)
