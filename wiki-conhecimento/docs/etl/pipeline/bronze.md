# Camada bronze (Delta Lake)

```
inserção (arquivos como chegaram)  →  bronze (Delta, versionada)  →  prata  →  ouro
```

- **Inserção** é a saída de `insercao/insercao.py` (padrão `data/insercao`). A antiga pasta `.../Coleta bronze/datalake/bronze` tem o mesmo formato e serve de entrada com `PS_IMPACTA_INSERCAO`.
- **Bronze** copia a inserção para tabelas **Delta Lake** em `data/bronze/` (fora do Git), sem limpar nada. Só acrescenta `_arquivo`, o arquivo de origem de cada linha.

| Tabela Delta | Origem na inserção | Partição |
|---|---|---|
| `sicor_operacao` | `bigquery/sicor/operacao/*.parquet` | `ano_emissao` |
| `sicor_complemento` | `bigquery/sicor/recurso_publico_complemento_operacao/*.parquet` | `ano_emissao` |
| `prodes_municipio_bioma` | `bigquery/prodes/municipio_bioma.parquet` | — |
| `ibge_municipio` | `bigquery/ibge/municipio.parquet` | — |
| `bcb_empreendimento`, `bcb_categoria_emitente`, `bcb_instituicao`, `bcb_fonte_recurso`, `bcb_programa` | CSVs do BCB em `original/sicor/` | — |

**9 tabelas.** Os CSVs do BCB são lidos como Windows-1252 (`CP1252`), porque `FonteRecursos.csv` tem um travessão que o latin-1 recusa; na primeira vez o DuckDB baixa a extensão `encodings`. A bronze mostra uma barra `tqdm` pelas 9 tabelas, com o tempo.

**Por que Delta**
- **ACID:** cada carga é um commit atômico no `_delta_log`. Se falhar no meio, a tabela continua na versão anterior.
- **Versões:** toda carga vira uma versão nova, e dá para ler qualquer versão antiga (`pl.read_delta(caminho, version=0)`).
- **Idempotência:** cada versão guarda o `lote`, uma impressão digital dos arquivos de origem. Se a inserção não mudou, a carga não cria versão nova.

```bash
python etl/bronze/bronze.py   # PS_IMPACTA_INSERCAO = pasta da inserção (padrão data/insercao); PS_IMPACTA_DELTA = saída (padrão data/bronze)
pytest testes/test_bronze.py # sobre data/insercao: cópia fiel (mesmas linhas), idempotência, versão e time travel; pula se não existir
```
