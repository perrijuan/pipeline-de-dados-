# Etapa por etapa

Este guia explica cada etapa do pipeline, da coleta até o painel. Para cada etapa ele diz o que
entra, o que sai, por que ela existe, o que a faz parar e o comando que roda só aquela etapa.
O [README](README.md) traz a visão geral e a [modelagem](modelagem/README.md) mostra as tabelas.

```mermaid
flowchart LR
  E1[1 Inserção] --> E2[2 MDCR] --> E3[3 Oficial] --> E4{4 Validar} --> E5[5 Bronze]
  E5 --> E6[6 Prata] --> E7[7 Ouro] --> E8[8 Conciliar] --> E9[9 Marts] --> E10{10 Conferir}
  E10 --> E11[11 Painel] --> E12[12 Power BI]
  E11 --> E13[13 Publicação]
```

Um comando roda tudo em ordem e para no primeiro erro: `make rodada` (sem Google Cloud: `make rodada OFICIAL=1`).
Cada etapa também roda sozinha, sempre da raiz do repositório. As camadas já gravadas continuam
valendo, então depois de corrigir um erro basta rodar de novo a partir da etapa que falhou.

| # | Etapa | Lê | Grava | Para se… | Comando |
|---|---|---|---|---|---|
| 1 | Inserção | BigQuery ou sites oficiais | `data/insercao/` | download falhar nas duas fontes | `make insercao` |
| 2 | MDCR | API Olinda do BCB | `data/insercao/original/mdcr/` | a API falhar depois das tentativas | `make mdcr` |
| 3 | Oficial | `original/` | `oficial/` | arquivo do site com formato inesperado | `make oficial` |
| 4 | Validar | `data/insercao/` | nada | faltar arquivo ou ano | `make validar-insercao` |
| 5 | Bronze | `data/insercao/` | `data/bronze/` (Delta) | leitura de arquivo falhar | `make bronze` |
| 6 | Prata | `data/bronze/` | `data/prata/` + quarentena | chave duplicar ou contrato quebrar | `make prata` |
| 7 | Ouro | `data/prata/` | `data/ouro/` (Parquet + Iceberg) | uma das seis checagens falhar | `make ouro` |
| 8 | Conciliar | prata `mdcr` + ouro | `data/ouro/conciliacao/` | arquivo de entrada faltar | `make conciliar` |
| 9 | Marts | `data/ouro/` | `marts.duckdb` + `marts/*.parquet` | view com erro | `make marts` |
| 10 | Conferir | prata + `ouro.sql` | nada | uma das seis checagens falhar | `make conferir-ouro` |
| 11 | Painel | `data/ouro/` | `app/dados/` | contrato de dados quebrar | dentro da rodada |
| 12 | Power BI | `data/ouro/` + `app/dados/` | `powerbi/dados/` | faltar geopandas (pula com aviso) | dentro da rodada |
| 13 | Publicação | `app/dados/` | branch `data-view` e Plotly Cloud | contrato de dados quebrar | `make rodada PUBLICAR=1` |

---

## 1. Inserção (`insercao/insercao.py`)

**O que faz.** Baixa os dados brutos do jeito que chegam, sem mexer em nada. São
as 9 UFs com território na Amazônia Legal (AC, AM, AP, MA, MT, PA, RO, RR, TO) e os anos de 2013 a 2023.

| Item | Fonte principal (GCP, Base dos Dados) | Reserva (site oficial) |
|---|---|---|
| Sicor operação, 1 arquivo por ano | `br_bcb_sicor.operacao` | BCB, `SICOR_OPERACAO_BASICA_ESTADO_<ano>.gz` |
| Sicor complemento (município) | `br_bcb_sicor.recurso_publico_complemento_operacao` | BCB, `SICOR_COMPLEMENTO_OPERACAO_BASICA.gz` |
| Prodes por município e bioma, 2009–2023 | `br_inpe_prodes.municipio_bioma` | INPE, tabela municipal |
| IBGE municípios | `br_bd_diretorios_brasil.municipio` | API do IBGE + lista oficial da Amazônia Legal 2024 |
| Tabelas de códigos do BCB (empreendimento, porte, IF, fonte, programa) | — | BCB, CSV |

- **Por que duas fontes:** o BigQuery é mais rápido e já vem padronizado. O site oficial garante que o projeto roda sem conta no Google Cloud.
- **Não baixa de novo** o que já existe na pasta. Assim, uma rodada interrompida continua de onde parou.
- **Saída:** `data/insercao/bigquery/` (GCP) e `data/insercao/original/` (sites). A pasta muda com `PS_IMPACTA_INSERCAO`.

## 2. MDCR (`insercao/baixar_mdcr.py`)

**O que faz.** Baixa a Matriz de Dados do Crédito Rural (MDCR), que é o total oficial do BCB, por UF e ano.

- **Por que:** é a régua externa. A ouro é comparada com ela na etapa 8 para mostrar quanto do crédito o estudo alcança.
- **Como:** uma consulta por UF e ano na API Olinda. Se o ano vier pesado demais, pede mês a mês e tenta de novo até 5 vezes. Se a página voltar cheia, falha, porque o dado veio cortado.
- **Saída:** `data/insercao/original/mdcr/<UF>_<ano>.json`.

## 3. Oficial (`insercao/oficial.py`)

**O que faz.** Converte os arquivos dos sites oficiais para o mesmo formato dos Parquet do GCP.
Assim a bronze, a prata e a ouro rodam iguais, com ou sem Google Cloud.

- Só converte o que falta em `bigquery/`. Com o GCP completo, não faz nada.
- **Sicor operação:** filtra as 9 UFs, renomeia colunas e converte datas e números.
- **Complemento:** filtra os municípios das 9 UFs. O arquivo do BCB não tem ano, então o ano vem da operação.
- **Prodes:** o acumulado de cada ano é o desmatamento até 2000 mais os incrementos até aquele ano.
- **Diferenças conhecidas** em relação ao GCP:
  - `id_municipio_bcb` fica vazio;
  - vegetação natural do Prodes fica vazia, porque o arquivo do INPE só traz o último ano.

  Nenhuma dessas colunas entra nas contas.
- **Testado sem GCP:** o universo ficou em R$ 192,76 bi, contra R$ 192,60 bi pelo GCP (+0,08%). A exposição pela regra A deu 92,18% nas duas rotas.

## 4. Validar inserção (`automacao/validar_insercao.py`)

**O que faz.** Confere se todos os arquivos que a bronze precisa estão na pasta, para cada fonte e cada ano.

- **Por que:** um lote incompleto geraria uma base com anos faltando sem dar erro. Aqui ele é recusado antes.
- Aceita o Sicor, o Prodes e o IBGE vindos de `bigquery/` ou de `oficial/`. As tabelas de códigos do BCB só vêm de `original/`.
- `make bronze` roda esta etapa antes, automaticamente.

## 5. Bronze (`etl/bronze/bronze.py`)

**O que faz.** Copia a inserção para tabelas **Delta Lake**, sem limpar nada. Todas as colunas ficam como texto, do jeito que vieram.

| Tabela bronze | Origem | Partição |
|---|---|---|
| `sicor_operacao` (2.514.059 linhas) | Parquet | `ano_emissao` |
| `sicor_complemento` (2.052.277) | Parquet | `ano_emissao` |
| `prodes_municipio_bioma` (14.115) | Parquet | — |
| `ibge_municipio` (809) | Parquet | — |
| `bcb_empreendimento`, `bcb_categoria_emitente`, `bcb_instituicao`, `bcb_fonte_recurso`, `bcb_programa` | CSV do BCB (latin-1, `;`) | — |
| `bcb_mdcr` (487.951) | JSON da API | — |

- **Por que Delta:** cada carga grava tudo ou nada (ACID), então uma queda no meio não deixa tabela pela metade. Cada carga vira uma versão, e dá para ler qualquer versão antiga (time travel).
- **Não cria versão** quando os arquivos de origem não mudaram. A impressão do lote (nome, tamanho e data) fica no commit da versão.
- **Por que particionar por ano:** é onde está o volume (2,5 milhões de parcelas) e a coleta é por ano.
- Cada linha guarda `_arquivo`, o arquivo de onde veio.
- **Saída:** `data/bronze/<tabela>/`, cerca de 99 MB.

## 6. Prata (`etl/prata/prata.py`)

**O que faz.** Transforma a bronze em tabelas tipadas, com nomes padronizados e **uma linha por chave**.
Não agrega e não aplica nenhuma regra do case: isso fica na ouro.

- **Limpeza:** tira espaços, transforma vazio em nulo e completa códigos com zeros à esquerda (IBGE com 7 dígitos, CNPJ básico com 8). Datas impossíveis, como `0001-12-29`, viram nulo.
- **Junção do Sicor:** cada operação é ligada ao complemento para ganhar o município. Cada parcela recebe uma `situacao_municipio`:

  | Situação | Parcelas |
  |---|---:|
  | `amazonia_legal` | 1.878.718 |
  | `fora_amazonia_legal` | 173.559 |
  | `sem_complemento` (sem município) | 461.782 |

- **Marcações para a ouro:**
  - `eh_termo_adesao_proagro` marca as linhas que não são crédito;
  - `ano_prodes_emissao` é o ciclo Prodes da data de emissão, que vai de agosto a julho.
- **Nada some:** a linha que não passa vai para `data/prata/_quarentena/<tabela>.parquet`, com o motivo.
- **Checagens** (`etl/prata/check.py`), cada uma impressa como PASS ou FAIL:
  - chave única;
  - política de nulos por coluna;
  - tipos;
  - um valor por chave;
  - reconciliação de totais com a bronze.

  **Chave duplicada para a carga.**
- **Linhagem:** cada linha leva `_arquivo` e `_lote`, então qualquer número volta até a carga de onde veio.
- **Saída:** 10 tabelas em `data/prata/`, cerca de 39 MB. O contrato das tabelas está em [`modelagem/fisico.sql`](modelagem/fisico.sql).

## 7. Ouro (`etl/ouro/ouro.py` + `ouro.sql`)

**O que faz.** Aplica as regras do case e monta a base analítica.

1. **Universo:** crédito das 9 UFs entre 2013 e 2023, sem o termo de adesão ao Proagro, com município na Amazônia Legal (`credito_universo`).
2. **Correção pela inflação:** cada parcela vira R$ de julho de 2024 pelo IPCA (BCB SGS 433), pelo mês de emissão.
3. **Ciclo de referência:** a emissão é comparada com o último ciclo Prodes já encerrado antes dela (`ano_prodes_ref`).
4. **Desmatamento por município e ano** (`desmatamento_mun_ano`):
   - incremento do ano;
   - soma dos últimos 3 anos;
   - incremento só no bioma Amazônia;
   - acumulado desde 2010.

   Um ano sem dado fica **nulo**, não zero.
5. **Base município-ano** (`credito_mun_ano`): 773 municípios × 11 anos, com uma linha de total e uma por finalidade. Um município sem crédito no ano aparece com valor 0.
6. **Célula analítica** (`credito_ref`): município × ano × ciclo × finalidade × porte × tipo de instituição.
7. **Exposição** (`exposicao`): cada célula é classificada pelas 5 definições.

   | Definição | Regra (exposto se ≥ 1) | Papel |
   |---|---|---|
   | **A-área** | km² desmatados no ciclo anterior por 1.000 km² de área do município | principal |
   | A | km² desmatados no ciclo anterior | comparação |
   | B | km² somados nos 3 ciclos anteriores | comparação |
   | A-Amz | km² no bioma Amazônia, no ciclo anterior | comparação |
   | CPI-municipal | acumulado desde 2010 | só para comparar com a CPI |

   O status de cada célula é `exposto`, `nao_exposto`, `sem_dado` (sem Prodes) ou `fora_do_bioma`. Sem dado não é o mesmo que desmatamento zero.
8. **Tabelas para o painel:** `cobertura` (quanto do crédito das 9 UFs entra no universo), `recortes` (por finalidade, porte e instituição), `sensibilidade` (outros limiares) e `comparacao_cpi`.

**As seis checagens** (`etl/ouro/checagens.sql`). Cada linha que a consulta devolve é uma falha, e a ouro não é publicada:

| # | Confere |
|---|---|
| 1 | O total da base município-ano, e a soma das finalidades, batem com a prata, em valor e em parcelas |
| 2 | Os quatro status recompõem o universo inteiro em cada definição |
| 3 | Não há chave duplicada na base município-ano nem na exposição |
| 4 | Todo município do universo existe na dimensão de municípios |
| 5 | O ciclo Prodes de cada parcela é coerente com a data de emissão |
| 6 | A sensibilidade no limiar oficial dá o mesmo valor exposto que os indicadores |

- **Publicação em Iceberg:** só depois das seis checagens. Cada snapshot guarda o commit do código e a data, e uma tabela que não mudou não ganha snapshot novo.
- **Saída:** `data/ouro/*.parquet` e `.csv`, mais `data/ouro/iceberg/`, cerca de 15 MB.

## 8. Conciliar com a MDCR (`etl/ouro/conciliar.py`)

**O que faz.** Compara a ouro com o total oficial do BCB, por UF, ano e fonte de recurso.

- **Por que:** o Sicor público não traz todo o crédito. A conciliação mostra quanto falta e se a exposição muda com a base oficial.
- **Resultado:**
  - o universo cobre 43,8% do crédito das 9 UFs (62,1% em 2013, 31,1% em 2023);
  - a exposição pela regra principal é de 76,19% na ouro e de 73,80% na MDCR.
- **Saída:** `data/ouro/conciliacao/*.csv`.

## 9. Marts (`etl/ouro/marts.py` + `marts.sql`)

**O que faz.** Cria views em esquema estrela, prontas para consulta por SQL, e grava cada uma em Parquet.

| Schema | Views |
|---|---|
| `dim` | `municipio`, `ano`, `definicao`, `categoria`, `universo` |
| `exposicao` | `fato_municipio_ano`, `recortes`, `sensibilidade` |
| `cobertura` | `uf_ano`, `municipio_ano`, `fonte`, `qualidade_ano` |
| `referencia` | `serie_anual`, `comparacao_cpi`, `fronteira`, `concentracao` |

- **Por que:** o painel, o Power BI e quem consulta por SQL leem a mesma coisa, sem refazer junções.
- **Saída:** `data/ouro/marts.duckdb` (recriado a cada rodada) e `data/ouro/marts/<schema>/<view>.parquet`.

## 10. Conferir a ouro (`etl/ouro/conferir.py`)

**O que faz.** Roda de novo, do zero, o `ouro.sql` e as seis checagens a partir da prata, e só imprime as falhas.

- **Por que:** é a prova independente de que a ouro gravada é reproduzível. O painel só é montado se esta etapa passar.

## 11. Painel (`automacao/painel.py`)

**O que faz.** Lê da ouro as tabelas que o Dash usa e grava a **estrela do painel** (`automacao/estrela.py`):
4 dimensões (`dim_municipio`, `dim_ano`, `dim_definicao`, `dim_categoria`) e 5 fatos (`fato_municipio_ano`,
`fato_recortes`, `fato_cobertura`, `fato_sensibilidade`, `fato_comparacao_cpi`). A rota Databricks usa o mesmo
script. A malha H3 do Prodes e o GeoJSON dos municípios são fixos, fora da estrela.

- **Contrato de dados** (`automacao/validar_painel.py`): falha se faltar um arquivo ou coluna, se houver chave duplicada, fato sem par na dimensão, percentual fora de 0 a 100, soma das partes diferente do total, ano fora de 2013–2023 ou totais que não batem entre tabelas.
- Uma diferença em relação aos números já publicados vira só um aviso, porque o Sicor é revisado.
- **Saída:** `app/dados/*.parquet`. Para ver na máquina: `python app/app.py`, depois abra http://localhost:8050.

## 12. Power BI (`powerbi/scripts/exportar_dados.py`)

**O que faz.** Exporta os Parquet que o relatório `powerbi/PS Impacta.pbip` lê.

- Se o Python do painel não tiver o geopandas, a etapa é pulada com aviso e o resto da rodada vale.
- Detalhes em [powerbi/README.md](powerbi/README.md).

## 13. Publicação (`automacao/publicar_dados.py` + GitHub Actions)

**O que faz.** Envia `app/dados` para a branch `data-view`, com um `MANIFESTO.json`. O envio aciona o
workflow **Painel**, que junta o código da `main` com os dados da `data-view`, roda o contrato de dados e publica no Plotly Cloud.

- Só faz commit novo, nunca force-push. Se os dados não mudaram, não faz nada.
- Para testar sem enviar: `make publicar-dados SIMULAR=1`.
- **Links públicos:**
  - [painel principal (GitHub Actions)](https://1e749734-f8cf-49fe-bdbc-ad0adf9467a8.plotly.app);
  - [painel da rota Databricks](https://55a02199-1295-4b54-8dd8-14b48331e5f2.plotly.app).

---

## As mesmas etapas em outros lugares

| Onde | Como roda | Etapas |
|---|---|---|
| Máquina local | `make rodada` | 1 a 13 |
| Airflow (Docker, todo dia às 02h) | DAG `impacta_etl_diario` | 1 a 10, na mesma ordem do `make run` |
| GitHub Actions, workflow `Dados` | `make rodada OFICIAL=1`, sem conta no GCP | 1 a 13 |
| Databricks, job `ps impacta - etl diario` | notebooks de `databricks/` em Spark | `1_bronze` → `2_prata` → `3_ouro` → `3b_conciliar` → `4_conferir` → `5_exportar` |

A rota Databricks usa as mesmas regras e passou no mesmo contrato de dados: 773 municípios, R$ 192,6 bi e 76,19% exposto.
Veja o [README do Databricks](databricks/README.md).
