# Exemplos do guia em R — mesma lógica do exemplos.py.
# Instalação testada no Fedora (binários, ~1 min):
#   sudo dnf install R-DBI R-dplyr
#   R: options(HTTPUserAgent = sprintf("R/%s R (%s)", getRversion(),
#        paste(getRversion(), R.version["platform"], R.version["arch"], R.version["os"])))
#      install.packages(c("duckdb", "dbplyr"), lib = "~/R/library",
#        repos = "https://packagemanager.posit.co/cran/__linux__/rhel9/latest")
#   (compilar o duckdb pelo CRAN também funciona, mas leva mais de 1 hora)
# Rodar: R_LIBS_USER=~/R/library Rscript exemplos.R 2023 1

.libPaths(c("~/R/library", .libPaths()))
suppressPackageStartupMessages({
  library(DBI)
  library(dplyr)
  library(dbplyr)  # window_order() e a tradução dplyr -> SQL
})

args   <- commandArgs(trailingOnly = TRUE)
ANO    <- if (length(args) >= 1) as.integer(args[1]) else 2023L
LIMIAR <- if (length(args) >= 2) as.numeric(args[2]) else 1
BQ     <- file.path(Sys.getenv("PS_IMPACTA_BRONZE", "/home/luar/Desktop/datalake/Coleta bronze/datalake/bronze"), "bigquery")

con <- dbConnect(duckdb::duckdb(shared_home = FALSE))
on.exit(dbDisconnect(con, shutdown = TRUE))

view <- function(nome, caminho)
  invisible(dbExecute(con, sprintf(
    "CREATE VIEW %s AS SELECT * FROM read_parquet('%s/%s', union_by_name=true)",
    nome, BQ, caminho)))
view("op",     "sicor/operacao/*.parquet")
view("comp",   "sicor/recurso_publico_complemento_operacao/*.parquet")
view("mun",    "ibge/municipio.parquet")
view("prodes", "prodes/municipio_bioma.parquet")

# 1. Chave composta — SQL direto
dbGetQuery(con, sprintf("
  SELECT count(*) linhas, count(DISTINCT id_referencia_bacen) refs,
         count(DISTINCT (id_referencia_bacen, numero_ordem)) ref_ordem
  FROM op WHERE ano_emissao = %d", ANO)) |> print()

# 2. Mesmo raciocínio com dplyr (dbplyr traduz para SQL e roda no DuckDB)
op   <- tbl(con, "op")   |> filter(ano_emissao == !!ANO)
comp <- tbl(con, "comp") |> filter(ano_emissao == !!ANO) |>
  distinct(id_referencia_bacen, numero_ordem, .keep_all = TRUE) |>
  select(id_referencia_bacen, numero_ordem, id_municipio)

credito <- op |>
  left_join(comp, by = c("id_referencia_bacen", "numero_ordem")) |>
  transmute(ano = ano_emissao, valor = valor_parcela_credito, id_municipio)

credito |>
  summarise(valor_bi = sum(valor, na.rm = TRUE) / 1e9,
            pct_mun  = 100 * sum(if_else(is.na(id_municipio), 0, valor), na.rm = TRUE) /
                       sum(valor, na.rm = TRUE)) |>
  collect() |> print()

# 3. Prodes acumulado -> incremento (soma biomas antes do lag)
desm <- tbl(con, "prodes") |>
  group_by(id_municipio, ano) |> summarise(acum = sum(desmatado), .groups = "drop") |>
  group_by(id_municipio) |> window_order(ano) |>
  mutate(incremento = acum - lag(acum)) |> ungroup()

# 4. Exposição janela 1 ano
al <- tbl(con, "mun") |> filter(amazonia_legal == 1) |> select(id_municipio)
credito |>
  inner_join(al, by = "id_municipio") |>
  mutate(ano_prodes = ano - 1L) |>
  left_join(desm, by = c("id_municipio", "ano_prodes" = "ano")) |>
  summarise(valor_al_bi = sum(valor, na.rm = TRUE) / 1e9,
            pct_exposto = 100 * sum(if_else(incremento >= !!LIMIAR, valor, 0), na.rm = TRUE) /
                          sum(if_else(is.na(incremento), 0, valor), na.rm = TRUE)) |>
  collect() |> print()
