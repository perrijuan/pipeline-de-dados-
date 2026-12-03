# ETL: Sicor + Prodes + IBGE → base município-ano da Amazônia Legal (2013–2023)

O fluxo em `src/` (extract → transform) descrito na próxima seção usa a biblioteca padrão do Python (3.10+).

## Como rodar do zero
```bash
# a partir da raiz do repositório
python -m src.extract.download            # baixa os dados brutos para data/raw (cerca de 1,1 GB; o complemento do Sicor sozinho tem 454 MB)
python -m src.transform.build_prodes        # data/interim/prodes_municipio_ano.csv
python -m src.transform.build_sicor         # data/interim/sicor_municipio_ano_detalhe.csv + sicor_cobertura_municipio.csv
```
Para rodar só alguns anos: `python -m src.extract.download 2022 2023` e `python -m src.transform.build_sicor 2022 2023`.

## Coleta bronze

Há dois coletores independentes. Rode os comandos a partir da raiz do repositório. As versões do `requirements.txt` foram verificadas no Fedora com Python 3.15.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### Sites oficiais

`http_bronze.py` baixa arquivos do Banco Central, INPE e IBGE em `datalake/bronze/original/`. A coleta gera um `_manifesto.csv` com a origem e o tamanho dos arquivos baixados e usa `tqdm` para mostrar o progresso.

```bash
.venv/bin/python src/extract/http_bronze.py --check
.venv/bin/python src/extract/http_bronze.py          # menu de grupos
.venv/bin/python src/extract/http_bronze.py --tudo
```

### Base dos Dados no BigQuery

`bronze_gcp.py` grava os resultados das consultas em Parquet em `datalake/bronze/bigquery/`. Use seu login do `gcloud` e informe o projeto na linha de comando ou na configuração local do `gcloud`.

```bash
gcloud auth login
.venv/bin/python src/extract/bronze_gcp.py --check   # estima o volume das consultas
.venv/bin/python src/extract/bronze_gcp.py --so prodes
.venv/bin/python src/extract/bronze_gcp.py
```

O tempo varia conforme o volume e a conexão. As transformações documentadas acima leem `data/raw/`. A saída desses dois coletores fica em `datalake/bronze/`.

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
- [ ] Join final crédito × Prodes e validação de totais contra a MDCR.
- [ ] De-para do tipo de instituição (`cnpj_if` → público, privado ou cooperativa).

- Fontes, cobertura e decisões de junção: [FONTES_COBERTURA_DECISOES.md](FONTES_COBERTURA_DECISOES.md)
