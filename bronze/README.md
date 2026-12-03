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
| `bcb_empreendimento`, `bcb_categoria_emitente`, `bcb_instituicao` | CSVs do BCB em `original/sicor/` | — |

**Por que Delta**
- **ACID:** cada carga é um commit atômico no `_delta_log`. Se falhar no meio, a tabela continua na versão anterior.
- **Versões:** toda carga vira uma versão nova, e dá para ler qualquer versão antiga (`pl.read_delta(caminho, version=0)`).
- **Idempotência:** cada versão guarda o `lote`, uma impressão digital dos arquivos de origem. Se a inserção não mudou, a carga não cria versão nova.

```bash
python bronze/bronze.py   # PS_IMPACTA_INSERCAO = pasta da inserção (padrão data/insercao); PS_IMPACTA_DELTA = saída (padrão data/bronze)
pytest bronze/            # cópia fiel (mesmas linhas da inserção), idempotência, versão e time travel
```
