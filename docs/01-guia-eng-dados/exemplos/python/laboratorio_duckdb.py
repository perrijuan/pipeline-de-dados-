"""Parte VI do guia: laboratório DuckDB (o que vinha das pastas 02, 03 e 04 de notebooks).
Rode: PS_IMPACTA_BRONZE=... python laboratorio_duckdb.py   (sem a variável usa o caminho do Fedora)"""
import os, time
import duckdb

BRONZE = os.environ.get("PS_IMPACTA_BRONZE", "/home/luar/Desktop/datalake/Coleta bronze/datalake/bronze")
BQ, SICOR, PRODES_TXT = f"{BRONZE}/bigquery", f"{BRONZE}/original/sicor", f"{BRONZE}/original/prodes/prodes_municipal.txt"
con = duckdb.connect(config={"threads": 4, "memory_limit": "2GB"})

def csv_sicor(arq):
    # tabelas de apoio do BCB: ';', latin-1, cabeçalho começando com '#'
    return (f"read_csv('{SICOR}/{arq}', delim=';', encoding='latin-1', header=true, "
            "all_varchar=true, quote='\"', escape='\"', strict_mode=false)")

def mostra(titulo, sql):
    t = time.time(); df = con.sql(sql).df()
    print(f"\n== {titulo} ({time.time()-t:.2f} s)"); print(df.to_string(index=False, max_rows=15))
    return df

# VI.1 primeiros passos
mostra("DESCRIBE (primeiras colunas)", f"SELECT column_name, column_type FROM (DESCRIBE SELECT * FROM read_parquet('{BQ}/sicor/operacao/2023.parquet')) LIMIT 6")
mostra("todos os anos de uma vez (glob)", f"""SELECT ano_emissao ano, count(*) linhas, round(sum(valor_parcela_credito)/1e9,2) valor_bi
FROM read_parquet('{BQ}/sicor/operacao/*.parquet', union_by_name=true) GROUP BY ALL ORDER BY ano""")
mostra("CSV latin-1 do BCB", f"SELECT \"#CODIGO\" codigo, DESCRICAO FROM {csv_sicor('CategoriaEmitente.csv')} LIMIT 5")

# base comum (exclui o Termo de Adesão ao Proagro, instrumento 99)
con.sql(f"""
CREATE VIEW finalidade AS SELECT "#CODIGO" id_empreendimento, FINALIDADE finalidade FROM {csv_sicor('Empreendimento.csv')};
CREATE VIEW porte AS SELECT "#CODIGO" id_categoria_emitente, DESCRICAO porte FROM {csv_sicor('CategoriaEmitente.csv')};
CREATE VIEW instituicao AS SELECT "#CNPJ_IF" cnpj_basico, any_value(SEGMENTO_IF) segmento FROM {csv_sicor('SICOR_LISTA_IFS.csv')} GROUP BY 1;
CREATE TABLE credito AS
WITH c AS (SELECT id_referencia_bacen, numero_ordem, any_value(id_municipio) id_municipio
           FROM read_parquet('{BQ}/sicor/recurso_publico_complemento_operacao/*.parquet', union_by_name=true) GROUP BY ALL)
SELECT o.ano_emissao ano, o.valor_parcela_credito valor, o.id_empreendimento, o.id_categoria_emitente,
       o.cnpj_basico_instituicao_financeira cnpj_basico, c.id_municipio, m.nome, m.sigla_uf, m.amazonia_legal
FROM read_parquet('{BQ}/sicor/operacao/*.parquet', union_by_name=true) o
LEFT JOIN c USING (id_referencia_bacen, numero_ordem)
LEFT JOIN read_parquet('{BQ}/ibge/municipio.parquet') m ON m.id_municipio = c.id_municipio
WHERE try_cast(o.id_instrumento_credito AS INTEGER) IS DISTINCT FROM 99;
CREATE TABLE desm AS
WITH m AS (SELECT id_municipio, ano, sum(desmatado) acum FROM read_parquet('{BQ}/prodes/municipio_bioma.parquet') GROUP BY ALL)
SELECT *, acum - lag(acum) OVER (PARTITION BY id_municipio ORDER BY ano) incremento FROM m;
CREATE TABLE base AS
SELECT c.*, d.incremento >= 1 exposto FROM credito c
LEFT JOIN desm d ON d.id_municipio = c.id_municipio AND d.ano = c.ano - 1
WHERE c.amazonia_legal = 1 AND d.incremento IS NOT NULL;
""")
mostra("instrumento 99 (Termo de Adesão Proagro) excluído: linhas e valor", f"""SELECT count(*) linhas, sum(valor_parcela_credito) valor
FROM read_parquet('{BQ}/sicor/operacao/*.parquet', union_by_name=true) WHERE try_cast(id_instrumento_credito AS INTEGER) = 99""")

# VI.2 recortes 2023
for nome, dim, chave, col in [("finalidade", "finalidade", "id_empreendimento", "finalidade"),
                              ("porte", "porte", "id_categoria_emitente", "porte"),
                              ("segmento da instituição", "instituicao", "cnpj_basico", "segmento")]:
    mostra(f"exposição 2023 por {nome} (limiar 1 km², janela 1 ano)", f"""
SELECT coalesce(x.{col}, 'sem classificação') {col.split('.')[-1]}, round(sum(b.valor)/1e9,2) valor_bi,
       round(100*sum(b.valor) FILTER (WHERE exposto)/sum(b.valor),1) pct_exposto
FROM base b LEFT JOIN {dim} x USING ({chave}) WHERE b.ano = 2023 GROUP BY ALL ORDER BY valor_bi DESC""")

# VI.3 concentração do valor exposto
mostra("10 municípios com mais crédito exposto em 2023", """
SELECT nome, sigla_uf, round(sum(valor)/1e9,2) exposto_bi,
       round(100*sum(valor)/sum(sum(valor)) OVER (),1) pct_do_exposto
FROM base WHERE ano = 2023 AND exposto GROUP BY ALL ORDER BY exposto_bi DESC LIMIT 10""")

# VI.4 UNPIVOT do TXT original do INPE (colunas incrementoAAAA -> linhas)
mostra("UNPIVOT do Prodes original (colunas incrementoAAAA viram linhas): Porto Velho", f"""
WITH longo AS (
  SELECT CodIbge id_municipio, right(coluna,4)::INT ano, try_cast(area AS DOUBLE) km2
  FROM read_csv('{PRODES_TXT}', header=true, delim=',', all_varchar=true)
  UNPIVOT (area FOR coluna IN (COLUMNS('^incremento[0-9]{{4}}$'))))
SELECT ano, km2 FROM longo WHERE id_municipio = '1100205' AND ano BETWEEN 2018 AND 2023 ORDER BY ano""")

# VI.5 auditoria: arquivo original do BCB x Base dos Dados (2023, 9 UFs)
mostra("auditoria 2023: BCB original x Base dos Dados por UF", f"""
WITH bcb AS (SELECT CD_ESTADO uf, count(*) linhas, sum(CAST(VL_PARC_CREDITO AS DECIMAL(20,2))) valor
             FROM read_csv('{SICOR}/operacao_2023.gz', delim=';', header=true, all_varchar=true, nullstr='')
             WHERE CD_INST_CREDITO IS DISTINCT FROM '99' GROUP BY 1),
bd AS (SELECT sigla_uf uf, count(*) linhas, sum(CAST(valor_parcela_credito AS DECIMAL(20,2))) valor
       FROM read_parquet('{BQ}/sicor/operacao/2023.parquet') WHERE id_instrumento_credito IS DISTINCT FROM '99' GROUP BY 1)
SELECT uf, bcb.linhas linhas_bcb, bd.linhas linhas_bd, round(100*(bd.valor-bcb.valor)/bcb.valor,3) dif_pct
FROM bcb JOIN bd USING (uf) ORDER BY abs(dif_pct) DESC""")
