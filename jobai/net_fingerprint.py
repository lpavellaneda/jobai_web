"""curl_cffi ya replica el JA3/JA4 de Chrome (lo que en Kotlin/OkHttp era
imposible sin Cronet). Esto solo centraliza headers y la sesion compartida."""
from curl_cffi import requests as cffi_requests

IMPERSONATE = "chrome124"

UA_CHROME = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

HEADERS_BASE = {
    "User-Agent": UA_CHROME,
    "sec-ch-ua": '"Not/A)Brand";v="8", "Chromium";v="126", "Google Chrome";v="126"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
}


def nueva_sesion():
    s = cffi_requests.Session(impersonate=IMPERSONATE)
    s.headers.update(HEADERS_BASE)
    return s


def headers_documento(referer=None, accept_language="es-PE,es;q=0.9"):
    h = {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": accept_language,
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
    }
    if referer:
        h["Referer"] = referer
    return h


def headers_xhr(referer=None, accept="text/html,application/xhtml+xml,*/*;q=0.9", accept_language="es-PE,es;q=0.9"):
    h = {
        "Accept": accept,
        "Accept-Language": accept_language,
        "X-Requested-With": "XMLHttpRequest",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
    }
    if referer:
        h["Referer"] = referer
    return h
