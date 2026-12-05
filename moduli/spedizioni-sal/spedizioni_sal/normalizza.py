"""Normalizzazione dei campi che i fornitori scrivono in modi diversi."""
from __future__ import annotations

import re

_PIANI_SPECIALI = {
    "GF": "GF", "PT": "GF", "TERRA": "GF", "PIANOTERRA": "GF", "GROUNDFLOOR": "GF",
}


def piano(valore) -> str:
    """Riduce le diciture di piano a una sigla unica.

    "Piano 5°" -> "L5", "PIANO L5" -> "L5", "L5" -> "L5", "Piano B1" -> "B1",
    "PIANO GF" -> "GF", "-1" -> "B1". Restituisce "" se non riconosciuto.
    """
    if valore is None:
        return ""
    s = str(valore).upper().replace("°", "").replace("º", "").strip()
    s = re.sub(r"\bPIANO\b|\bFLOOR\b|\bLIVELLO\b|\bLEVEL\b", "", s).strip()
    if re.fullmatch(r"-\s*\d{1,2}", s):
        return f"B{s.replace('-', '').strip()}"
    compatto = re.sub(r"[\s_.-]", "", s)
    if compatto in _PIANI_SPECIALI:
        return _PIANI_SPECIALI[compatto]
    m = re.fullmatch(r"(L|B|S)?(-?\d{1,2})", compatto)
    if not m:
        return ""
    pref, num = m.group(1), int(m.group(2))
    if num < 0:
        return f"B{-num}"
    if pref in ("B", "S"):
        return f"B{num}"
    return f"L{num}"


def codice(valore) -> str:
    """"  fbl 120 " -> "FBL-120"; mantiene i suffissi (TM-100B, TMP-102S)."""
    if valore is None:
        return ""
    s = re.sub(r"\s+", " ", str(valore).strip().upper())
    # "FBL 120" / "FBL_120" -> "FBL-120"; "FB3 BAR" resta com'è
    s = re.sub(r"^([A-Z]+)\s*[-_ ]\s*(\d{2,3}[A-Z]?)\b", r"\1-\2", s)
    return s


def sezione(valore) -> str:
    """"Sez. A-A" -> "A-A"; "Sez. B-B / D-D" -> "B-B / D-D"."""
    if valore is None:
        return ""
    s = str(valore).strip()
    s = re.sub(r"^(SEZ(IONE)?\.?|SECTION)\s*", "", s, flags=re.I)
    return s.strip()


def zona(valore) -> str:
    """Estrae l'area dalla dicitura del fornitore: "Boiserie L5 - Area 2" -> "Area 2".

    Se non trova "Area N" restituisce il testo così com'è (ripulito).
    """
    if valore is None:
        return ""
    s = str(valore).strip()
    m = re.search(r"\b(AREA|ZONA|ZONE)\s*([\w.]+)", s, flags=re.I)
    if m:
        return f"Area {m.group(2)}"
    return s


def misura_mm(valore) -> tuple[float | None, str | None]:
    """Legge una dimensione in mm.

    Accetta numeri, "1397", "1.397,5", "220+30" (somma, con nota). "-" o vuoto -> None.
    Restituisce (valore, nota).
    """
    if valore is None:
        return None, None
    if isinstance(valore, (int, float)):
        return float(valore), None
    s = str(valore).strip()
    if s in ("", "-", "–", "n.d.", "nd"):
        return None, None
    if "+" in s:
        parti = [p for p in s.split("+") if p.strip()]
        try:
            tot = sum(_num(p) for p in parti)
        except ValueError:
            return None, f"dimensione non leggibile: {s}"
        return tot, f"dimensione composta {s} = {tot:g} mm"
    try:
        return _num(s), None
    except ValueError:
        return None, f"dimensione non leggibile: {s}"


def _num(s: str) -> float:
    s = s.strip().replace(" ", "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    return float(s)


def numero(valore, default: float = 0) -> float:
    if valore is None or valore == "":
        return default
    if isinstance(valore, (int, float)):
        return float(valore)
    try:
        return _num(str(valore))
    except ValueError:
        return default


def um(valore) -> str:
    s = str(valore or "").strip().lower().replace("mq", "m²").replace("m2", "m²")
    if s in ("m", "mt", "ml", "m.l."):
        return "ml"
    if s in ("n", "nr", "n.", "pz", "cad", "nr."):
        return "nr"
    return s
