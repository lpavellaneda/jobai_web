"""Port de AreaClassifier.kt."""
import re

from .texto import norm

_REGLAS_ORIGEN = [
    (re.compile(r"logistica|almacen|compras|distribucion|expedicion|supply|inventario"), "Logistica / Cadena de Suministro"),
    (re.compile(r"operacion|produccion|planta|mantenimiento|manufactura"), "Operaciones y Produccion"),
    (re.compile(r"calidad|sig|ssoma|procesos"), "Calidad y Procesos"),
    (re.compile(r"sistemas|tecnologia|software|\bti\b|data"), "Tecnologia / TI"),
    (re.compile(r"comercial|ventas|marketing"), "Comercial / Ventas"),
    (re.compile(r"administra|finanza|contabi"), "Administracion y Finanzas"),
    (re.compile(r"recursos humanos|rrhh|gestion humana"), "Recursos Humanos"),
]

_REGLAS_TEXTO = [
    (re.compile(r"\b(logistica|logistico|almacen|almacenes|inventario|inventarios|compras|despacho|"
                r"distribucion|embarque|flotas|transporte|cadena de suministro|supply chain|kardex|"
                r"picking|packing)\b"), "Logistica / Cadena de Suministro"),
    (re.compile(r"\b(operaciones|operacion|produccion|planta|mantenimiento|manufactura|procesos|"
                r"mejora continua|planeamiento de la produccion|pcp)\b"), "Operaciones y Produccion"),
    (re.compile(r"\b(calidad|aseguramiento|sig|ssoma|seguridad industrial|control de calidad|"
                r"auditoria de procesos)\b"), "Calidad y Procesos"),
    (re.compile(r"\b(sistemas|software|desarrollador|programador|tecnologia|it|ti|devops|data|"
                r"analitica|bi|backend|frontend|fullstack)\b"), "Tecnologia / TI"),
    (re.compile(r"\b(ventas|comercial|ejecutivo de ventas|kam|key account|marketing|telemarketing)\b"), "Comercial / Ventas"),
    (re.compile(r"\b(administra|administracion|finanzas|contabilidad|tesoreria|facturacion|cobranzas)\b"), "Administracion y Finanzas"),
    (re.compile(r"\b(recursos humanos|rrhh|gestion humana|talento humano|seleccion|reclutamiento)\b"), "Recursos Humanos"),
]


def clasificar_area(puesto, descripcion="", area_original=""):
    if area_original and area_original.strip():
        norm_orig = norm(area_original)
        for patron, etiqueta in _REGLAS_ORIGEN:
            if patron.search(norm_orig):
                return etiqueta
        return area_original.strip()

    texto = norm(f"{puesto} {descripcion}")
    for patron, etiqueta in _REGLAS_TEXTO:
        if patron.search(texto):
            return etiqueta
    return "Ingenieria / Operaciones"
