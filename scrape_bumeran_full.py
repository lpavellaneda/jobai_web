"""Descarga el catalogo completo de avisos de Bumeran Peru via /api/avisos/searchV2.

Uso:  python scrape_bumeran_full.py [salida.json]

Pagina sin filtros (query vacio) con pageSize=200 hasta agotar el total.
Guarda un JSON con los items crudos deduplicados por id.
"""
import json
import math
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")

from jobai import net_fingerprint

BASE = "https://www.bumeran.com.pe/api/avisos/searchV2"
PAGE_SIZE = 200
WORKERS = 5
REINTENTOS = 4

HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Accept-Language": "es-PE,es;q=0.9",
    "Referer": "https://www.bumeran.com.pe/",
    "Origin": "https://www.bumeran.com.pe",
    "x-site-id": "BMPE",
}

_lock = threading.Lock()
_local = threading.local()


def _sesion():
    if not hasattr(_local, "s"):
        _local.s = net_fingerprint.nueva_sesion()
    return _local.s


def fetch_page(page, sort="RECIENTES"):
    url = f"{BASE}?pageSize={PAGE_SIZE}&page={page}&sort={sort}"
    payload = {"filtros": [], "query": ""}
    for intento in range(REINTENTOS):
        try:
            r = _sesion().post(url, json=payload, headers=HEADERS, timeout=45)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 * (intento + 1))
                continue
            print(f"  page={page} HTTP {r.status_code}")
            print(f"  headers respuesta: {dict(r.headers)}")
            print(f"  body respuesta (primeros 1500 chars): {r.text[:1500]!r}")
            return None
        except Exception as e:
            if intento == REINTENTOS - 1:
                print(f"  page={page} fallo definitivo: {e}")
                return None
            time.sleep(2 * (intento + 1))
    return None


def main():
    salida = Path(sys.argv[1] if len(sys.argv) > 1 else "bumeran_full.json")
    t0 = time.time()

    print("Consultando total...")
    primera = fetch_page(0)
    if not primera:
        print("No se pudo leer la primera pagina."); return 1
    total = primera.get("total") or 0
    n_pag = math.ceil(total / PAGE_SIZE)
    print(f"total={total} -> {n_pag} paginas de {PAGE_SIZE}")

    avisos = {}
    facetas = {}

    def registrar(data, page):
        if not data:
            return 0
        with _lock:
            for f in data.get("filters") or []:
                tipo = f.get("type")
                if tipo and tipo not in facetas:
                    facetas[tipo] = [
                        {"id": x.get("id"), "slug": x.get("idSemantico"),
                         "nombre": x.get("name"), "cantidad": x.get("quantity")}
                        for x in (f.get("facets") or [])
                    ]
            nuevos = 0
            for it in data.get("content") or []:
                i = it.get("id")
                if i is not None and i not in avisos:
                    avisos[i] = it
                    nuevos += 1
            hechas = registrar.n = getattr(registrar, "n", 0) + 1
        if hechas % 10 == 0 or hechas == n_pag:
            print(f"  {hechas}/{n_pag} paginas | {len(avisos)} avisos | {time.time()-t0:.0f}s")
        return nuevos

    registrar(primera, 0)

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(lambda p: registrar(fetch_page(p), p), range(1, n_pag)))

    # Segunda pasada por las paginas que quedaron cortas (avisos nuevos desplazan el orden)
    faltan = total - len(avisos)
    if faltan > 200:
        print(f"Faltan ~{faltan}; segunda pasada con sort=RELEVANTES")
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            list(ex.map(lambda p: registrar(fetch_page(p, "RELEVANTES"), p), range(n_pag + 1)))

    lista = sorted(avisos.values(), key=lambda x: x.get("id", 0), reverse=True)
    doc = {
        "generado": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_reportado": total,
        "total_descargado": len(lista),
        "facetas": facetas,
        "avisos": lista,
    }
    salida.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    mb = salida.stat().st_size / 1e6
    print(f"\nListo: {len(lista)} avisos -> {salida} ({mb:.1f} MB) en {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
