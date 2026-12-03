# Guia de estudos — Engenharia de dados no case PS Impacta

Objetivo do case (trilha Engenharia): fluxo reproduzível **Sicor + Prodes + IBGE → base município‑ano da Amazônia Legal, 2013–2023**, com universo, cobertura, chaves, duplicidades e validação de totais documentados. A leitura é **descritiva**, não causal.

Arquivos de apoio nesta pasta: `exemplos.py` (testado no Fedora, roda em ~1 s) e `exemplos.R` (mesma lógica, não testado: faltam pacotes R).

---

## 1. Mapa do case em uma tabela

| Fonte | Arquivo no datalake (bronze) | Grão (1 linha =) | Chave | Cadência | Armadilha principal |
|---|---|---|---|---|---|
| Sicor operação | `bigquery/sicor/operacao/AAAA.parquet` | parcela de uma operação | `id_referencia_bacen` + `numero_ordem` | diária (data de emissão) | `id_referencia_bacen` sozinho repete |
| Sicor complemento (recurso público) | `bigquery/sicor/recurso_publico_complemento_operacao/` | parcela com recurso público | mesma chave | diária | é a **única** fonte de `id_municipio`; só cobre recurso público |
| IBGE municípios | `bigquery/ibge/municipio.parquet` | município | `id_municipio` (7 dígitos) | estática | existe também `id_municipio_bcb`, outro código |
| Prodes | `bigquery/prodes/municipio_bioma.parquet` | município × bioma × ano | `id_municipio`, `bioma`, `ano` | anual, ciclo **ago–jul** | `desmatado` é **acumulado**; vários biomas por município |
| Brutos BCB | `original/sicor/operacao_AAAA.gz` + CSVs de domínio | idem | idem | — | `;`, latin‑1, cabeçalho com `#` |

Raiz: `/home/luar/Desktop/datalake/Coleta bronze/datalake/` (camadas `bronze/`, `silver/`, `gold/`). O `_manifesto.csv` guarda URL, data e SHA‑256 de cada download: é sua prova de origem.

---

## 2. Trilha de estudo (conceito → onde aparece no case)

Estude na ordem. Cada bloco tem: o que aprender, o exercício no case e a pergunta que a banca pode fazer.

**Bloco 1 — Ingestão e formatos (bronze)**
- Aprender: CSV vs Parquet (colunar, tipado, compacto), encoding, separador, hash de arquivo, idempotência (rodar 2× dá o mesmo resultado).
- Exercício: abrir `_manifesto.csv`, recalcular o `sha256sum` de um `.gz` e comparar.
- Banca: "Se o BCB republicar 2021, como você percebe?" → hash/tamanho no manifesto.

**Bloco 2 — Grão, chaves e duplicidade**
- Aprender: grão da tabela, chave natural vs composta, `COUNT(*)` vs `COUNT(DISTINCT)`, fan‑out de JOIN.
- Exercício: consultas 1 e 2 do `exemplos.py`. Em 2023: 245.084 linhas, 203.745 referências distintas, 245.084 pares referência+ordem → a chave é composta.
- Banca: "Por que seu total não dobrou no JOIN?" → chave testada única nos dois lados antes do JOIN.

**Bloco 3 — Limpeza e conformação (silver)**
- Aprender: tipos, datas, códigos com zero à esquerda (guardar como texto), tabelas de domínio (`Programa.csv`, `FonteRecursos.csv`...).
- Exercício: juntar operação com `Empreendimento.csv` e traduzir finalidade; contar códigos sem descrição.
- Banca: "O que acontece com código que não está no domínio?" → vira categoria `desconhecido` contada, nunca descartada em silêncio.

**Bloco 4 — Integração e modelagem (gold)**
- Aprender: tabela fato × dimensão, agregação para município‑ano, `LEFT` vs `INNER JOIN` e quanto cada um perde.
- Exercício: consulta 3 (cobertura) e 5 (exposição).
- Banca: "Quanto do crédito ficou fora da base?" → em 2023 só **30,54%** do valor tem município (61,64% em 2013). Isso é a maior limitação do projeto.

**Bloco 5 — Séries temporais e janelas**
- Aprender: `LAG`, `PARTITION BY`, janelas móveis (1 e 3 anos), defasagem t‑1.
- Exercício: consulta 4 (incremento Prodes = acumulado_t − acumulado_t‑1, somando biomas antes).
- Banca: "Por que t‑1?" → o Prodes do ano t vai de ago/t‑1 a jul/t; usar t‑1 garante que o desmatamento aconteceu antes da contratação.

**Bloco 6 — Qualidade e validação**
- Aprender: testes de dados (unicidade, não‑nulo, intervalo, reconciliação de totais), diferença entre ausente e zero.
- Exercício: comparar total por UF‑ano com a MDCR (Matriz de Dados do Crédito Rural do BCB) — **ainda pendente no projeto**.
- Banca: "Como você sabe que o pipeline está certo?" → testes automáticos + totais batidos com fonte oficial + diferenças explicadas.

**Bloco 7 — Reprodutibilidade e entrega**
- Aprender: ambiente declarado (`pyproject.toml`/`renv.lock`), `Makefile`, Git, dicionário de dados, README, USO_DE_IA.md.
- Exercício: clonar o repositório numa pasta limpa, rodar `make run` e `make test`.
- Banca: "Outra pessoa reproduz em quanto tempo?" → comandos únicos e versões fixadas.

**Bloco 8 — Orquestração e escala (diferencial)**
- Aprender: DAG de etapas, reprocessar só o ano novo (incremental), DuckDB lendo Parquet sem carregar tudo na memória.
- Banca: "E se fossem 30 anos?" → partição por ano, leitura colunar, processamento incremental.

---

## 3. Base de consultas (SQL DuckDB) — modelos para adaptar

Ler todos os anos de uma vez:
```sql
SELECT ano_emissao, count(*) n, sum(valor_parcela_credito)/1e9 valor_bi
FROM read_parquet('.../sicor/operacao/*.parquet', union_by_name = true)
GROUP BY ALL ORDER BY 1;
```

Testar se uma chave é única (deve retornar zero linhas):
```sql
SELECT id_referencia_bacen, numero_ordem, count(*) n
FROM op GROUP BY ALL HAVING count(*) > 1;
```

Medir perda de um JOIN (sempre antes de confiar no resultado):
```sql
SELECT count(*) total,
       count(*) FILTER (WHERE c.id_municipio IS NULL) sem_municipio
FROM op o LEFT JOIN comp c USING (id_referencia_bacen, numero_ordem);
```

Incremento anual a partir de acumulado:
```sql
WITH m AS (SELECT id_municipio, ano, sum(desmatado) acum FROM prodes GROUP BY ALL)
SELECT *, acum - lag(acum) OVER (PARTITION BY id_municipio ORDER BY ano) incremento
FROM m;
```

Janela de 3 anos (soma de t‑3 a t‑1):
```sql
SELECT id_municipio, ano,
       sum(incremento) OVER (PARTITION BY id_municipio ORDER BY ano
                             ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) inc_3a
FROM desm;  -- junte com crédito do ano = ano + 1
```

Recorte por finalidade/porte/instituição (troque a coluna do GROUP BY):
```sql
SELECT id_empreendimento, sum(valor) valor, 
       sum(valor) FILTER (WHERE exposto) / sum(valor) pct_exposto
FROM base GROUP BY ALL ORDER BY valor DESC;
```

Reconciliação com fonte externa:
```sql
SELECT sigla_uf, ano, sum(valor) nosso, mdcr.valor oficial,
       100 * (sum(valor) / mdcr.valor - 1) dif_pct
FROM base JOIN mdcr USING (sigla_uf, ano) GROUP BY ALL;
```

Em Python: `duckdb.sql(query).df()`. Em R: `DBI::dbGetQuery(con, query)` ou `dplyr` + `dbplyr` (veja `exemplos.R`).

---

## 4. Onde tomar cuidado (checklist de armadilhas)

| # | Armadilha | Sintoma | Como checar | Como tratar |
|---|---|---|---|---|
| 1 | Chave incompleta | total maior que o real | consulta de unicidade | usar `id_referencia_bacen` + `numero_ordem` |
| 2 | Fan‑out no JOIN | valor dobra após JOIN | comparar soma antes/depois | deduplicar o lado direito antes |
| 3 | Município só no complemento público | 30% de cobertura em 2023 | consulta 3 | documentar universo; reportar valor sem município |
| 4 | Prodes acumulado tratado como anual | exposição ~100% | olhar `desmatado` crescer sempre | `LAG` por município |
| 5 | Biomas não somados | município duplicado | contar linhas por município‑ano | `GROUP BY id_municipio, ano` antes do `LAG` |
| 6 | Ano Prodes ≠ ano civil | desmatamento "depois" do crédito | — | defasar t‑1 e explicar ago–jul |
| 7 | Ausente tratado como zero | exposição subestimada | contar `NULL` após LEFT JOIN | categoria separada "sem dado" |
| 8 | Janela 3 anos em 2013 | Prodes começa em 2010 → 2013 só tem 2 incrementos | conferir anos | usar janela 3a a partir de 2014 |
| 9 | Códigos com zero à esquerda | JOIN falha em silêncio | `typeof`, tamanho do texto | manter como `VARCHAR` |
| 10 | Dois códigos de município | IBGE (7 díg.) × BCB | olhar `id_municipio_bcb` | padronizar tudo no IBGE |
| 11 | Encoding/separador dos brutos | acentos quebrados, 1 coluna só | `head` do arquivo | `delim=';'`, `encoding='latin-1'` |
| 12 | Valores nominais | 2013 vs 2023 incomparáveis | — | dizer "nominal" ou deflacionar (IPCA) e documentar |
| 13 | Limiar arbitrário | resultado muda muito | sensibilidade 1, 5, 50 km² | mostrar curva (1 km²: 90,78%; 5 km²: 71,71% em 2023) |
| 14 | Linhas que não são crédito | Termo de adesão Proagro somado | filtrar por instrumento | excluir e contar o excluído |
| 15 | Causalidade | "crédito causa desmatamento" | — | linguagem descritiva sempre |
| 16 | Comparar com os 36% da CPI | conclusões iguais em universos diferentes | — | CPI: imóvel/CAR, 2020–2024; aqui: município, 2013–2023 |
| 17 | Microdados no Git | dados pessoais/peso | `git status` | `data/` no `.gitignore`, só agregados |

---

## 5. Exemplos de buscas (para estudar e para fontes)

Documentação primária:
- `site:bcb.gov.br sicor leiaute operação básica`
- `site:bcb.gov.br "Matriz de Dados do Crédito Rural"`
- `site:terrabrasilis.dpi.inpe.br prodes municípios incremento`
- `site:ibge.gov.br "Amazônia Legal" lista de municípios`
- `basedosdados br_bcb_sicor dicionário`

Conceitos:
- `duckdb read_parquet union_by_name`
- `duckdb window functions lag partition`
- `dbplyr duckdb window_order lag`
- `data engineering medallion architecture bronze silver gold`
- `great expectations` ou `pandera` (testes de dados em Python); `pointblank` (em R)
- `dimensional modeling fact table grain Kimball`
- `idempotent data pipeline`

Contexto do case:
- `Climate Policy Initiative crédito rural desmatamento 2024`
- `Resolução CMN 3.545 crédito rural bioma Amazônia` (exigências ambientais para o crédito desde 2008)

Dica de busca: comece pelo `site:` do órgão oficial; blog e Stack Overflow só para sintaxe.

---

## 6. Rotina sugerida até a entrega

1. Rodar `exemplos.py` para 2013 e 2023 e anotar as diferenças.
2. Refazer as consultas sozinho, sem olhar o arquivo.
3. Escrever o dicionário de dados da base gold (coluna, tipo, origem, regra).
4. Fazer a reconciliação com a MDCR (pendente no projeto).
5. Ensaiar a arguição com as perguntas "Banca:" da seção 2.

## Como rodar

```bash
wsl.exe -d FedoraPantheon
cd /mnt/c/Users/perri/OpenBot/Shared/guia-eng-dados
~/Desktop/datalake/notebooks-analise/.venv/bin/python3 exemplos.py 2023 1   # ano, limiar km²
Rscript exemplos.R 2023 1   # depois de instalar os pacotes indicados no topo
```
