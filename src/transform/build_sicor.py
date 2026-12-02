"""Sicor: operações → município (via complemento) → agregado município × ano × recortes.

Passos:
1. Lê as operações de cada ano nas UFs da Amazônia Legal e descarta instrumento 99
   (termo de adesão ao Proagro, que não é crédito).
2. Lê o complemento só para as chaves REF_BACEN + NU_ORDEM selecionadas e pega
   CD_IBGE_MUNICIPIO.
3. Agrega valor (VL_PARC_CREDITO) e nº de contratos (REF_BACEN distintos) por
   município, ano, finalidade, atividade, porte, programa, CNPJ da IF, fonte e tipo de seguro.
4. Grava um relatório de cobertura: operações e valor sem município, por ano e UF.
"""
import csv
import gzip
import sys
from collections import defaultdict

from src.config import ANOS, INSTRUMENTOS_EXCLUIDOS, INTERIM, RAW, UFS_AML


def ler_lookup(path, chave="#CODIGO"):
    with open(path, encoding="latin1", newline="") as f:
        return {r[chave].strip('"'): r for r in csv.DictReader(f, delimiter=";")}


def main(anos=ANOS):
    emp = ler_lookup(RAW / "sicor_empreendimento.csv")
    ops = {}  # (ref, ordem) -> tupla de atributos
    for ano in anos:
        with gzip.open(RAW / f"sicor_operacao_{ano}.gz", "rt", encoding="latin1", newline="") as f:
            r = csv.reader(f, delimiter=";")
            h = {k: i for i, k in enumerate(next(r))}
            n_tot = n_sel = 0
            for row in r:
                n_tot += 1
                uf = row[h["CD_ESTADO"]]
                if uf not in UFS_AML or row[h["CD_INST_CREDITO"]] in INSTRUMENTOS_EXCLUIDOS:
                    continue
                ano_emissao = int(row[h["DT_EMISSAO"]][-4:])
                e = emp.get(row[h["CD_EMPREENDIMENTO"]], {})
                ops[(row[h["#REF_BACEN"]], row[h["NU_ORDEM"]])] = (
                    ano_emissao, uf,
                    e.get("FINALIDADE", "NAO_MAPEADO"), e.get("ATIVIDADE", "NAO_MAPEADO"),
                    row[h["CD_CATEG_EMITENTE"]], row[h["CD_PROGRAMA"]], row[h["CNPJ_IF"]],
                    row[h["CD_FONTE_RECURSO"]], row[h["CD_TIPO_SEGURO"]],
                    float(row[h["VL_PARC_CREDITO"]] or 0),
                )
                n_sel += 1
        print(f"sicor {ano}: {n_tot} operações, {n_sel} nas UFs da AML (sem instrumento 99)")

    mun = {}
    with gzip.open(RAW / "sicor_complemento.gz", "rt", encoding="latin1", newline="") as f:
        r = csv.reader(f, delimiter=";")
        h = {k: i for i, k in enumerate(next(r))}
        for row in r:
            k = (row[h["#REF_BACEN"]], row[h["NU_ORDEM"]])
            if k in ops:
                mun[k] = row[h["CD_IBGE_MUNICIPIO"]]

    agg_v = defaultdict(float)
    agg_c = defaultdict(set)
    cob = defaultdict(lambda: [0, 0, 0.0, 0.0])  # (ano, uf) -> ops, ops_sem_mun, valor, valor_sem_mun
    for k, (ano, uf, fin, ativ, porte, prog, cnpj, fonte, seguro, v) in ops.items():
        c = cob[(ano, uf)]
        c[0] += 1
        c[2] += v
        cod = mun.get(k)
        if not cod:
            c[1] += 1
            c[3] += v
            continue
        chave = (cod, ano, fin, ativ, porte, prog, cnpj, fonte, seguro)
        agg_v[chave] += v
        agg_c[chave].add(k[0])

    INTERIM.mkdir(parents=True, exist_ok=True)
    out = INTERIM / "sicor_municipio_ano_detalhe.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cod_ibge", "ano", "finalidade", "atividade", "cd_categ_emitente",
                    "cd_programa", "cnpj_if", "cd_fonte_recurso", "cd_tipo_seguro",
                    "valor_brl", "n_contratos"])
        for chave, v in sorted(agg_v.items()):
            w.writerow([*chave, round(v, 2), len(agg_c[chave])])

    with open(INTERIM / "sicor_cobertura_municipio.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ano", "uf", "operacoes", "operacoes_sem_municipio", "valor_brl", "valor_sem_municipio_brl"])
        for (ano, uf), c in sorted(cob.items()):
            w.writerow([ano, uf, c[0], c[1], round(c[2], 2), round(c[3], 2)])
    print(f"sicor: {len(ops)} operações, {len(ops) - len(mun)} sem município → {out}")


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or ANOS)
