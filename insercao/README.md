# Camada de inserção

```
inserção (arquivos como chegaram)  →  bronze (Delta)  →  prata  →  ouro
```

Coleta os dados brutos por dois caminhos, com fallback:

| Caminho | Arquivo | De onde | Grava em |
|---|---|---|---|
| GCP (1º) | `gcp.py` | Base dos Dados no BigQuery, uma consulta por tabela e ano, com teto de GB | `bigquery/*.parquet` |
| Método normal (reserva) | `oficial.py` | sites do Banco Central, INPE e IBGE; tenta httpx → playwright → urllib e repete se o site cair | `original/...` |

- **Fallback:** o que falhar no GCP (sem login, sem projeto, erro na consulta) é baixado do site oficial equivalente. `estban` e `dicionario` só existem no GCP.
- **Sempre do site oficial:** os CSVs de códigos do BCB (empreendimento, categoria do emitente, instituições), que a bronze usa.
- **Sem arquivo pela metade:** grava em `.part` e só renomeia no fim.
- **Idempotente:** o que já existe (e, no site, tem o mesmo tamanho) não é baixado de novo; `--forcar` refaz.
- **Linhagem:** `_manifesto.csv` guarda origem, método, data, bytes e SHA-256 de cada arquivo.

```bash
gcloud auth login                     # só para o GCP
python insercao/insercao.py --check   # estima GB e confere links, sem baixar
python insercao/insercao.py           # auto: GCP com fallback (--modo gcp | oficial; --so prodes)
pytest insercao/                      # fallback GCP→oficial, entre bibliotecas, idempotência (sem rede)
```

Saída: `PS_IMPACTA_INSERCAO` (padrão `data/insercao`). A bronze lê o mesmo layout (`bigquery/` e `original/`).
