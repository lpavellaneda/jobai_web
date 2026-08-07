"""Puntua bumeran_full.json contra el perfil de Leonardo y arma el reporte HTML.

Uso:  python generar_reporte_leo.py [entrada.json] [salida.html]
"""
import html
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.stdout.reconfigure(encoding="utf-8")

from jobai import area_classifier
from jobai.texto import norm, clave_empresa
from perfil_leo import (PERFIL, SKILL_NOMBRES, BRECHA_NOMBRES, NIVELES,
                        DESGLOSE_ETIQUETAS, DESGLOSE_MAX, FLAG_MOD_DUDA, FLAG_DUP,
                        modalidad_declarada, evaluar)

# Palabras que no distinguen una vacante de otra al agrupar duplicados
_VACIAS = {"de", "del", "la", "el", "los", "las", "para", "con", "por", "en", "y", "o",
           "un", "una", "al", "se", "su", "sus", "the", "of", "and"}
_SOLO_LETRAS = re.compile(r"[^a-z0-9 ]")


def clave_vacante(titulo, empresa):
    """Misma empresa + mismo conjunto de palabras del titulo = misma vacante.

    Usa conjunto y no secuencia porque los reclutadores reordenan el titulo al
    republicar ("Planeamiento y Control Financiero" / "Planeamiento Financiero
    y Control").
    """
    t = _SOLO_LETRAS.sub(" ", norm(titulo))
    palabras = frozenset(p for p in t.split() if len(p) > 2 and p not in _VACIAS)
    return (clave_empresa(empresa), palabras)

# Se embebe la descripcion COMPLETA de todos los avisos: ~59 MB de texto sobre
# 34,683 avisos (promedio 1,711 caracteres, el mas largo 7,239). El extracto de
# la tarjeta se recorta en el navegador, asi no se guarda el texto dos veces.
LARGO_DESC = 8000

_TAGS = re.compile(r"<[^>]+>")
_ESPACIOS = re.compile(r"\s+")
_ENTIDADES = re.compile(r"&(?:amp|quot|apos|nbsp|lt|gt|#\d+|#x[0-9a-fA-F]+);")


def limpiar(txt):
    if not txt:
        return ""
    t = _TAGS.sub(" ", txt)
    t = html.unescape(t)
    t = unicodedata.normalize("NFKC", t)
    return _ESPACIOS.sub(" ", t).strip()


def dias_desde(fecha_str):
    """Acepta 'DD-MM-YYYY' y 'DD-MM-YYYY HH:MM:SS'."""
    if not fecha_str:
        return None
    try:
        d = datetime.strptime(fecha_str.split(" ")[0], "%d-%m-%Y")
        return (datetime.now() - d).days
    except Exception:
        return None


def antiguedad(it):
    """Días desde la última actualización del aviso, no desde su publicación.

    Es lo que muestra Bumeran ("Actualizado hace más de 15 días") y lo que de
    verdad importa: un aviso de julio que el reclutador tocó ayer sigue vivo.
    """
    mod = dias_desde(it.get("fechaModificado"))
    pub = dias_desde(it.get("fechaPublicacion"))
    if mod is None:
        return pub
    if pub is None:
        return mod
    return min(mod, pub)


_MESES_EN = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
             "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}





FUENTES = ["Bumeran"]


def modalidad_idx(m):
    n = (m or "").lower()
    if "remot" in n:
        return 2
    if "brid" in n:
        return 1
    return 0


MODALIDADES = ["Presencial", "Híbrido", "Remoto"]


def provincia_de(ubicacion):
    if not ubicacion:
        return "No especificado"
    partes = [p.strip() for p in ubicacion.split(",") if p.strip()]
    return partes[-1] if partes else "No especificado"


class Indice:
    """Deduplica strings y devuelve indices (achica mucho el JSON embebido)."""

    def __init__(self):
        self.lista = []
        self._m = {}

    def __call__(self, s):
        s = s or "—"
        i = self._m.get(s)
        if i is None:
            i = len(self.lista)
            self._m[s] = i
            self.lista.append(s)
        return i


def main():
    entrada = Path(sys.argv[1] if len(sys.argv) > 1 else "bumeran_full.json")
    salida = Path(sys.argv[2] if len(sys.argv) > 2 else "empleos_leo.html")
    plantilla = Path(__file__).parent / "templates" / "reporte_leo.html"

    print(f"Leyendo {entrada} ...")
    doc = json.loads(entrada.read_text(encoding="utf-8"))
    avisos = doc["avisos"]
    print(f"{len(avisos)} avisos")

    # idArea -> nombre, desde las facetas (la faceta trae el id como string)
    area_por_id = {}
    for f in doc.get("facetas", {}).get("area", []):
        if f.get("id") is not None:
            area_por_id[str(f["id"])] = f.get("nombre") or ""

    IE, IU, IA, IP, IR = Indice(), Indice(), Indice(), Indice(), Indice()
    filas, descripciones, claves = [], [], []
    conflictos_mod = 0

    for it in avisos:
        titulo = limpiar(it.get("titulo"))
        if not titulo:
            continue
        detalle = limpiar(it.get("detalle"))
        ubicacion = (it.get("localizacion") or "").strip()
        dias = antiguedad(it)

        # El campo de Bumeran pierde contra lo que el aviso dice en el cuerpo
        mod_campo = modalidad_idx(it.get("modalidadTrabajo"))
        mod_texto = modalidad_declarada(norm(f"{titulo} {detalle}"))
        if mod_texto is not None and mod_texto != mod_campo:
            modalidad, mod_en_duda = mod_texto, True
            conflictos_mod += 1
        else:
            modalidad, mod_en_duda = mod_campo, False
        empresa = "Confidencial" if it.get("confidencial") else (it.get("empresa") or "Confidencial")

        area_raw = area_por_id.get(str(it.get("idArea")), "")
        area = area_classifier.clasificar_area(titulo, detalle, area_raw)

        ev = evaluar(titulo, detalle, ubicacion, modalidad, dias)
        if mod_en_duda:
            ev["flags"] |= FLAG_MOD_DUDA

        filas.append([
            it.get("id"), titulo, IE(empresa), IU(ubicacion or "—"), IP(provincia_de(ubicacion)),
            IA(area), modalidad, dias if dias is not None else -1,
            ev["score"], ev["nivel"], ev["anios"] if ev["anios"] is not None else -1,
            ev["skills"], ev["flags"], ev["brechas"], ev["desglose"], IR(ev["rol"]),
            mod_campo, 1, 0, -1,
        ])
        descripciones.append(detalle)
        claves.append(clave_vacante(titulo, empresa))

    # ── Duplicados: la misma vacante republicada varias veces ──
    grupos = {}
    for pos, k in enumerate(claves):
        grupos.setdefault(k, []).append(pos)
    repetidos = 0
    for k, miembros in grupos.items():
        if len(miembros) < 2:
            continue
        # Despues, la publicacion mas reciente; a igualdad, la de mayor score.
        principal = min(miembros, key=lambda p: (-filas[p][18],
                                                 filas[p][7] if filas[p][7] >= 0 else 999,
                                                 -filas[p][8]))
        filas[principal][17] = len(miembros)
        for p in miembros:
            if p != principal:
                filas[p][12] |= FLAG_DUP
                repetidos += 1

    orden = sorted(range(len(filas)), key=lambda i: (-filas[i][8], filas[i][7] if filas[i][7] >= 0 else 999))
    filas_ord = [filas[i] for i in orden]
    desc_ord = [descripciones[i] for i in orden]

    desc_map = {}
    for pos in range(len(filas_ord)):
        d = desc_ord[pos]
        if d:
            desc_map[pos] = d[:LARGO_DESC] + ("…" if len(d) > LARGO_DESC else "")

    scores = [f[8] for f in filas_ord]
    stats = {
        "total": len(filas_ord),
        "excelentes": sum(1 for s in scores if s >= 70),
        "buenos": sum(1 for s in scores if 55 <= s < 70),
        "medios": sum(1 for s in scores if 40 <= s < 55),
        "hoy": sum(1 for f in filas_ord if f[7] == 0),
        "semana": sum(1 for f in filas_ord if 0 <= f[7] <= 7),
        "remoto": sum(1 for f in filas_ord if f[6] == 2),
        "empresas": len(IE.lista),
    }

    top_empresas = Counter(
        IE.lista[f[2]] for f in filas_ord[:1500] if IE.lista[f[2]] != "Confidencial"
    ).most_common(12)

    # Histograma de afinidad en tramos de 10 y volumen publicado por dia (ultimos 21)
    hist = [0] * 10
    for s in scores:
        hist[min(s // 10, 9)] += 1
    por_dia = Counter(f[7] for f in filas_ord if 0 <= f[7] <= 20)
    serie_dias = [[d, por_dia.get(d, 0)] for d in range(20, -1, -1)]

    db = {
        "generado": doc.get("generado", ""),
        "perfil": PERFIL,
        "E": IE.lista, "U": IU.lista, "P": IP.lista, "A": IA.lista,
        "M": MODALIDADES, "N": NIVELES, "S": SKILL_NOMBRES, "B": BRECHA_NOMBRES,
        "R": IR.lista, "DG": DESGLOSE_ETIQUETAS, "DGMAX": DESGLOSE_MAX, "FU": FUENTES,
        "stats": stats, "topEmpresas": top_empresas,
        "hist": hist, "serieDias": serie_dias,
        "avisos": filas_ord,
        "desc": desc_map,
    }

    data = json.dumps(db, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    tpl = plantilla.read_text(encoding="utf-8")
    salida.write_text(tpl.replace("/*__DATA__*/null", data), encoding="utf-8")

    mb = salida.stat().st_size / 1e6
    print(f"\n{stats['total']} avisos puntuados")
    print(f"  modalidad corregida contra el texto: {conflictos_mod}")
    print(f"  republicaciones colapsadas: {repetidos}")
    print(f"  >=70 (muy alto): {stats['excelentes']}")
    print(f"  55-69 (alto):    {stats['buenos']}")
    print(f"  40-54 (medio):   {stats['medios']}")
    print(f"  publicados hoy:  {stats['hoy']} | ultima semana: {stats['semana']}")
    print(f"\nTop 10 del ranking:")
    for f in filas_ord[:10]:
        print(f"  {f[8]:3d}  {f[1][:58]:60s} {IE.lista[f[2]][:26]}")
    print(f"\nListo -> {salida} ({mb:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
