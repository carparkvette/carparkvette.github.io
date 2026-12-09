"""Rechnet Preise in Euro um – mit den Tageskursen der Europäischen Zentralbank."""
import re

from .einstellungen import EURO_KURS

_kurse = None


def kurse() -> dict:
    """Holt die EZB-Kurse einmal pro Programmlauf. Bei Fehlern: Ersatzkurse."""
    global _kurse
    if _kurse is None:
        _kurse = dict(EURO_KURS)
        try:
            from .seiten.werkzeug import abrufen
            xml = abrufen("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml",
                          pause=0, versuche=1, zeitlimit=20)
            for code, kurs in re.findall(r"currency='([A-Z]{3})' rate='([\d.]+)'", xml):
                _kurse[code] = 1 / float(kurs)  # EZB: 1 EUR = kurs Fremdwährung
        except Exception:
            pass
    return _kurse


def in_euro(betrag, waehrung: str) -> float | None:
    if not betrag:
        return None
    faktor = kurse().get((waehrung or "EUR").upper())
    return round(betrag * faktor) if faktor else None
