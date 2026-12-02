"""Prodes municipal: formato largo (município × bioma) → longo (município × ano).

Cuidados documentados:
- Um município que cruza biomas aparece em várias linhas: somamos por CodIbge.
- O incremento do ano t do Prodes cobre agosto de t-1 a julho de t (não é ano civil).
"""
import csv
from collections import defaultdict

from src.config import INTERIM, RAW


def main():
    src = RAW / "prodes_municipal.csv"
    area = defaultdict(float)
    incr = defaultdict(float)  # (cod_ibge, ano) -> km²
    info = {}
    with open(src, encoding="utf-8", errors="replace", newline="") as f:
        rows = list(csv.DictReader(f))
    anos = sorted(int(c.replace("incremento", "")) for c in rows[0] if c.startswith("incremento"))
    for r in rows:
        cod = r["CodIbge"].strip()
        area[cod] += float(r["AreaKm2"] or 0)
        info.setdefault(cod, (r["Municipio"], r["Estado"]))
        for a in anos:
            incr[(cod, a)] += float(r[f"incremento{a}"] or 0)

    INTERIM.mkdir(parents=True, exist_ok=True)
    out = INTERIM / "prodes_municipio_ano.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cod_ibge", "municipio", "uf", "ano_prodes", "desmat_km2", "area_km2"])
        for cod in sorted(area):
            for a in anos:
                w.writerow([cod, *info[cod], a, round(incr[(cod, a)], 4), round(area[cod], 4)])
    print(f"prodes: {len(rows)} linhas município×bioma → {len(area)} municípios × {len(anos)} anos → {out}")


if __name__ == "__main__":
    main()
