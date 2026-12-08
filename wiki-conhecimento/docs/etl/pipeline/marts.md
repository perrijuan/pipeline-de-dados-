# Data marts da ouro

Views em estrela sobre a camada ouro: dimensões compartilhadas (`dim`) e três marts com os nomes do que o case avalia. Cada view lê só a ouro que já passou nas checagens. Nenhuma regra é recalculada fora de `etl/ouro/ouro.sql`.

```bash
make marts            # ou: python etl/ouro/marts.py (depois de ouro.py e conciliar.py)
```

| Saída | Para quê |
|---|---|
| `data/ouro/marts.duckdb` | Banco DuckDB com as views em 4 schemas. Abra a partir da raiz do repositório. |
| `data/ouro/marts/<schema>/<view>.parquet` | Cada view em Parquet zstd. Serve para Power BI, Excel e notebooks. |

Código: [`etl/ouro/marts.sql`](../../../../etl/ouro/marts.sql) e [`etl/ouro/marts.py`](../../../../etl/ouro/marts.py). Testes: `testes/test_marts.py`. Dicionário: seção `marts` de `etl/ouro/dicionario.json`. A DAG das 02h roda os marts depois da conciliação: `ouro → conciliar → marts → conferir`.

> **Leitura correta.** A exposição é **territorial**: o crédito conta como exposto quando o **município** passa o limiar. Não diz que a operação ou o imóvel financiado desmatou. O universo é o Sicor com município identificado, Amazônia Legal, 2013–2023, e cobre **43,8% da MDCR** do BCB. Finalidade, porte e instituição não se cruzam, porque a fonte não as cruza.

```mermaid
flowchart LR
  D[dim<br/>município, ano, definição,<br/>categoria, universo] --- E[exposicao<br/>risco da carteira]
  D --- C[cobertura<br/>universo e qualidade]
  D --- R[referencia<br/>CPI, períodos, concentração]
```

## `dim`: dimensões compartilhadas

| View | Chave | Linhas* | Conteúdo |
|---|---|---|---|
| `municipio` | id_municipio | 773 | Nome, UF, flags Prodes/Amazônia, área km² |
| `ano` | ano | 11 | Período 2013-2017/2018-2023, janela CPI, fator IPCA jul/2024 |
| `definicao` | definicao | 5 | As 5 definições, com descrição |
| `categoria` | dimensao, categoria | 12 | Finalidades, portes e instituições |
| `universo` | — | 1 | Texto do universo e cobertura MDCR (43,78%) |

## 1. `exposicao`: quanto crédito vai para municípios com desmatamento

| View | Chave | Linhas* | Conteúdo |
|---|---|---|---|
| `fato_municipio_ano` | município × ano × definição × ciclo Prodes | 79.840 | Nominal e real, exposto, não exposto, fora do bioma, situação do Prodes (sem dado, zero, positivo), cobertura MDCR |
| `recortes` | definição × ano × dimensão × categoria | 600 | Exposto por finalidade, porte e instituição, nominal e real, com participação |
| `sensibilidade` | definição × limiar | 26 | Como o % exposto muda com o limiar |

O ciclo Prodes entra na chave do fato porque o crédito de jan–jul e o de ago–dez do mesmo ano usam ciclos diferentes.

## 2. `cobertura`: o que o dado alcança e onde ele é fraco

| View | Chave | Linhas* | Conteúdo |
|---|---|---|---|
| `uf_ano` | UF × ano | 99 | Ouro contra a MDCR |
| `fonte` | fonte de recurso | 29 | O que a ouro alcança de cada fonte |
| `municipio_ano` | município × ano | 8.503 | Ouro contra a MDCR, perda, % e flag ouro acima da MDCR |
| `qualidade_ano` | ano | 11 | R$ e células sem dado do Prodes, com desmatamento zero, fora do bioma, sem MDCR |

## 3. `referencia`: comparação com a CPI e evolução

| View | Chave | Linhas* | Conteúdo |
|---|---|---|---|
| `serie_anual` | ano × definição | 55 | Nominal e real (IPCA jul/2024), % exposto nos dois |
| `comparacao_cpi` | definição | 5 | 2020–2023 em R$ de jul/2024 |
| `fronteira` | município × definição | 3.860 | R$ exposto real 2013–2017 × 2018–2023 e variação |
| `concentracao` | ano | 11 | % do crédito nos 10 e nos 50 maiores municípios |

\* Contagens da rodada de 07/12/2026, com os dados baixados do zero pela rede.

## Testes de conciliação

- Os 4 schemas existem, e toda view tem Parquet e linhas.
- Cada mart fecha o crédito da ouro (R$ 192,6 bi): fato e série anual nas 5 definições, recortes em cada dimensão, cobertura por município.
- A `A-área` dá o mesmo % exposto (76,19%) no fato, na série anual, em cada dimensão dos recortes e na ouro (`recortes.parquet`).
- A fronteira fecha com o R$ exposto real do fato.
- As chaves são únicas.

## Exemplo

```python
import duckdb
con = duckdb.connect("data/ouro/marts.duckdb", read_only=True)
con.sql("SELECT * FROM referencia.serie_anual WHERE definicao = 'A-área' ORDER BY ano").show()
```
