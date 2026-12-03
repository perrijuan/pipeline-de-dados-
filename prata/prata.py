"""Camada prata: lê a bronze (Parquet da Base dos Dados), limpa, tipa e grava Parquet em data/prata/.
Idempotente: cada tabela é sobrescrita (nunca append), então rodar de novo dá o mesmo resultado.
Uso: python prata/prata.py   (PS_IMPACTA_BRONZE aponta para .../bronze; PS_IMPACTA_PRATA para a saída)"""
import os, sys, duckdb, polars as pl
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from check import checar, unico, um_valor_por_chave, juncao_sem_multiplicar, resultados

BQ = os.environ.get("PS_IMPACTA_BRONZE", "/home/luar/Desktop/datalake/Coleta bronze/datalake/bronze") + "/bigquery"
ler = lambda p: f"read_parquet('{BQ}/{p}', union_by_name=true)"
txt = lambda c: f"nullif(trim({c}), '')"  # vazio ou só espaço vira NULL

TABELAS = {  # nome: (SQL, chave, colunas que não podem ser nulas)
"municipio": (f"""SELECT id_municipio, trim(nome) nome, sigla_uf FROM {ler('ibge/municipio.parquet')}
    WHERE amazonia_legal = 1""", ["id_municipio"], ["id_municipio", "nome", "sigla_uf"]),
"desmatamento": (f"""WITH m AS (SELECT id_municipio, ano, sum(desmatado) acumulado_km2
    FROM {ler('prodes/municipio_bioma.parquet')} GROUP BY 1, 2)   -- soma os biomas antes do LAG
    SELECT *, acumulado_km2 - lag(acumulado_km2) OVER (PARTITION BY id_municipio ORDER BY ano) incremento_km2 FROM m""",
    ["id_municipio", "ano"], ["id_municipio", "ano", "acumulado_km2"]),
"credito": (f"""WITH c AS (SELECT id_referencia_bacen, numero_ordem, ano_emissao, min(id_municipio) id_municipio
    FROM {ler('sicor/recurso_publico_complemento_operacao/*.parquet')} GROUP BY 1, 2, 3)
    SELECT o.id_referencia_bacen, o.numero_ordem, o.ano_emissao ano, o.mes_emissao mes, o.sigla_uf, c.id_municipio,
           {txt('o.id_empreendimento')} id_empreendimento, {txt('o.id_categoria_emitente')} id_categoria_emitente,
           {txt('o.cnpj_basico_instituicao_financeira')} cnpj_instituicao, o.valor_parcela_credito::DECIMAL(18, 2) valor
    FROM {ler('sicor/operacao/*.parquet')} o LEFT JOIN c USING (id_referencia_bacen, numero_ordem, ano_emissao)
    WHERE o.ano_emissao BETWEEN 2013 AND 2023                        -- período do case
      AND try_cast(o.id_instrumento_credito AS INT) IS DISTINCT FROM 99  -- 99 = Termo de Adesão ao Proagro, não é crédito""",
    ["id_referencia_bacen", "numero_ordem", "ano"], ["id_referencia_bacen", "numero_ordem", "ano", "sigla_uf", "valor"]),
}

def rodar(saida=None):
    saida = Path(saida or os.environ.get("PS_IMPACTA_PRATA", "data/prata")); saida.mkdir(parents=True, exist_ok=True)
    con, resultados[:] = duckdb.connect(), []
    for nome, (sql, chave, obrigatorias) in TABELAS.items():
        arq = f"{saida}/{nome}.parquet"
        con.execute(f"COPY ({sql}\nORDER BY ALL) TO '{arq}' (FORMAT parquet)")  # sobrescreve: idempotente
        unico(con, arq, chave)
        for col in obrigatorias:
            checar(con, arq, f"{col} não nulo", f"{col} IS NOT NULL")
    checar(con, f"{saida}/credito.parquet", "valor >= 0", "valor >= 0")
    # grão: cada tabela tem um grão só; o que vem de grão diferente é reduzido antes (checagens no check.py)
    um_valor_por_chave(con, "complemento (bronze)", ler("sicor/recurso_publico_complemento_operacao/*.parquet"),
                       ["id_referencia_bacen", "numero_ordem", "ano_emissao"], "id_municipio")
    juncao_sem_multiplicar(con, f"{saida}/credito.parquet", ler("sicor/operacao/*.parquet"),
                           "ano_emissao BETWEEN 2013 AND 2023 AND try_cast(id_instrumento_credito AS INT) IS DISTINCT FROM 99")
    juncao_sem_multiplicar(con, f"{saida}/desmatamento.parquet",  # município × bioma × ano → município × ano
                           f"(SELECT DISTINCT id_municipio, ano FROM {ler('prodes/municipio_bioma.parquet')})")
    nulos = {n: pl.read_parquet(saida / f"{n}.parquet").null_count() for n in TABELAS}  # perfil de nulos permitidos
    for n, t in nulos.items():
        print(n, {c: v for c, v in t.row(0, named=True).items() if v})
    return saida, nulos

if __name__ == "__main__":
    rodar()
    sys.exit(any(falhas for *_, falhas in resultados))  # código 1 se alguma checagem falhar
