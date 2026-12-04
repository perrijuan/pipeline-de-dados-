"""Prata: lê a bronze Delta, limpa, tipa e grava Parquet em data/prata/. Cada tabela tem um grão só.
Idempotente: sobrescreve cada tabela (nunca append). Código 1 se alguma checagem falhar.
Uso: python prata/prata.py   (PS_IMPACTA_DELTA = bronze, padrão data/bronze; PS_IMPACTA_PRATA = saída, padrão data/prata)"""
import os, sys, duckdb, polars as pl
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from check import checar, unico, um_valor_por_chave, juncao_sem_multiplicar, resultados

RAIZ = Path(__file__).resolve().parents[1]  # raiz do repositório
BRONZE = os.environ.get("PS_IMPACTA_DELTA", str(RAIZ / "data/bronze"))
ler = lambda t: f"delta_scan('{BRONZE}/{t}')"
txt = lambda c: f"nullif(trim({c}), '')"  # vazio ou só espaço vira NULL
PERIODO = "ano_emissao BETWEEN 2013 AND 2023 AND try_cast(id_instrumento_credito AS INT) IS DISTINCT FROM 99"  # 99 = Proagro, não é crédito

TABELAS = {  # nome: (SQL, chave, colunas que não podem ser nulas)
"municipio": (f"SELECT id_municipio, trim(nome) nome, sigla_uf FROM {ler('ibge_municipio')} WHERE amazonia_legal = 1",
    ["id_municipio"], ["id_municipio", "nome", "sigla_uf"]),
# Prodes: município × bioma × ano, acumulado -> soma os biomas (município × ano) e o incremento sai do LAG
"desmatamento": (f"""WITH m AS (SELECT id_municipio, ano, sum(desmatado) acumulado_km2 FROM {ler('prodes_municipio_bioma')} GROUP BY 1, 2)
    SELECT *, acumulado_km2 - lag(acumulado_km2) OVER (PARTITION BY id_municipio ORDER BY ano) incremento_km2 FROM m""",
    ["id_municipio", "ano"], ["id_municipio", "ano", "acumulado_km2"]),
# Sicor: 1 linha por parcela; o complemento (município) é reduzido à mesma chave antes da junção
"credito": (f"""WITH c AS (SELECT id_referencia_bacen, numero_ordem, ano_emissao, min(id_municipio) id_municipio
        FROM {ler('sicor_complemento')} GROUP BY 1, 2, 3)
    SELECT o.id_referencia_bacen, o.numero_ordem, o.ano_emissao ano, o.mes_emissao mes, o.sigla_uf, c.id_municipio,
           {txt('o.id_empreendimento')} id_empreendimento, {txt('o.id_categoria_emitente')} id_categoria_emitente,
           {txt('o.cnpj_basico_instituicao_financeira')} cnpj_instituicao, o.valor_parcela_credito::DECIMAL(18, 2) valor
    FROM (SELECT * FROM {ler('sicor_operacao')} WHERE {PERIODO}) o LEFT JOIN c USING (id_referencia_bacen, numero_ordem, ano_emissao)""",
    ["id_referencia_bacen", "numero_ordem", "ano"], ["id_referencia_bacen", "numero_ordem", "ano", "sigla_uf", "valor"]),
}

def rodar(saida=None):
    saida = Path(saida or os.environ.get("PS_IMPACTA_PRATA", RAIZ / "data/prata")); saida.mkdir(parents=True, exist_ok=True)
    con, resultados[:] = duckdb.connect(), []
    for nome, (sql, chave, obrigatorias) in TABELAS.items():
        arq = f"{saida}/{nome}.parquet"
        con.execute(f"COPY ({sql}\nORDER BY ALL) TO '{arq}' (FORMAT parquet)")
        unico(con, arq, chave)
        for col in obrigatorias:
            checar(con, arq, f"{col} não nulo", f"{col} IS NOT NULL")
    checar(con, f"{saida}/credito.parquet", "valor >= 0", "valor >= 0")
    # grão: a junção não pode multiplicar linhas
    um_valor_por_chave(con, "complemento", ler("sicor_complemento"), ["id_referencia_bacen", "numero_ordem", "ano_emissao"], "id_municipio")
    juncao_sem_multiplicar(con, f"{saida}/credito.parquet", ler("sicor_operacao"), PERIODO)
    juncao_sem_multiplicar(con, f"{saida}/desmatamento.parquet", f"(SELECT DISTINCT id_municipio, ano FROM {ler('prodes_municipio_bioma')})")
    nulos = {n: pl.read_parquet(saida / f"{n}.parquet").null_count() for n in TABELAS}  # nulos que ficaram (permitidos)
    for n, t in nulos.items():
        print(n, {c: v for c, v in t.row(0, named=True).items() if v})
    return saida, nulos

if __name__ == "__main__":
    rodar()
    sys.exit(any(falhas for *_, falhas in resultados))
