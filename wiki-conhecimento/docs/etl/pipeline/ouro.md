> Código na branch [`data-etl-elt`](https://github.com/perrijuan/ps-impacta-trilha-engenharia/tree/data-etl-elt/ouro), pasta `etl/ouro/` (`ouro.py`, `ouro.sql`, `checagens.sql`, `conferir.py`, `grafico.py`, `ipca_sgs_433.json`). Esta página é o README da camada, movido para a wiki. Publicada em 04/12/2026.

# Camada ouro | PS Impacta

Análise descritiva do crédito rural contratado entre 2013 e 2023 em municípios da Amazônia Legal. A ouro lê a prata do pipeline e produz Parquet e tabelas CSV, sem gravar na prata. As seis respostas numéricas estão em [Resultados](../../relatorios/08_resultados_ouro.md).

## Reproduzir no Fedora

Na raiz do repositório, rode `make install` e `make run`. Com a prata pronta,
`make ouro` gera os arquivos em `data/ouro/`, em cerca de 30 segundos na
execução local de referência. `make grafico` gera a figura da análise.
Use `make conferir-ouro` para as seis checagens manuais. Leia o
[guia de integração](integracao_etl_ouro.md) para os requisitos
da coleta e a relação entre as etapas.

A saída padrão pode ser alterada por `PS_IMPACTA_OURO` ou `--saida`.
A entrada usa `PS_IMPACTA_PRATA` ou `--prata`. O arquivo
`ipca_sgs_433.json` é a resposta da API do SGS 433, janeiro de 2013 a
julho de 2024. O parâmetro `--atualizar-ipca` consulta a série novamente
para esse intervalo.

## Dicionário

| Arquivo | Grão e campos |
|---|---|
| `dim_municipio` | Município da Amazônia Legal. `id_municipio`, `nome_municipio` e `sigla_uf` do IBGE na prata. `tem_prodes` e `tem_amazonia` indicam presença em qualquer ano da série Prodes e do bioma Amazônia, respectivamente. |
| `desmatamento_mun_ano` | Município × `ano_prodes`. `area_municipio_km2` é a área total no Prodes, somada por bioma na prata. `incremento_1` é a diferença anual dos acumulados dentro de cada bioma, somada para o município quando os incrementos estão disponíveis. `incremento_3` soma os três ciclos terminando naquele ano, exigindo três incrementos. `incremento_amazonia` usa só o bioma Amazônia. `incremento_desde_2010` soma incrementos desde 2010, exigindo a sequência completa. Todas as medidas são em km². |
| `credito_mun_ano` | Município × ano civil × total ou finalidade. `total_finalidades` identifica o total recontado diretamente sobre as parcelas. Inclui todos os município–ano no total e as finalidades observadas em separado. `desmatamento_no_ano_km2` e `desmatamento_amazonia_no_ano_km2` correspondem ao ciclo Prodes cujo ano final coincide com o ano civil da linha. Para a classificação de exposição, use `credito_ref` ou `exposicao`. |
| `credito_ref` | Município × ano civil × `ano_prodes_ref` × finalidade × porte × tipo de instituição. A referência termina em julho, antes da emissão. `finalidade`, `porte` e `tipo_instituicao` são classificações das dimensões da prata. A linha também traz `nome_municipio`, `sigla_uf`, `tem_amazonia`, área e os incrementos da referência. |
| `exposicao` | Cada célula de `credito_ref` × `definicao`, com `medida` na unidade da regra e `status` igual a `exposto`, `nao_exposto`, `sem_dado` ou `fora_do_bioma`. `recente` indica se a definição compõe as estatísticas usuais de desmatamento recente. |
| `definicao` | Parâmetros `janela_anos` (zero indica acumulado desde 2010), `unidade` (km² ou km² por 1.000 km²), `bioma`, `limiar` inclusivo e `recente`. |
| `cobertura` | Ano civil ou período inteiro (ano nulo) × nível (`dimensao`) × `categoria`. Conta parcelas e referências Bacen distintas nas nove UFs e no universo. `valor_9_ufs`, `valor_no_universo` e `valor_sem_municipio` estão em reais nominais. `cobertura_pct` e `sem_municipio_pct` usam `valor_9_ufs` como denominador. |
| `recortes` | Definição × ano civil ou período inteiro (ano nulo) × total, finalidade, porte ou tipo de instituição. Soma parcelas e valor nominal. `valor_exposto`, `valor_nao_exposto`, `valor_sem_dado` e `valor_fora_do_bioma` são partes do total do grupo. As respectivas porcentagens usam o total do grupo. `exposto_entre_classificaveis_pct` divide pelo valor exposto mais o não exposto. `cobertura_pct` divide o valor do grupo pelo valor correspondente nas nove UFs. |
| `sensibilidade` | Definição × limiar na unidade da regra. Valor nominal exposto e sua porcentagem no universo de 2013 a 2023. |
| `comparacao_cpi` | Definição × período civil 2020–2023. Valores totais e expostos em reais de julho de 2024. `exposto_real_pct` usa valores corrigidos, `exposto_nominal_pct` usa valores nominais, e `cobertura_real_pct` usa o valor corrigido das nove UFs como referência. |
| `ipca` | `ano` × `mes`. `ipca_pct` é a variação mensal da série SGS 433 (IBGE via BCB). `fator_jul2024` é o produto de (1 + IPCA/100) dos meses posteriores até julho de 2024. |

Campos comuns de crédito: `valor_nominal` soma `valor_parcela_brl` da prata. `valor_real_jul2024` corrige cada parcela pelo fator do seu mês de emissão e arredonda ao centavo antes de somar. `parcelas` conta linhas. `contratos` conta referências Bacen distintas na própria célula e exige nova contagem para totais de outras dimensões.

## Ouro em Apache Iceberg

Depois das checagens (`checar_saida`), `etl/ouro/iceberg.py` publica cada saída numa tabela Iceberg. Se uma checagem falha, nada é publicado. O DuckDB faz as contas; o PyIceberg só grava.

| Peça | Valor |
|---|---|
| Catálogo | `SqlCatalog` `ps_impacta`, SQLite em `data/ouro/iceberg/catalogo.db` (outra pasta: `PS_IMPACTA_ICEBERG`) |
| Dados | `data/ouro/iceberg/warehouse/` (fora do Git; o metadado guarda caminhos absolutos, e `make ouro` regenera) |
| Tabelas | namespace `ouro`, uma por saída, com o mesmo nome (`ouro.recortes`, `ouro.exposicao`, ...) |
| Propriedades da tabela | `comment`, `ps_impacta.chave` (o grão), `ps_impacta.fonte` = `prata`, `ps_impacta.definicao_principal` = `A-área`, `ps_impacta.impressao` |
| Propriedades do snapshot | commit do Git, impressão, data da execução, `ps_impacta.ipca_base` = `2024-07` |
| Doc das colunas | `etl/ouro/dicionario.json`, a mesma fonte dos comentários das tabelas |

**Sem mudança, sem snapshot.** A impressão é `count(*)` e `sum(hash(linha))` do Parquet. Se for igual à `ps_impacta.impressao` da tabela, ela é pulada, como o "sem mudança" da bronze Delta. Os dados e a impressão nova entram na mesma transação.

```python
# histórico e versão antiga
import sys; sys.path.insert(0, "ouro")
from pathlib import Path
from iceberg import catalogo
t = catalogo(Path("data/ouro/iceberg")).load_table("ouro.recortes")
t.inspect.snapshots()                          # uma linha por rodada que mudou a tabela
t.scan(snapshot_id=t.history()[0].snapshot_id).to_arrow()
```

Pelo Polars: `pl.scan_iceberg(t)`. Pelo DuckDB: `INSTALL iceberg; LOAD iceberg;` e `SELECT * FROM iceberg_scan('<t.metadata_location>')`.

**Por que Delta na bronze e Iceberg na ouro.** A bronze guarda o histórico das cargas e precisa de idempotência e time travel, o que o Delta já faz. A ouro é o produto de consumo: o Iceberg dá um catálogo com schema documentado e propriedades por snapshot, que DuckDB, Polars, Spark e Trino leem. O custo é uma dependência a mais (`pyiceberg[sql-sqlite]`, que no Python 3.15 compila na instalação e precisa do `python3-devel`).

## Consultas para reproduzir os números do relatório

Execute a partir da raiz do repositório em DuckDB. Os CSVs de mesmo nome contêm os resultados completos.

```sql
SELECT * FROM read_parquet('data/ouro/cobertura.parquet')
WHERE dimensao = 'total'
ORDER BY ano NULLS LAST;

SELECT definicao, ano, dimensao, categoria, valor_nominal, valor_exposto,
       exposto_pct, sem_dado_pct, fora_do_bioma_pct, cobertura_pct
FROM read_parquet('data/ouro/recortes.parquet')
ORDER BY definicao, ano NULLS LAST, dimensao, categoria;

SELECT * FROM read_parquet('data/ouro/comparacao_cpi.parquet')
ORDER BY definicao;
```
