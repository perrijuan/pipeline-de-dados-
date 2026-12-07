# Data marts da ouro

Views prontas sobre a camada ouro, separadas por área de analistas. Cada view lê só a ouro que já passou nas checagens. Nenhuma regra é recalculada fora de `ouro/ouro.sql`.

```bash
make marts            # ou: python ouro/marts.py (depois de ouro.py e conciliar.py)
```

| Saída | Para quê |
|---|---|
| `data/ouro/marts.duckdb` | Banco DuckDB com as views em 3 schemas. Abra a partir da raiz do repositório. |
| `data/ouro/marts/<area>/<view>.parquet` | Cada view gravada em Parquet com compressão zstd, cerca de 0,5 MB no total. Serve para Power BI, Excel e notebooks. |

Código: [`ouro/marts.sql`](../../../../ouro/marts.sql) e [`ouro/marts.py`](../../../../ouro/marts.py). Os testes ficam em `testes/test_marts.py`. A DAG das 02h roda os marts depois da conciliação: `ouro → conciliar → marts → conferir`.

## As três áreas

```mermaid
flowchart LR
  O[(ouro<br/>checada)] --> R[risco<br/>crédito e carteiras]
  O --> T[territorio<br/>municípios e fronteira]
  O --> P[politicas<br/>cobertura e comparação]
```

### 1. `risco`: risco socioambiental do crédito

Para quem analisa carteiras, instituições e produtos.

| View | Grão | Linhas* | Conteúdo |
|---|---|---|---|
| `exposicao_recortes` | definição × ano × recorte × categoria | 524 | Valor exposto, não exposto, sem dado e fora do bioma, por finalidade, porte e tipo de instituição |
| `exposicao_municipio` | município × ano × definição | 40.695 | Crédito, valor real e % exposto do município |
| `sensibilidade` | definição × limiar | 26 | Como o % exposto muda com o limiar |

### 2. `territorio`: monitoramento territorial

Para quem acompanha municípios, UFs e o avanço do desmatamento.

| View | Grão | Linhas* | Conteúdo |
|---|---|---|---|
| `municipio_ano` | município × ano | 8.503 | Crédito, valor real, contratos, desmatamento do ciclo e desmatamento por 1.000 km² |
| `uf_ano` | UF × ano | 99 | Crédito, desmatamento e % exposto pela definição principal |
| `fronteira` | município | 772 | R$ exposto em 2013–2017 contra 2018–2023, e a variação |

### 3. `politicas`: pesquisa e políticas públicas

Para quem discute universo, cobertura e comparação com outros estudos.

| View | Grão | Linhas* | Conteúdo |
|---|---|---|---|
| `cobertura_mdcr` | UF × ano | 99 | Ouro contra a MDCR do BCB, com a perda de cobertura |
| `cobertura_fonte` | fonte de recurso | 29 | O que a ouro alcança de cada fonte |
| `serie_anual` | ano × definição | 55 | R$ nominais e reais (IPCA, jul/2024) e % exposto |
| `comparacao_cpi` | definição | 5 | 2020–2023 em R$ de jul/2024, para comparar com a CPI |

\* Contagens da rodada de 07/12/2026, com os dados baixados do zero pela rede.

## Garantias (testes)

- As três áreas existem, e toda view tem Parquet e linhas.
- O crédito de `territorio.municipio_ano`, `territorio.uf_ano` e `politicas.serie_anual` é igual ao total da ouro (`credito_mun_ano`).
- O R$ exposto de `risco.exposicao_municipio` é igual ao de `risco.exposicao_recortes` (linha de total) e à soma dos dois períodos de `territorio.fronteira`.
- As chaves são únicas em cada view.

A definição principal é a `A-área`. Na rodada de 07/12, ela deu 76,19% de crédito exposto.

## Exemplo

```python
import duckdb
con = duckdb.connect("data/ouro/marts.duckdb", read_only=True)
con.sql("SELECT * FROM territorio.uf_ano WHERE ano = 2023 ORDER BY valor_nominal DESC").show()
```
