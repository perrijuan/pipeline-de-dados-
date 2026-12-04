# Camada de inserção

```
inserção (arquivos como chegaram)  →  bronze (Delta)  →  prata  →  ouro
```

Um arquivo só, `insercao.py`. Cada item tenta o **GCP** (Base dos Dados, Parquet em `bigquery/`) e, se falhar, baixa do **site oficial** (BCB, INPE, IBGE, em `original/`) com httpx e, de reserva, a biblioteca padrão do Python.

- Baixa só o que a bronze usa: operação e complemento do Sicor (2013–2023), Prodes (desde 2009, para 2010 ter incremento), IBGE e 5 tabelas de códigos do BCB (estas só existem no site oficial).
- Recorte: os 9 estados com território na Amazônia Legal e **todas** as cidades deles, não só as da Amazônia Legal. Assim a prata separa `fora_amazonia_legal` de `sem_complemento`.
- Grava em `.part` e só renomeia no fim: nunca fica arquivo pela metade.
- O que já existe não é baixado de novo.
- A bronze lê o Parquet do GCP. Se um item vier do site oficial, ele fica em `original/` (outro formato) e a bronze ainda não lê.

```bash
gcloud auth login && gcloud config set project SEU_PROJETO   # só para o GCP
python insercao/insercao.py --so prodes      # um item; sem --so baixa tudo
python insercao/insercao.py --oficial        # pula o GCP
pytest insercao/                             # sem rede nem GCP
```

Saída: `PS_IMPACTA_INSERCAO` (padrão `data/insercao`).
