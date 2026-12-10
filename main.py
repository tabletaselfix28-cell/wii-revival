
import os
import requests
from flask import Flask, Response, render_template, request, redirect

app = Flask(__name__)

FROGFIND_BASE = os.environ.get(
    "FROGFIND_BASE", "http://frogfind.com"
)

FLASHCADE_INTERNAL = "http://127.0.0.1:8081"


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return {
        "status": "ok",
        "service": "Wii Revival"
    }


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()

    if not query:
        return redirect("/")

    return redirect(
        FROGFIND_BASE + "/search.php?q=" +
        requests.utils.quote(query)
    )


@app.route("/compatibility")
def compatibility():
    return render_template("compatibility.html")


@app.route("/mail")
def mail():
    return """
    <h1>Revival Mail</h1>
    <p>El servicio de correo todavía está en desarrollo.</p>
    <a href="/">Volver al inicio</a>
    """


@app.route("/browser")
def browser():
    return """
    <h1>Wii Revival Browser</h1>
    <p>El navegador simplificado está en desarrollo.</p>
    <a href="/">Volver al inicio</a>
    """


@app.route("/browse")
def browse():
    url = request.args.get("url", "").strip()

    if not url.startswith(("http://", "https://")):
        return "Dirección no válida", 400

    return """
    <h1>Wii Revival Browser</h1>
    <p>El proxy web está en desarrollo.</p>
    <a href="/">Volver al inicio</a>
    """


@app.route("/flashcade", defaults={"path": ""})
@app.route("/flashcade/<path:path>")
def flashcade(path):
    target = FLASHCADE_INTERNAL + "/" + path

    if request.query_string:
        target += "?" + request.query_string.decode("latin-1")

    try:
        response = requests.get(
            target,
            timeout=15,
            allow_redirects=False
        )
    except requests.RequestException:
        return (
            "<h1>Wii FlashCade</h1>"
            "<p>El servidor interno todavía no está conectado.</p>"
            '<a href="/">Volver al inicio</a>',
            503
        )

    content = response.content
    content_type = response.headers.get(
        "Content-Type", "text/html"
    )

    if "text/html" in content_type:
        html = content.decode("utf-8", errors="replace")
        html = html.replace('href="/', 'href="/flashcade/')
        html = html.replace('src="/', 'src="/flashcade/')
        content = html.encode("utf-8")

    return Response(
        content,
        status=response.status_code,
        content_type=content_type
    )


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
