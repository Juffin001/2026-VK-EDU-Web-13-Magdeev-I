import json
import time
from html import escape
from pathlib import Path
from urllib.parse import parse_qs

BASE_DIR = Path(__file__).resolve().parent
DOCUMENT_SIZE = 16 * 1024


def make_document():
    timestamp = f"{time.time_ns():020d}"

    prefix = (
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        "<title>Benchmark</title></head><body>"
        f"<p>Generated: {timestamp}</p><pre>"
    ).encode("utf-8")

    suffix = b"</pre></body></html>"
    padding = b"." * (DOCUMENT_SIZE - len(prefix) - len(suffix))

    return prefix + padding + suffix


def respond(start_response, status, body):
    start_response(status, [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body))),
    ])
    return [body]


def application(environ, start_response):
    path = environ.get("PATH_INFO", "/")

    if path == "/sample.html":
        try:
            body = (BASE_DIR / "staticfiles" / "sample.html").read_bytes()
        except FileNotFoundError:
            return respond(
                start_response,
                "404 Not Found",
                b"File not found",
            )

        return respond(start_response, "200 OK", body)

    if path == "/bench/dynamic":
        return respond(start_response, "200 OK", make_document())

    if path != "/":
        return respond(start_response, "404 Not Found", b"Not found")

    get_params = parse_qs(
        environ.get("QUERY_STRING", ""),
        keep_blank_values=True,
    )

    post_params = {}

    if environ.get("REQUEST_METHOD") == "POST":
        content_type = environ.get("CONTENT_TYPE", "").split(";")[0]

        if content_type != "application/x-www-form-urlencoded":
            return respond(
                start_response,
                "415 Unsupported Media Type",
                b"Use application/x-www-form-urlencoded",
            )

        try:
            length = int(environ.get("CONTENT_LENGTH") or "0")

            if length < 0:
                raise ValueError("Negative body length")

            body = environ["wsgi.input"].read(length).decode("utf-8")
        except (ValueError, UnicodeError):
            return respond(
                start_response,
                "400 Bad Request",
                b"Invalid body",
            )

        post_params = parse_qs(body, keep_blank_values=True)

    get_text = escape(
        json.dumps(get_params, ensure_ascii=False, indent=2)
    )
    post_text = escape(
        json.dumps(post_params, ensure_ascii=False, indent=2)
    )

    body = (
        "<!doctype html><html><head><meta charset=\"utf-8\"></head>"
        "<body>"
        f"<h1>GET</h1><pre>{get_text}</pre>"
        f"<h1>POST</h1><pre>{post_text}</pre>"
        "</body></html>"
    ).encode("utf-8")

    return respond(start_response, "200 OK", body)