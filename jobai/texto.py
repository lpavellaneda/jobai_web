import re

_ACENTOS = str.maketrans("áàäâéèëêíìïîóòöôúùüûñç", "aaaaeeeeiiiioooouuuunc")
_ESPACIOS = re.compile(r"\s+")


def norm(s):
    if not s:
        return ""
    return _ESPACIOS.sub(" ", s.lower().translate(_ACENTOS)).strip()


_SUFIJOS = re.compile(
    r"\b(s\s?a\s?c|sac|s\s?a\s?a|saa|s\s?a|sa|s\s?r\s?l|srl|e\s?i\s?r\s?l|eirl|"
    r"ltda|inc|corp|peru|del peru|s de rl|company|cia|compania)\b"
)
_PREFIJOS = re.compile(r"\b(corporacion|inversiones|distribuidora|comercial|industrias|empresa)\b")
_NO_ALNUM = re.compile(r"[^a-z0-9]")


def clave_empresa(s):
    raw = norm(s)
    t = raw.replace(".", "").replace(",", "").replace("-", "")
    t = _SUFIJOS.sub(" ", t)
    t = _PREFIJOS.sub(" ", t)
    res = _NO_ALNUM.sub("", t)
    return res if res else _NO_ALNUM.sub("", raw)
