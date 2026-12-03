# Exemplos em R (DuckDB via DBI) para o case Sicor x Prodes x IBGE.
# Instalação (uma vez):  install.packages(c("DBI", "duckdb"))
# Uso:  Rscript exemplos/r/consultas.R
# Defina PS_IMPACTA_BRONZE se a camada bronze não estiver em ../Coleta bronze/datalake/bronze
# (relativo à pasta pai do guia).
#
# STATUS: o código foi revisado, mas NÃO foi executado — o R do Fedora ainda não tem DBI/duckdb.
# A versão equivalente em Python (exemplos/python/consultas.py) foi executada e os resultados
# esperados estão em 03_cuidados.md; compare os seus números com eles.

library(DBI)

args_cmd <- commandArgs(trailingOnly = FALSE)
arq <- sub("^--file=", "", args_cmd[grep("^--file=", args_cmd)])
aqui <- if (length(arq)) dirname(normalizePath(arq)) else getwd()
guia <- normalizePath(file.path(aqui, "..", ".."))
bronze <- Sys.getenv("PS_IMPACTA_BRONZE",
                     file.path(dirname(guia), "Coleta bronze", "datalake", "bronze"))
bq <- file.path(bronze, "bigquery")
stopifnot(dir.exists(bq))

con <- dbConnect(duckdb::duckdb())          # em memória
on.exit(dbDisconnect(con, shutdown = TRUE))

q <- function(texto) dbGetQuery(con, gsub("\\{BQ\\}", bq, texto))
exec <- function(texto) invisible(dbExecute(con, gsub("\\{BQ\\}", bq, texto)))

# Views base: o DuckDB lê o Parquet direto do disco
exec("CREATE OR REPLACE VIEW operacao AS
      SELECT * FROM read_parquet('{BQ}/sicor/operacao/*.parquet', union_by_name = true)
      WHERE ano_emissao BETWEEN 2013 AND 2023")
exec("CREATE OR REPLACE VIEW complemento AS
      SELECT * FROM read_parquet('{BQ}/sicor/recurso_publico_complemento_operacao/*.parquet', union_by_name = true)")
exec("CREATE OR REPLACE VIEW ibge AS
      SELECT id_municipio, nome, sigla_uf, amazonia_legal FROM read_parquet('{BQ}/ibge/municipio.parquet')")
exec("CREATE OR REPLACE VIEW prodes AS SELECT * FROM read_parquet('{BQ}/prodes/municipio_bioma.parquet')")
exec("CREATE OR REPLACE VIEW credito AS
      SELECT o.ano_emissao AS ano, o.sigla_uf, o.valor_parcela_credito AS valor,
             c.id_municipio, i.amazonia_legal
      FROM operacao o
      LEFT JOIN complemento c USING (id_referencia_bacen, numero_ordem, ano_emissao)
      LEFT JOIN ibge i ON i.id_municipio = c.id_municipio
      WHERE try_cast(o.id_instrumento_credito AS INTEGER) IS DISTINCT FROM 99")

# --- 1. Volume por ano --------------------------------------------------------------
cat("\n== 1. Volume por ano\n")
print(q("SELECT ano_emissao AS ano, count(*) AS linhas,
                round(sum(valor_parcela_credito) / 1e9, 2) AS bi
         FROM operacao GROUP BY 1 ORDER BY 1"))

# --- 2. Unicidade da chave (cuidado com fan-out no JOIN) ----------------------------
cat("\n== 2. Chave única no complemento?\n")
print(q("SELECT count(*) AS linhas,
                count(DISTINCT (ano_emissao, id_referencia_bacen, numero_ordem)) AS chaves
         FROM complemento"))

# --- 3. Cobertura de município -------------------------------------------------------
cat("\n== 3. % do valor com município da Amazônia Legal\n")
cob <- q("SELECT ano, round(sum(valor) / 1e9, 2) AS total_bi,
                 round(100 * sum(valor) FILTER (WHERE amazonia_legal = 1) / sum(valor), 1) AS pct_localizado
          FROM credito GROUP BY 1 ORDER BY 1")
print(cob)

# --- 4. Exposição, janela de 1 ano, com limiar parametrizado ------------------------
limiar <- as.numeric(Sys.getenv("LIMIAR_KM2", "1"))
cat(sprintf("\n== 4. Exposição (>= %g km² no ano Prodes anterior)\n", limiar))
expo <- q(sprintf("
  WITH inc AS (
    SELECT ano, id_municipio, bioma,
           desmatado - lag(desmatado) OVER (PARTITION BY id_municipio, bioma ORDER BY ano) AS inc
    FROM prodes),
  mun AS (SELECT ano, id_municipio, sum(inc) AS inc FROM inc GROUP BY 1, 2)
  SELECT c.ano,
         round(100 * sum(c.valor) FILTER (WHERE m.inc >= %g) /
               sum(c.valor) FILTER (WHERE m.inc IS NOT NULL), 1) AS pct_exposto
  FROM credito c JOIN mun m ON m.id_municipio = c.id_municipio AND m.ano = c.ano - 1
  WHERE c.amazonia_legal = 1
  GROUP BY 1 ORDER BY 1", limiar))
print(expo)

# --- 5. Gráfico simples (R base) ------------------------------------------------------
png("exposicao_r.png", width = 800, height = 400)
plot(expo$ano, expo$pct_exposto, type = "b", ylim = c(0, 100), pch = 19,
     xlab = "Ano de emissão", ylab = "% do valor classificável",
     main = sprintf("Crédito em municípios com >= %g km² desmatados", limiar))
dev.off()
cat("\nGráfico salvo em exposicao_r.png\n")
