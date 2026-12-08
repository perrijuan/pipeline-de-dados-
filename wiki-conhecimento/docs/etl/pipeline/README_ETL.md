# ETL: Sicor + Prodes + IBGE → base município-ano da Amazônia Legal (2013–2023)

> **Atualizado em 05/12/2026.** Os scripts `src/extract/http_bronze.py`, `bronze_gcp.py`, `download.py` e `src/transform/` não existem mais. A coleta é a camada de inserção (`insercao/insercao.py`) da branch `data-etl-elt`; o fluxo completo está no [README do pipeline](README.md).

## Como rodar do zero (Fedora, Python 3.15)
```bash
sudo dnf install python3-devel   # o pyiceberg compila na instalação no Python 3.15
make install                     # .venv + requirements.txt (versões fixas)
gcloud auth login                # a inserção usa o seu login do gcloud; nenhuma credencial vai para o código
make run                         # inserção -> bronze (Delta) -> prata -> ouro (Parquet + Iceberg) -> conferir-ouro
make test
```

## Inserção (coleta)

`insercao/insercao.py` (`make insercao`) baixa cada item primeiro do GCP (Base dos Dados no BigQuery, Parquet em `data/insercao/bigquery/`). Se o GCP falhar, baixa do site oficial (BCB, INPE, IBGE) em `data/insercao/original/`. Não baixa de novo o que já existe e nunca deixa arquivo pela metade.

```bash
.venv/bin/python insercao/insercao.py --so prodes     # só itens com "prodes" no nome
.venv/bin/python insercao/insercao.py --oficial       # pula o GCP, só sites oficiais
```

**Caminho reproduzível = GCP.** A bronze lê os Parquets da Base dos Dados (`make validar-insercao` confere antes). Os arquivos do site oficial são a reserva do download: ficam guardados como chegaram, mas ainda não são convertidos para a bronze. Outra pasta: `PS_IMPACTA_INSERCAO`.

## Coleta exploratória antiga (02/12)

Os notebooks de granularidade e por conjunto leram a coleta exploratória de 02/12 (`datalake/bronze/`), que já vinha filtrada para os 773 municípios da Amazônia Legal. A inserção atual traz as 9 UFs inteiras (809 municípios no IBGE; complemento com 2.052.277 linhas, contra 1.878.718); a ouro filtra para os 773. Nos resultados, valem os números da ouro.

## Fontes
| Arquivo | Origem | Unidade |
|---|---|---|
| `sicor_operacao_<ano>.gz` | BCB, microdados do Sicor | 1 linha = 1 operação (chave `REF_BACEN` + `NU_ORDEM`) |
| `sicor_complemento.gz` | BCB | município (código IBGE) de cada operação |
| `sicor_empreendimento.csv` | BCB | finalidade, atividade e produto |
| `sicor_categoria_emitente.csv` | BCB | porte: 2222 pequeno (até R$ 500 mil), 3333 médio (até R$ 3,5 mi), 4444 grande |
| `sicor_programa.csv` | BCB | 0001 Pronaf, 0050 Pronamp, 0999 sem programa |
| `prodes_municipal.csv` | INPE (PRODES digital) | município × bioma, incremento anual 2001–2023 (km²) |
| Lista da Amazônia Legal | IBGE 2022 | 772 municípios (**pendente**: o servidor do IBGE não respondeu) |

## Decisões e regras
- **Universo**: todo o crédito rural do Sicor nas UFs da Amazônia Legal. São excluídas as linhas com instrumento `99` (Termo de Adesão ao Proagro), porque não são financiamento.
- **Município**: vem do complemento. Operações sem correspondência ficam fora da base e são medidas, por ano e UF, em `sicor_cobertura_municipio.csv`.
- **Contratos**: contagem de `REF_BACEN` distintos em cada célula de agregação.
- **Ano do crédito**: ano de `DT_EMISSAO` (ano civil). **Ano do Prodes**: agosto de t−1 a julho de t. O alinhamento entre os dois é decisão da análise.
- **Prodes**: os municípios em mais de um bioma são somados por `cod_ibge`.

## Status (02/12)
- [x] Prodes município-ano testado: 6.536 linhas município×bioma viram 5.570 municípios × 23 anos.
- [x] Sicor testado com 2023 + complemento. Nas UFs da AML foram 245.182 operações e R$ 89,4 bi. **Só R$ 28,2 bi (32%) acharam município no complemento**; 69.419 operações ficaram sem município. A perda é maior no MT, onde 79% do valor ficou sem município. O BCB descreve o complemento como cobrindo operações com recurso público ou Proagro, então o universo com município é um subconjunto do crédito. **Decisão em aberto:** usar esse subconjunto como universo ou buscar o total municipal na MDCR. A base saiu com 786 municípios, porque o MA ainda não foi filtrado pela lista oficial.
- [ ] Download e build de 2013–2022.
- [ ] Filtro pela lista oficial da Amazônia Legal.
- [x] Join final crédito × Prodes e validação de totais contra a MDCR (`etl/ouro/conciliar.py`).
- [ ] De-para do tipo de instituição (`cnpj_if` → público, privado ou cooperativa).

- Fontes, cobertura e decisões de junção: [FONTES_COBERTURA_DECISOES.md](FONTES_COBERTURA_DECISOES.md)
