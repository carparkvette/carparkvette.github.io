"""Modelljahr aus der 10. Stelle einer nordamerikanischen VIN (GM, Ford …).

Die Jahresbuchstaben wiederholen sich alle 30 Jahre ("V" = 1997 ODER 2027). Unterschieden wird
über die 7. Stelle: Ziffer = 1980–2009, Buchstabe = 2010–2039 (US-Norm 49 CFR 565).
"""
CODES = "ABCDEFGHJKLMNPRSTVWXY123456789"


def modelljahr(vin: str) -> int | None:
    vin = (vin or "").strip().upper()
    if len(vin) != 17 or vin[9] not in CODES:
        return None
    jahr = 1980 + CODES.index(vin[9])
    if vin[6].isalpha():
        jahr += 30
    return jahr
