> Documentação da pasta [`testes/`](https://github.com/perrijuan/pipeline-de-dados-/tree/data-etl-elt/testes) da branch `data-etl-elt`. Atualizado em 04/12/2026.

# Testes do pipeline (pytest)

Todos os testes ficam em `testes/`, um arquivo por camada. Usam dados sintéticos pequenos: não precisam de dados reais, GCP nem rede, e rodam em ~10 s. Resultado atual: **18 passed**.

```bash
make test                                            # tudo
.venv/bin/python -m pytest -q testes/test_bronze.py  # uma camada só
```

| Arquivo | Camada | Testes | O que garante |
|---|---|---|---|
| `test_insercao.py` | inserção | 3 | GCP falha → cai no site oficial; não baixa de novo o que já existe; nunca deixa arquivo pela metade |
| `test_bronze.py` | bronze (Delta) | 4 | cópia fiel da inserção (mesmas linhas); guarda o arquivo de origem; idempotente (mesma origem não cria versão); origem mudou → versão nova e a antiga continua legível (time travel) |
| `test_prata.py` | prata (Parquet) | 8 | idempotente; checagens do contrato passam (chave, nulos, tipos, reconciliação de linhas e de valor); nada some (quarentena com motivo); limpeza do crédito; desmatamento por bioma; dimensões; município duplicado para a carga; macros SQL |
| `test_ouro.py` | ouro (Parquet) | 3 | idempotente (mesmas linhas e hash dos valores); chave única e política de nulos passam; um nulo proibido é detectado |

## Como funciona
- **Dados de exemplo:** ficam em `test_prata.py` (`BRONZE`): operações válidas e inválidas de propósito (chave nula, valor negativo, UF fora, CNPJ errado, ano fora do período). A bronze grava esses dados como inserção sintética (Parquet e CSV `;` windows-1252, nos mesmos caminhos da inserção real); a ouro roda sobre a prata gerada deles.
- **Idempotência:** roda a camada duas vezes e compara `count(*)` e `sum(hash(linha))` de cada arquivo. Na bronze, compara a versão Delta de cada tabela.
- **`conftest.py`:** põe as pastas das camadas no `sys.path`, para os testes importarem `bronze`, `prata`, `ouro` e `check`.

## O que os testes não cobrem
- Os dados reais: para eles, cada camada roda as próprias checagens ao final (`[PASS]`/`[FALHA]`, código de saída 1 se falhar) e `make conferir-ouro` roda as seis checagens do case.
- O download real do GCP e do site oficial (a inserção é testada com funções falsas).
