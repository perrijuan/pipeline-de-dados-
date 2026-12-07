"""Atualiza os dados do Dash (app/dados) a partir da ouro conferida (data/ouro).

Uso: python -m automacao.painel
Copia as tabelas que o painel lê sem mudança e monta mapa_municipio e concentracao
com o mesmo SQL da rota Databricks (databricks/ouro.sql). prodes_h3 e o GeoJSON são fixos.
"""
import os
import pathlib
import shutil

import duckdb
from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

os.chdir(pathlib.Path(__file__).resolve().parents[1])
OURO = pathlib.Path(os.getenv("PS_IMPACTA_OURO", "data/ouro"))
DESTINO = pathlib.Path(os.getenv("PS_OURO_DADOS", "app/dados"))
COPIAS = ["cobertura", "recortes", "sensibilidade", "comparacao_cpi", "definicao"]
CONCILIACAO = ["ano", "exposicao", "fonte", "uf_ano"]

SQL = """
CREATE TEMP MACRO pct(num, den) AS 100.0 * num / nullif(den, 0);
CREATE TEMP VIEW mapa_municipio AS
WITH contratos AS (
    SELECT id_municipio, ano, sum(contratos)::BIGINT AS contratos FROM '{o}/credito_mun_ano.parquet'
    WHERE total_finalidades GROUP BY GROUPING SETS ((id_municipio, ano), (id_municipio))
), valores AS (
    SELECT id_municipio, definicao, ano, sum(valor_nominal) AS valor_nominal,
           coalesce(sum(valor_nominal) FILTER (WHERE status = 'exposto'), 0) AS valor_exposto,
           coalesce(sum(valor_nominal) FILTER (WHERE status = 'nao_exposto'), 0) AS valor_nao_exposto,
           coalesce(sum(valor_nominal) FILTER (WHERE status = 'sem_dado'), 0) AS valor_sem_dado,
           coalesce(sum(valor_nominal) FILTER (WHERE status = 'fora_do_bioma'), 0) AS valor_fora_do_bioma
    FROM '{o}/exposicao.parquet' WHERE recente
    GROUP BY GROUPING SETS ((id_municipio, definicao, ano), (id_municipio, definicao))
), grade AS (
    SELECT m.*, a.ano, d.definicao
    FROM '{o}/dim_municipio.parquet' m CROSS JOIN '{o}/definicao.parquet' d
    CROSS JOIN (SELECT range::SMALLINT AS ano FROM range(2013, 2024) UNION ALL SELECT NULL) a
    WHERE d.recente
), base AS (
    SELECT g.id_municipio, g.nome_municipio, g.sigla_uf, g.ano, g.definicao,
           coalesce(c.contratos, 0) AS contratos,
           coalesce(v.valor_nominal, 0) AS valor_nominal,
           coalesce(v.valor_exposto, 0) AS valor_exposto,
           coalesce(v.valor_nao_exposto, 0) AS valor_nao_exposto,
           coalesce(v.valor_sem_dado, 0) AS valor_sem_dado,
           coalesce(v.valor_fora_do_bioma, 0) AS valor_fora_do_bioma
    FROM grade g
    LEFT JOIN contratos c ON c.id_municipio = g.id_municipio AND c.ano IS NOT DISTINCT FROM g.ano
    LEFT JOIN valores v ON v.id_municipio = g.id_municipio AND v.ano IS NOT DISTINCT FROM g.ano
        AND v.definicao = g.definicao
)
SELECT *,
       pct(valor_exposto, valor_nominal) AS exposto_pct,
       pct(valor_exposto + valor_nao_exposto, valor_nominal) AS cobertura_prodes_pct,
       CASE WHEN contratos = 0 THEN 'sem_credito'
            WHEN valor_nominal = 0 THEN 'sem_valor'
            WHEN valor_exposto = valor_nominal THEN 'exposto'
            WHEN valor_nao_exposto = valor_nominal THEN 'nao_exposto'
            WHEN valor_sem_dado = valor_nominal THEN 'sem_dado'
            WHEN valor_fora_do_bioma = valor_nominal THEN 'fora_do_bioma'
            ELSE 'misto' END AS status
FROM base;
CREATE TEMP VIEW concentracao AS
SELECT definicao, id_municipio, nome_municipio, sigla_uf, valor_exposto, posicao,
       municipios_com_valor_exposto, valor_exposto_acumulado,
       pct(valor_exposto_acumulado, valor_exposto_total) AS acumulado_pct
FROM (
  SELECT definicao, id_municipio, nome_municipio, sigla_uf, valor_exposto,
         row_number() OVER w AS posicao,
         count(*) OVER (PARTITION BY definicao) AS municipios_com_valor_exposto,
         sum(valor_exposto) OVER w AS valor_exposto_acumulado,
         sum(valor_exposto) OVER (PARTITION BY definicao) AS valor_exposto_total
  FROM mapa_municipio
  WHERE ano IS NULL AND valor_exposto > 0
  WINDOW w AS (PARTITION BY definicao ORDER BY valor_exposto DESC, id_municipio ROWS UNBOUNDED PRECEDING)
);
"""


def main():
    (DESTINO / "conciliacao").mkdir(parents=True, exist_ok=True)
    tarefas = [("copiar", t) for t in COPIAS] + [("csv", t) for t in CONCILIACAO] + [("montar", "mapa_municipio"), ("montar", "concentracao")]
    with duckdb.connect() as con:
        con.execute(SQL.replace("{o}", OURO.as_posix()))
        for tipo, nome in tqdm(tarefas, desc="Painel", unit="tabela"):
            if tipo == "copiar":
                shutil.copyfile(OURO / f"{nome}.parquet", DESTINO / f"{nome}.parquet")
            elif tipo == "csv":
                shutil.copyfile(OURO / "conciliacao" / f"{nome}.csv", DESTINO / "conciliacao" / f"{nome}.csv")
            else:
                con.table(nome).write_parquet(str(DESTINO / f"{nome}.parquet"), compression="zstd")
    tqdm.write(f"{len(tarefas)} tabelas atualizadas em {DESTINO}")


if __name__ == "__main__":
    main()
