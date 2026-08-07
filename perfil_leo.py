"""Perfil de Leonardo Avellaneda + motor de scoring de avisos.

Todo lo ajustable vive aca: si cambia el foco de busqueda, se editan estas
tablas y se vuelve a correr generar_reporte_leo.py (no hace falta re-scrapear).
"""
import re

from jobai.texto import norm

PERFIL = {
    "nombre": "Leonardo Paulo Avellaneda Taype",
    "corto": "Leonardo Avellaneda",
    "titular": "Egresado de Ingenieria Industrial (PUCP) · Control de Gestion & BI",
    "ciudad": "Lima",
}

# ─────────────── 1. Afinidad de rol por titulo (0-40, se toma el maximo) ───────────────
ROLES = [
    (40, "Control de gestion / Presupuestos", [
        "control de gestion", "controller", "control presupuestal", "presupuest",
        "planeamiento financiero", "fp&a", "planeamiento y control", "control de costos",
        "costos y presupuestos", "analista de costos", "planeamiento comercial",
    ]),
    (38, "Business Intelligence / Datos", [
        "business intelligence", "inteligencia de negocios", "analista bi", "analista de bi",
        "power bi", "analista de datos", "data analyst", "analitica", "analytics",
        "cientifico de datos", "reporteria", "analista de informacion",
        # titulos en ingles: son el mismo puesto con otro nombre
        "business specialist", "business analyst", "business partner de datos",
        "data specialist", "reporting analyst", "mis analyst",
    ]),
    (37, "Analisis comercial", [
        "analista comercial", "inteligencia comercial", "analista de ventas",
        "planeamiento comercial", "trade analyst", "sales analyst", "revenue analyst",
        "analista de canal", "gestion comercial",
    ]),
    (34, "Procesos / Mejora continua", [
        "mejora continua", "mejora de procesos", "analista de procesos", "ingeniero de procesos",
        "excelencia operacional", "productividad", "gestion de procesos", "metodos y tiempos",
        "estandarizacion", "lean", "six sigma", "organizacion y metodos",
    ]),
    (33, "Planeamiento / Demand planning", [
        "planeamiento", "planning", "planner", "demand", "s&op", "pcp",
        "programacion de la produccion", "abastecimiento y planeamiento",
    ]),
    (32, "Logistica / Inventarios / Supply chain", [
        "inventario", "almacen", "logistic", "abastecimiento", "supply chain",
        "cadena de suministro", "compras", "comercio exterior", "importaciones",
        "distribucion", "despacho", "trafico", "aduan",
    ]),
    (30, "Gestion / Proyectos / PMO", [
        "gestion de proyectos", "pmo", "analista de gestion", "control de proyectos",
        "analista de proyectos", "planeamiento estrategico", "analista organizacional",
    ]),
    (28, "Ingenieria industrial / Trainee", [
        "ingeniero industrial", "ingenieria industrial", "trainee", "practicante",
        "joven profesional", "programa de talento", "semillero", "graduate",
    ]),
    (26, "Finanzas / Administracion", [
        "finanzas", "financiero", "tesoreria", "contable", "contabilidad",
        "facturacion", "administrativo", "administracion", "credito", "riesgos",
    ]),
    (22, "Operaciones", [
        "operaciones", "produccion", "manufactura", "calidad", "ssoma", "mantenimiento",
    ]),
    (16, "Generico analista/asistente", [
        "analista", "asistente", "auxiliar", "especialista", "coordinador",
    ]),
]

# Puestos claramente fuera de perfil: se marcan y su score se topea.
FUERA_DE_PERFIL = [
    "asesor de ventas", "ejecutivo de ventas", "ejecutivo comercial", "vendedor", "vendedora",
    "fuerza de ventas", "asesor comercial", "call center", "teleoperador", "telemarketing",
    "promotor", "promotora", "impulsador", "impulsadora", "mercaderista", "cajero", "cajera",
    "mozo", "moza", "cocinero", "cocinera", "chef", "barista", "bartender", "azafata",
    "enfermer", "medico", "obstetra", "tecnico de enfermeria", "odontolog", "nutricionista",
    "psicolog", "veterinari", "docente", "profesor", "tutor", "abogado", "asistente legal",
    "conductor", "chofer", "repartidor", "motorizado", "operario", "estibador", "ayudante de",
    "vigilante", "agente de seguridad", "limpieza", "conserje", "jardinero",
    "gasfitero", "electricista", "soldador", "mecanico", "carpintero", "albanil", "pintor",
    "peluquer", "estilista", "cosmetolog", "masajista", "recepcionista", "anfitrion",
    "community manager", "diseñador grafico", "disenador grafico", "fotografo", "redactor",
    "cobranza telefonica", "gestor de cobranza", "captador", "afiliador", "counter",
]

# ─────────────── 2. Skills tecnicos (0-25 acumulado, tope 25) ───────────────
SKILLS = [
    ("Power BI",        6, [r"power\s?bi"]),
    ("SQL",             5, [r"\bsql\b", r"sql server", r"\bmysql\b", r"postgre"]),
    ("SAP",             5, [r"\bsap\b", r"sap b1", r"business one", r"\bhana\b"]),
    ("Presupuestos",    5, [r"presupuest"]),
    ("Python",          4, [r"\bpython\b"]),
    ("OPEX/CAPEX",      4, [r"\bopex\b", r"\bcapex\b"]),
    ("Excel avanzado",  4, [r"excel avanzado", r"excel a nivel avanzado", r"excel nivel avanzado",
                            r"macros", r"\bvba\b", r"tablas dinamicas"]),
    ("KPI / Dashboards",3, [r"\bkpis?\b", r"dashboard", r"tablero de control", r"indicadores de gestion"]),
    ("Power Query",     3, [r"power query"]),
    ("Forecast",        3, [r"forecast", r"proyeccion de ventas", r"pronostico"]),
    ("DAX",             3, [r"\bdax\b"]),
    ("BPMN / Bizagi",   3, [r"bizagi", r"\bbpmn\b", r"mapeo de procesos", r"modelamiento de procesos",
                            r"diagrama de flujo"]),
    ("Inventarios/ERI", 3, [r"inventario ciclico", r"\beri\b", r"exactitud de inventario", r"kardex"]),
    ("Lean / Six Sigma",2, [r"\blean\b", r"six sigma", r"\b5s\b", r"kaizen", r"smed"]),
    ("MS Project",      2, [r"ms project", r"msproject", r"\bproject\b\s+(?:para|de)\s+"]),
    ("Power Automate",  2, [r"power automate", r"power apps", r"powerapps"]),
    ("R",               2, [r"\br\s*(?:studio|project)\b", r"lenguaje r\b"]),
    ("Apps Script",     2, [r"apps script", r"google sheets"]),
    ("Excel",           1, [r"\bexcel\b"]),
    # — funcional: lo que realmente hace en Marco Peruana —
    ("Análisis de desviaciones",4,[r"analisis de desviacion", r"desviaciones presupuestal",
                            r"variaciones presupuestal", r"real vs presupuesto", r"\bgap\b analisis"]),
    ("Costos y márgenes",4, [r"analisis de costos", r"estructura de costos", r"margen de contribucion",
                            r"rentabilidad por", r"costeo", r"margenes"]),
    ("Cierre mensual",  4, [r"cierre mensual", r"cierre contable", r"consolidacion mensual",
                            r"conciliacion", r"conciliaciones"]),
    ("Reportería gerencial",3,[r"reporteria", r"reportes gerenciales", r"informes a gerencia",
                            r"presentaciones ejecutivas", r"reportes ejecutivos"]),
    ("Evaluación financiera (ROI)",3,[r"\broi\b", r"\bpayback\b", r"\bvan\b y \btir\b", r"\btir\b",
                            r"evaluacion economica", r"evaluacion financiera", r"business case"]),
    ("Valor ganado (EVM)",2,[r"valor ganado", r"\bevm\b", r"curva s\b", r"avance fisico"]),
    ("Gestión de contratos",3,[r"gestion de contratos", r"administracion de contratos",
                            r"contratos de servicio", r"valorizacion", r"adenda"]),
    ("Compras y proveedores",3,[r"cotizacion", r"cuadro comparativo", r"homologacion de proveedores",
                            r"negociacion con proveedores", r"evaluacion de proveedores"]),
    ("Planeamiento / S&OP",3,[r"\bs&op\b", r"\bmrp\b", r"plan maestro", r"demand planning",
                            r"plan de produccion", r"reposicion"]),
    ("PMBOK / proyectos",2, [r"\bpmbok\b", r"\bpmi\b", r"gestion de proyectos", r"cronograma",
                            r"acta de constitucion", r"\bwbs\b", r"\bedt\b"]),
    ("Capacitación de equipos",2,[r"capacitar", r"capacitacion al equipo", r"entrenamiento del personal",
                            r"transferencia de conocimiento"]),
    ("Sector minero",   4, [r"sector minero", r"mineria", r"minera", r"anglo american", r"antapaccay",
                            r"las bambas", r"cerro verde", r"antamina", r"southern peru",
                            r"unidad minera", r"lubricacion"]),
    ("Estadística",     2, [r"estadistica", r"regresion", r"correlacion", r"muestreo",
                            r"analisis cuantitativo"]),
    ("Análisis de datos",3, [r"data analytics", r"analitica de datos", r"analisis de datos",
                             r"manejo de datos", r"manejo de bases de datos",
                             r"gestion de datos", r"explotacion de datos"]),
]
_SKILLS_RX = [(n, p, re.compile("|".join(pats))) for n, p, pats in SKILLS]
SKILL_NOMBRES = [n for n, _, _ in SKILLS]

# ─────────────── 2b. Stack que NO maneja (penaliza) ───────────────
# Si el aviso exige esto, es curva de aprendizaje real, no un "nice to have".
BRECHAS = [
    ("AWS",             5, [r"\baws\b", r"amazon web services", r"\bec2\b", r"\bs3\b",
                            r"lake formation", r"redshift", r"athena", r"\bglue\b", r"\bemr\b"]),
    ("Azure / GCP",     5, [r"\bazure\b", r"synapse", r"data factory", r"\bgcp\b",
                            r"google cloud", r"big query", r"bigquery"]),
    ("Spark / PySpark", 4, [r"pyspark", r"\bspark\b", r"hadoop", r"\bhive\b", r"\bemr\b"]),
    ("Databricks",      4, [r"databricks", r"snowflake", r"\bdbt\b"]),
    ("Kafka / streaming",4,[r"\bkafka\b", r"streaming", r"\bnifi\b", r"pub\/?sub"]),
    ("Airflow / ETL cloud",3,[r"airflow", r"\bssis\b", r"informatica powercenter", r"\btalend\b",
                            r"pentaho", r"\bdms\b"]),
    ("Docker / K8s",    4, [r"\bdocker\b", r"kubernetes", r"\bk8s\b", r"contenedor"]),
    ("CI/CD / DevOps",  3, [r"ci\/cd", r"jenkins", r"devops", r"terraform", r"ansible"]),
    # ".net" a secas caza el dominio de cualquier link (avature.net, jobs.net…);
    # hay que exigir que se nombre el framework.
    ("Java / .NET / C#",5, [r"\bjava\b(?!script)", r"\basp\.net\b", r"\bdot ?net\b",
                            r"\.net\s+(?:core|framework|mvc)\b", r"\bc#\b", r"c sharp",
                            r"spring boot", r"\bc\+\+\b"]),
    ("Desarrollo web",  5, [r"\breact\b", r"angular", r"\bvue\b", r"node\.?js", r"javascript",
                            r"typescript", r"\bphp\b", r"laravel", r"django", r"\bhtml\b"]),
    ("Scala / Go / Ruby",4,[r"\bscala\b", r"\bgolang\b", r"\bruby\b", r"\bkotlin\b", r"\bswift\b"]),
    ("Tableau / Qlik",  2, [r"\btableau\b", r"\bqlik\b", r"looker", r"micro ?strategy", r"\bsas\b"]),
    ("Oracle / otros ERP",3,[r"\boracle\b", r"\bjde\b", r"\bpeoplesoft\b", r"dynamics 365",
                            r"salesforce", r"\bsiebel\b", r"softland", r"\bbizlink\b"]),
    ("CAD / diseño",    4, [r"autocad", r"solidworks", r"\brevit\b", r"\bcatia\b", r"inventor\b",
                            r"\bsketchup\b"]),
    ("Automatización industrial",4,[r"\bplc\b", r"\bscada\b", r"\bhmi\b", r"tia portal",
                            r"instrumentacion", r"neumatica", r"\bcnc\b"]),
    ("Simulación / MATLAB",3,[r"\bmatlab\b", r"\barena\b", r"promodel", r"flexsim", r"\br3\b"]),
    ("NIIF / auditoría contable",3,[r"\bniif\b", r"\bifrs\b", r"auditoria financiera",
                            r"estados financieros auditados", r"\bppc\b"]),
    ("ISO / auditor líder",3,[r"auditor lider", r"iso 9001", r"iso 14001", r"iso 45001",
                            r"\bohsas\b", r"\bhaccp\b", r"\bbpm\b y", r"\bsgc\b"]),
    ("Diseño gráfico",  3, [r"photoshop", r"illustrator", r"\bfigma\b", r"indesign", r"canva",
                            r"premiere", r"after effects"]),
    ("Marketing digital",3,[r"google ads", r"facebook ads", r"\bseo\b", r"\bsem\b",
                            r"google analytics", r"meta ads", r"pauta digital"]),
    ("Contabilidad SUNAT/PLE",4,[r"\bple\b", r"libros electronicos", r"\bpdt\b", r"\bconcar\b",
                            r"declaraciones juradas", r"detracciones", r"asientos contables",
                            r"plan contable"]),
    ("Planillas / nóminas",4,[r"planillas", r"\bplame\b", r"nomina", r"liquidacion de beneficios",
                            r"\bcts\b y", r"legislacion laboral"]),
    ("SSOMA / seguridad",3, [r"\bssoma\b", r"seguridad y salud ocupacional", r"ley 29783",
                            r"\biperc\b", r"matriz de riesgos", r"prevencionista"]),
    ("Farmacéutico / DIGEMID",4,[r"digemid", r"\bbpm\b y \bbpa\b", r"buenas practicas de almacenamiento",
                            r"quimico farmaceutico", r"registro sanitario"]),
    ("Soporte TI / redes",4,[r"\bccna\b", r"help ?desk", r"soporte tecnico", r"mesa de ayuda",
                            r"redes lan", r"servidores windows", r"active directory"]),
    ("Ciberseguridad",  4, [r"ciberseguridad", r"\bsoc\b", r"pentest", r"iso 27001", r"\bsiem\b"]),
    ("Machine learning",4, [r"machine learning", r"deep learning", r"modelos predictivos",
                            r"\bnlp\b", r"redes neuronales", r"scikit"]),
    ("Topografía / obra",4, [r"topografia", r"metrados", r"\bs10\b", r"expediente tecnico",
                            r"residente de obra", r"supervision de obra"]),
    ("Licencia A-II/A-III",3,[r"licencia a-?i{2,3}", r"licencia a2", r"licencia a3",
                            r"brevete profesional"]),
    ("Portugués",       2, [r"portugues", r"\bpt-br\b"]),
]
_BRECHAS_RX = [(n, p, re.compile("|".join(pats))) for n, p, pats in BRECHAS]
BRECHA_NOMBRES = [n for n, _, _ in BRECHAS]

# ─────────────── 3. Carrera solicitada ───────────────
_RX_IND = re.compile(r"ingenieria industrial|ing\.? industrial|ingeniero\(a\) industrial|"
                     r"ing industrial")
_RX_AFIN = re.compile(r"ingenieria de gestion|ingenieria empresarial|ingenieria economica|"
                      r"ingenieria de produccion|ingenieria de negocios|carreras afines|"
                      r"afines a la carrera|o afines|carrera afin")
_RX_ADM = re.compile(r"administracion de empresas|administracion|economia|contabilidad|"
                     r"negocios internacionales|estadistica|finanzas")
# Carreras que NO son la suya: si el aviso pide solo esto, es un descarte real
_RX_OTRA_ING = re.compile(r"ingenieria de sistemas|ingenieria de software|ingenieria informatica|"
                          r"ciencias de la computacion|ingenieria mecatronica|ingenieria electronica|"
                          r"ingenieria electrica|ingenieria civil|ingenieria mecanica|"
                          r"ingenieria quimica|ingenieria de minas|ingenieria geologica|"
                          r"ingenieria ambiental|ingenieria agronoma|ingenieria pesquera|"
                          r"ingenieria alimentaria|ingenieria textil")
_RX_OTRA = re.compile(r"derecho|medicina|enfermeria|psicologia|educacion|arquitectura|"
                      r"comunicacion|diseno grafico|gastronomia|turismo|veterinaria|"
                      r"trabajo social|obstetricia|nutricion")

# ─────────────── 4. Seniority ───────────────
NIVELES = ["Practicante", "Trainee/Junior", "Analista", "Semi senior", "Senior/Especialista",
           "Supervisor/Coordinador", "Jefatura", "Gerencia", "Sin definir"]
_NIVEL_RX = [
    (0,  re.compile(r"practicante|practicas pre|practicas profesionales|pasante|intern\b")),
    (1,  re.compile(r"trainee|junior|\bjr\b|joven profesional|graduate|asistente|auxiliar|aprendiz")),
    (7,  re.compile(r"gerente|gerencia|director|\bhead\b|\bceo\b|\bcfo\b|\bcoo\b|manager")),
    (6,  re.compile(r"\bjefe\b|jefatura|lider de|\blider\b|superintendente")),
    (5,  re.compile(r"supervisor|coordinador|coordinadora")),
    (4,  re.compile(r"\bsenior\b|\bsr\b|especialista|experto|consultor senior")),
    (3,  re.compile(r"semi\s?senior|semi\s?sr")),
    (2,  re.compile(r"analista|ejecutivo|encargado|responsable")),
]
AJUSTE_NIVEL = {0: 14, 1: 14, 2: 10, 3: 4, 4: -14, 5: -12, 6: -25, 7: -35, 8: 0}

# Antes se exigia que la palabra "experiencia" estuviera pegada al numero, y se
# escapaban avisos como "Minima de 4 años en posiciones similares". Ahora se
# buscan todos los "N años" del texto y se decide por el contexto alrededor.
_RX_ANIOS_CAND = re.compile(r"(\d{1,2})\s*(?:\+\s*)?(?:a|-|hasta|o)?\s*(\d{1,2})?\s*a[nñ]os?\b")
_CTX_EXPERIENCIA = re.compile(
    r"experiencia|posiciones? similares|puestos? similares|cargos? similares|"
    r"funciones similares|labores similares|rubros? similares|en el rubro|en el sector|"
    r"desempe[nñ]and|laborand|trabajand|ejercien|liderand|manejand|gestionand|"
    r"en el cargo|en el puesto|en posiciones|comprobables?|acreditad|"
    r"minim[oa] de|al menos|mas de|no menor a")
# "20 años en el mercado" habla de la empresa, no de lo que te piden
_CTX_EMPRESA = re.compile(
    r"en el mercado|de trayectoria|de historia|de fundad|de existencia|de vigencia|"
    r"de garantia|de edad|cumplimos|celebramos|somos una empresa|contamos con|"
    r"lider desde|fundada|presencia de|de respaldo|de experiencia en el mercado|"
    r"colaboradores|sucursales|de experiencia brindando|de experiencia ofreciendo|"
    r"nos avalan|nos respaldan|de experiencia en el sector, |grupo empresarial|"
    r"a nivel nacional e internacional|desde 19|desde 20")
# Tiene ~1.5 años de practicante: 2 años ya es un estiron, 4+ lo deja fuera.
AJUSTE_ANIOS = {0: 10, 1: 10, 2: 4, 3: -6, 4: -16, 5: -24, 6: -30}

# ─────────────── Reparto del puntaje ───────────────
# Los positivos suman exactamente 100 en el caso perfecto; sacar 100 exige que
# TODO calce (rol ideal + cobertura total de skills + pide Industrial + nivel
# junior + 0-1 anios + Lima). Cualquier hueco lo baja.
MAX_ROL, MAX_SKILLS, MAX_CARRERA, MAX_NIVEL, MAX_EXP, MAX_UBI = 34, 24, 12, 14, 10, 6
ESCALA_ROL = MAX_ROL / 40.0          # la tabla ROLES esta expresada sobre 40
PENAL_BRECHA, TOPE_BRECHA = 2.4, 45  # cuanto pesa cada punto de stack ajeno

# ─────────────── 5. Otros ───────────────
_RX_INGLES_AV = re.compile(r"ingles avanzado|ingles fluido|ingles c1|ingles b2|fluent english|"
                           r"advanced english|ingles nivel avanzado")
_RX_TITULADO = re.compile(r"titulado|colegiado|titulo profesional|habilitado|con colegiatura")
_RX_BACHILLER = re.compile(r"bachiller|egresado|egresada|ultimos ciclos|estudiante de")
_RX_SIN_EXP = re.compile(r"sin experiencia|no requiere experiencia|con o sin experiencia|primer empleo")

_RX_LIMA = re.compile(r"\blima\b|callao|miraflores|surco|san isidro|ate\b|villa el salvador|"
                      r"los olivos|san juan|comas|independencia|chorrillos|barranco|magdalena|"
                      r"jesus maria|lince|la molina|surquillo|pueblo libre|san borja|breña|"
                      r"rimac|san miguel|santa anita|puente piedra|carabayllo|lurin|chilca")

FLAG_FUERA, FLAG_INGLES, FLAG_TITULADO, FLAG_SIN_EXP, FLAG_IND, FLAG_REMOTO = 1, 2, 4, 8, 16, 32
FLAG_CARRERA_OTRA, FLAG_BRECHA, FLAG_MOD_DUDA, FLAG_DUP = 64, 128, 256, 512

# ─────────── Modalidad declarada en el texto ───────────
# El campo `modalidadTrabajo` de Bumeran es un desplegable que el reclutador a
# menudo deja en el default, y despues describe la modalidad real en el cuerpo.
# Cuando el texto la declara explicitamente, le creemos al texto.
# 1) Declaracion explicita: "modalidad de trabajo: X". Es la que manda.
_RX_MOD_EXPLICITA = re.compile(
    r"(?:modalidad|esquema|formato|tipo)\s*(?:de\s*(?:trabajo|contrato|labor)\s*)?"
    r"[:\-–]?\s*(?:de\s+)?(?:trabajo\s+)?"
    r"(hibrid[oa]|semi\s?presencial|presencial|remot[oa]|teletrabajo|home\s?office|mixt[oa])")
# 2) Sin declaracion explicita, patrones fuertes que igual son inequivocos.
_RX_MOD_HIBRIDO = re.compile(
    r"semi\s?presencial|trabajo\s+hibrid|esquema\s+hibrid|"
    r"\d\s*(?:a\s*\d\s*)?d[ií]as?\s+(?:a\s+la\s+semana\s+)?"
    r"(?:presencial|en\s+(?:la\s+)?oficina|de\s+oficina|en\s+casa|home\s?office|remot)")
_RX_MOD_REMOTO = re.compile(
    r"100\s*%?\s*remot|full\s?remote|totalmente\s+remot|trabajo\s+remoto|"
    r"desde\s+(?:tu\s+)?casa|desde\s+cualquier\s+(?:lugar|parte)")
_RX_MOD_PRESENCIAL = re.compile(
    r"100\s*%?\s*presencial|totalmente\s+presencial|trabajo\s+presencial|"
    r"labor\s+presencial")

_MOD_PALABRA = [
    (1, re.compile(r"hibrid|semi\s?presencial|mixt")),
    (2, re.compile(r"remot|teletrabajo|home\s?office")),
    (0, re.compile(r"presencial")),
]


def modalidad_declarada(texto_norm):
    """Lo que el aviso dice de su modalidad: 0 presencial / 1 hibrido / 2 remoto.

    None si el texto no la declara (ahi no hay con que contradecir al campo).
    Una declaracion explicita le gana a cualquier patron inferido.
    """
    m = _RX_MOD_EXPLICITA.search(texto_norm)
    if m:
        palabra = m.group(1)
        for idx, rx in _MOD_PALABRA:
            if rx.search(palabra):
                return idx
    if _RX_MOD_HIBRIDO.search(texto_norm):
        return 1
    if _RX_MOD_REMOTO.search(texto_norm):
        return 2
    if _RX_MOD_PRESENCIAL.search(texto_norm):
        return 0
    return None


def _anios_requeridos(txt):
    """Años de experiencia que el aviso exige, o None si no lo dice.

    Se queda con el PRIMER candidato valido, no con el minimo: el aviso enuncia
    primero el requisito que manda. En "minima de 3 años, de los cuales 1 año
    haya sido en posiciones similares" lo que se pide son 3, no 1. Los rangos
    ("de 2 a 4 años") se resuelven dentro de la misma coincidencia tomando el
    extremo inferior, que es el que habilita a postular.
    """
    for m in _RX_ANIOS_CAND.finditer(txt):
        v = int(m.group(1))
        # Arriba de 15 ya no es un requisito de puesto sino la edad de la empresa
        if not 0 <= v <= 15:
            continue
        ventana = _oracion_de(txt, m.start(), m.end())
        if _CTX_EMPRESA.search(ventana):
            continue
        if _CTX_EXPERIENCIA.search(ventana):
            return v
    return None


_CORTE = ".;:•·|¡!¿?"


def _oracion_de(txt, ini, fin, margen=110):
    """Recorta a la oración que contiene el número.

    Con una ventana de caracteres fija, un "contamos con 8,500 colaboradores"
    de la frase anterior contaminaba el requisito real de la frase siguiente.
    """
    izq = max(0, ini - margen)
    for k in range(ini - 1, izq - 1, -1):
        if txt[k] in _CORTE:
            izq = k + 1
            break
    der = min(len(txt), fin + margen)
    for k in range(fin, der):
        if txt[k] in _CORTE:
            der = k
            break
    return txt[izq:der]


_RX_URL = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+|\b[\w.-]+\.(?:com|net|pe|org|io|co|es)"
                     r"(?:\.\w{2})?(?:/\S*)?")


def evaluar(titulo, detalle, ubicacion, modalidad, dias):
    """Devuelve dict con score 0-100 y el desglose que alimenta la UI."""
    t = norm(titulo)
    d = norm(detalle)
    # Las URLs no son requisitos: el link de postulacion metia ".net" y hacia
    # ver un stack de Microsoft donde solo habia un dominio.
    full = _RX_URL.sub(" ", f"{t} {d}")

    # rol
    rol_pts, rol_nombre = 0, "Otro"
    for pts, nombre, claves in ROLES:
        if any(k in t for k in claves):
            rol_pts, rol_nombre = pts, nombre
            break
    if rol_pts == 0:
        for pts, nombre, claves in ROLES[:6]:
            if any(k in d for k in claves):
                rol_pts, rol_nombre = pts * 0.45, nombre + " (en descripcion)"
                break
    rol_pts *= ESCALA_ROL

    flags = 0
    fuera = any(k in t for k in FUERA_DE_PERFIL)
    if fuera:
        flags |= FLAG_FUERA

    # skills que si tiene
    sk_idx, sk_crudo = [], 0
    for i, (nombre, peso, rx) in enumerate(_SKILLS_RX):
        if rx.search(full):
            sk_idx.append(i)
            sk_crudo += peso

    # stack que el aviso exige y el no maneja
    br_idx, br_peso = [], 0
    for i, (nombre, peso, rx) in enumerate(_BRECHAS_RX):
        if rx.search(full):
            br_idx.append(i)
            br_peso += peso

    # Dos condiciones, no una: hay que cubrir buena parte de lo que piden
    # (cobertura) Y que lo tuyo aparezca en cantidad suficiente (presencia).
    # Asi un aviso que solo dice "Excel" no se lleva el puntaje completo.
    cobertura = sk_crudo / (sk_crudo + br_peso) if (sk_crudo + br_peso) else 0.0
    presencia = min(1.0, sk_crudo / 14.0)
    sk_pts = MAX_SKILLS * cobertura * presencia if sk_crudo else 0
    brecha_pen = -min(TOPE_BRECHA, br_peso * PENAL_BRECHA)
    if br_peso >= 6:
        flags |= FLAG_BRECHA

    # carrera
    if _RX_IND.search(d):
        carrera_pts, flags = MAX_CARRERA, flags | FLAG_IND
    elif _RX_ADM.search(d):
        carrera_pts = 6
    elif _RX_OTRA_ING.search(d):
        # pide otra ingenieria y no la suya: no alcanza con el "o afines"
        carrera_pts = 2 if _RX_AFIN.search(d) else -14
        flags |= FLAG_CARRERA_OTRA
    elif _RX_AFIN.search(d):
        carrera_pts = 8
    elif _RX_OTRA.search(d):
        carrera_pts = -10
    else:
        carrera_pts = 4

    # nivel
    nivel = 8
    for idx, rx in _NIVEL_RX:
        if rx.search(t):
            nivel = idx
            break
    if nivel == 8:
        for idx, rx in _NIVEL_RX[:2]:
            if rx.search(d):
                nivel = idx
                break
    nivel_pts = AJUSTE_NIVEL[nivel]

    # experiencia
    anios = _anios_requeridos(d)
    if _RX_SIN_EXP.search(d):
        anios, flags = 0, flags | FLAG_SIN_EXP
    exp_pts = AJUSTE_ANIOS.get(min(anios, 6), 0) if anios is not None else 2

    # Titulos como "Business Specialist" no declaran seniority, pero si el aviso
    # pide 1-2 años el puesto es de entrada: se deduce en vez de dejarlo en cero.
    if nivel == 8 and anios is not None:
        if anios <= 2:
            nivel = 2          # Analista
        elif anios >= 5:
            nivel = 4          # Senior/Especialista
        nivel_pts = AJUSTE_NIVEL[nivel]

    # ubicacion
    u = norm(ubicacion)
    remoto = modalidad == 2
    if remoto:
        flags |= FLAG_REMOTO
        ubi_pts = MAX_UBI
    elif _RX_LIMA.search(u):
        ubi_pts = MAX_UBI
    elif u:
        ubi_pts = 1
    else:
        ubi_pts = 3

    if _RX_INGLES_AV.search(d):
        flags |= FLAG_INGLES
    if _RX_TITULADO.search(d) and not _RX_BACHILLER.search(d):
        flags |= FLAG_TITULADO

    # Sin multiplicador de inflacion: la suma ya esta calibrada sobre 100, asi que
    # el 100 se gana, no se alcanza por recorte del tope.
    if flags & FLAG_INGLES:
        idioma_pen = -5
    else:
        idioma_pen = 0
    bruto = (rol_pts + sk_pts + brecha_pen + carrera_pts + nivel_pts + exp_pts
             + ubi_pts + idioma_pen)
    score = max(0, min(100, round(bruto)))

    if fuera:
        score = min(score, 20)
    if flags & FLAG_TITULADO:
        score = max(0, score - 8)
    # Un aviso con media docena de tecnologias ajenas no puede quedar en el podio
    if br_peso >= 16:
        score = min(score, 38)
    elif br_peso >= 10:
        score = min(score, 55)
    elif br_peso >= 6:
        score = min(score, 70)
    if flags & FLAG_CARRERA_OTRA and not (flags & FLAG_IND):
        score = min(score, 50)

    return {
        "score": score, "rol": rol_nombre, "nivel": nivel, "anios": anios,
        "skills": sk_idx, "brechas": br_idx, "flags": flags,
        # desglose que la UI muestra en "por que este puntaje"
        "desglose": [round(rol_pts), round(sk_pts), round(brecha_pen), round(carrera_pts),
                     round(nivel_pts), round(exp_pts), round(ubi_pts), idioma_pen],
    }


DESGLOSE_ETIQUETAS = ["Rol", "Skills que tenés", "Brecha técnica", "Carrera",
                      "Nivel del puesto", "Experiencia pedida", "Ubicación", "Inglés avanzado"]
# Techo de cada componente, para que la UI dibuje la barra contra su maximo real
DESGLOSE_MAX = [MAX_ROL, MAX_SKILLS, TOPE_BRECHA, MAX_CARRERA, MAX_NIVEL, MAX_EXP, MAX_UBI, 5]
