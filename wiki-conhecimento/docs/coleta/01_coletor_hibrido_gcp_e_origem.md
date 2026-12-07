# Coletor híbrido — BigQuery (Base dos Dados) com fallback para fontes originais
## Caso PS Impacta: Crédito rural e desmatamento na Amazônia Legal

Objetivo: mostrar capacidade nas duas opções do enunciado (fontes originais E Base dos Dados no GCP), sem escolher uma só. O coletor tenta primeiro o BigQuery e, se não houver credencial/projeto, baixa dos sites oficiais como faz hoje.

---

## 1. Como funciona o coletor híbrido

| Camada | Tenta primeiro | Fallback | Por quê |
|--------|---------------|----------|---------|
| Sicor | BigQuery: `basedosdados.br_bcb_sicor` | HTTP direto do BCB | Mostra domínio do GCP; fallback prova autonomia |
| Prodes | BigQuery: `basedosdados.br_inpe_prodes.municipio_bioma` | HTTP direto do INPE/TerraBrasilis | Idem |
| IBGE / Municípios | BigQuery: `basedosdados.br_bd_diretorios_brasil.municipio` | HTTP direto do IBGE | Idem |
| Estban | BigQuery: `basedosdados.br_bcb_estban` | HTTP direto do BCB | Idem |
| MDCR | HTTP direto do BCB | HTTP direto do BCB | Não está na Base dos Dados |

**Lógica de decisão:**
1. Se houver `GOOGLE_APPLICATION_CREDENTIALS` ou `gcloud auth application-default login` configurado → consulta BigQuery (filtrando por `ano_emissao` entre 2013 e 2023, como o case pede).
2. Se não houver credencial ou a consulta falhar → baixa dos sites oficiais por HTTP (caminho que já existe no `baixar_bronze` ([código](../../coleta/baixar_bronze.md))).

Ambos os caminhos gravam na mesma estrutura de saída (`dados/bronze/<fonte>/`) com `manifest.csv` (URL/tamanho/SHA-256 ou equivalente do BigQuery) e tqdm para progresso.

---

## 2. Tabelas exatas da Base dos Dados (verificadas com o ml engineer)

| Base | Tabela no BigQuery (`basedosdados`) | Coluna de ano | Filtro do case |
|------|------------------------------------|---------------|----------------|
| Sicor | `br_bcb_sicor` | `ano_emissao` | 2013–2023 |
| Prodes | `br_inpe_prodes.municipio_bioma` | `ano` | 2000–2023 (filtrar 2013–2023) |
| Estban | `br_bcb_estban.municipio` | `ano` | 2013–2023 |
| Municípios | `br_bd_diretorios_brasil.municipio` | — | `amazonia_legal = 1` (já tem a coluna) |
| MDCR | não está na Base dos Dados | — | fonte original apenas |

**Nota de gasto:** toda consulta passa por um *dry run* antes de rodar de verdade. Se passar do limite definido, não executa. BigQuery sandbox é gratuito (1 TB de consulta/mês).

---

## 3. O que o usuário precisa fazer no Fedora (WSL)

```bash
# 1. Instalar o gcloud CLI
sudo tee /etc/yum.repos.d/google-cloud-sdk.repo << 'EOM'
[google-cloud-cli]
name=Google Cloud CLI
baseurl=https://packages.cloud.google.com/yum/repos/cloud-sdk-el9-x86_64
enabled=1
gpgcheck=1
repo_gpgcheck=0
gpgkey=https://packages.cloud.google.com/yum/doc/rpm-package-key.gpg
EOM
sudo dnf install -y libxcrypt-compat google-cloud-cli
gcloud --version

# 2. Login e projeto
gcloud init
gcloud auth application-default login
gcloud services enable bigquery.googleapis.com

# 3. Bibliotecas Python
cd ~/Desktop/"PS Impacta - Tudo"/"Coleta bronze"
python3 -m venv .venv && source .venv/bin/activate
pip install google-cloud-bigquery pandas pyarrow db-dtypes tqdm

# 4. Teste rápido
python -c "from google.cloud import bigquery as b; print(list(b.Client().query('SELECT COUNT(*) FROM \`basedosdados.br_bd_diretorios_brasil.municipio\` WHERE amazonia_legal = 1').result())[0][0])"
# Resultado esperado: número em torno de 772 (municípios da Amazônia Legal)
```

**Atenção:** não cole o arquivo `application_default_credentials.json` em nenhum lugar compartilhado. Ele fica só na sua máquina. Me envie só o **ID do projeto** quando terminar.

---

## 4. Código do coletor híbrido (esqueleto)

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Coletor híbrido: BigQuery (Base dos Dados) com fallback para fontes originais.
Uso:
    python3 baixar_bronze_hibrido.py           # menu com grupos
    python3 baixar_bronze_hibrido.py --tudo     # tudo sem menu
    python3 baixar_bronze_hibrido.py --grupo sicor --grupo prodes
"""

import os
import sys
from pathlib import Path

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None

try:
    from google.cloud import bigquery
    BQ_DISPONIVEL = True
except ImportError:
    BQ_DISPONIVEL = False

GRUPOS = {
    "sicor": {
        "descricao": "Sicor (operacoes 2013-2023)",
        "tabela_bq": "basedosdados.br_bcb_sicor",
        "coluna_ano": "ano_emissao",
        "ano_inicial": 2013,
        "ano_final": 2023,
        "fonte_url": "https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro",
    },
    "prodes": {
        "descricao": "Prodes (desmatamento por município-bioma)",
        "tabela_bq": "basedosdados.br_inpe_prodes.municipio_bioma",
        "coluna_ano": "ano",
        "ano_inicial": 2013,
        "ano_final": 2023,
        "fonte_url": "https://terrabrasilis.dpi.inpe.br/",
    },
    "ibge": {
        "descricao": "IBGE (municipios e Amazonia Legal)",
        "tabela_bq": "basedosdados.br_bd_diretorios_brasil.municipio",
        "coluna_ano": None,
        "fonte_url": "https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/amazonia_legal/2024/",
    },
    "estban": {
        "descricao": "Estban (saldos bancarios municipais)",
        "tabela_bq": "basedosdados.br_bcb_estban.municipio",
        "coluna_ano": "ano",
        "ano_inicial": 2013,
        "ano_final": 2023,
        "fonte_url": "https://www.bcb.gov.br/estatisticas/estatisticabancariamunicipios",
    },
}

def tem_credencial_gcp():
    return BQ_DISPONIVEL and bool(os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))

def consulta_bigquery(tabela, coluna_ano, ano_inicial, ano_final, limite_gb=1.0):
    """Executa consulta no BigQuery com dry run. Retorna DataFrame ou levanta excecao."""
    client = bigquery.Client()
    if coluna_ano:
        sql = f"SELECT * FROM `{tabela}` WHERE {coluna_ano} BETWEEN {ano_inicial} AND {ano_final}"
    else:
        sql = f"SELECT * FROM `{tabela}`"
    job = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True))
    gb = job.total_bytes_processed / (1024**3)
    if gb > limite_gb:
        raise RuntimeError(f"Consulta leria {gb:.2f} GB, acima do limite de {limite_gb} GB")
    return client.query(sql).result().to_dataframe()

def baixa_fonte_original(fonte_url, destino):
    """Fallback: baixa via HTTP (caminho ja existente no baixar_bronze.py)."""
    # Aqui entra a logica httpx -> scrapy -> playwright -> urllib ja implementada
    raise NotImplementedError("Implementar a logica de download HTTP existente")

def processar_grupo(nome, destino):
    g = GRUPOS[nome]
    if tem_credencial_gcp():
        try:
            df = consulta_bigquery(
                g["tabela_bq"], g.get("coluna_ano"),
                g.get("ano_inicial"), g.get("ano_final")
            )
            df.to_parquet(destino / f"{nome}.parquet", index=False)
            print(f"[OK] {nome} via BigQuery: {len(df)} linhas")
            return
        except Exception as e:
            print(f"[FALHA BIGQUERY] {nome}: {e}. Voltando para fonte original.")
    baixa_fonte_original(g["fonte_url"], destino)

def main():
    destino = Path(os.getenv("DESTINO", "./dados/bronze"))
    destino.mkdir(parents=True, exist_ok=True)
    for nome in GRUPOS:
        processar_grupo(nome, destino)

if __name__ == "__main__":
    main()
```

---

## 5. Recomendação para o case

**Use o híbrido.** Mostra capacidade em ambas as opções do enunciado:
- **GCP/BigQuery:** prova que sabe configurar credencial, projetar consultas filtradas por ano e controlar gasto (dry run).
- **Fontes originais:** prova que consegue rodar do zero sem conta externa, com SHA-256 e reprodutibilidade total.

O avaliador escolhe qual caminho revisar; o código tem os dois. Documentar a escolha no README e no `USO_DE_IA.md` é o que o enunciado pede ("o que se avalia é a documentação das escolhas").

---

## Links conferidos (verificados pelo ml engineer)
- Base dos Dados Sicor: https://basedosdados.org/dataset/544c9d22-97b7-479a-8eca-94762840b465
- Prodes TerraBrasilis: https://terrabrasilis.dpi.inpe.br/
- IBGE Municípios Amazônia Legal: https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/amazonia_legal/2024/
- Sicor portal BCB: https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro

---

## Itens não verificados
- Credencial do GCP não está instalada nesta máquina; não foi possível testar o caminho BigQuery de verdade.
- O `baixar_bronze_hibrido.py` acima é um esqueleto; a lógica de download HTTP existente precisa ser copiada do `baixar_bronze.py` atual.
- Não testei o download real dos arquivos grandes (Sicor, Proagro) com o novo script.
