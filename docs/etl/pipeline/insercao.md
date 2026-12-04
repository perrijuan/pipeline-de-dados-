# Camada de inserção

```
inserção (arquivos como chegaram)  →  bronze (Delta)  →  prata  →  ouro
```

Um arquivo só, `insercao.py`. Cada item tenta o **GCP** (Base dos Dados, Parquet em `bigquery/`) e, se falhar, baixa do **site oficial** (BCB, INPE, IBGE, em `original/`) com httpx e, de reserva, a biblioteca padrão do Python.

- Baixa só o que a bronze usa, **29 itens**: operação e complemento do Sicor (2013–2023, um por ano), Prodes (desde 2009, para 2010 ter incremento), IBGE e 5 tabelas do BCB (Empreendimento, CategoriaEmitente, FonteRecursos, Programa e a lista de instituições; estas só existem no site oficial).
- **Barra de progresso `tqdm`:** uma barra pelos itens, com o item atual, o tempo e a estimativa; no GCP, uma segunda barra com as linhas baixadas. As mensagens (`gcp`, `site oficial`, `já existia`, `FALHOU`) saem por `tqdm.write`, sem quebrar a barra.
- Recorte: os 9 estados com território na Amazônia Legal e **todas** as cidades deles, não só as da Amazônia Legal. Assim a prata separa `fora_amazonia_legal` de `sem_complemento`.
- Grava em `.part` e só renomeia no fim: nunca fica arquivo pela metade.
- O que já existe não é baixado de novo.
- A bronze lê o Parquet do GCP. Se um item vier do site oficial, ele fica em `original/` (outro formato) e a bronze ainda não lê. Por isso o `make run` roda `automacao/validar_insercao.py` antes da bronze: ele para e lista os arquivos que faltam. A reserva do site oficial protege o download, não a carga.
- Quem já baixou antes da mudança de recorte precisa apagar o complemento, o IBGE e o Prodes de `data/insercao/bigquery/` (o que já existe não é baixado de novo).

```bash
gcloud auth login && gcloud config set project SEU_PROJETO   # só para o GCP
python insercao/insercao.py --so prodes      # um item; sem --so baixa tudo
python insercao/insercao.py --oficial        # pula o GCP
pytest testes/test_insercao.py                # sem rede nem GCP
```

Saída: `PS_IMPACTA_INSERCAO` (padrão `data/insercao`).
