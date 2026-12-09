> Documentação da pasta [`testes/`](https://github.com/perrijuan/ps-impacta-trilha-engenharia/tree/data-etl-elt/testes) da branch `data-etl-elt`. Atualizado em 04/12/2026.

# Testes do pipeline (pytest)

Todos os testes ficam em `testes/`, um arquivo por camada, e rodam com pytest. Os de bronze, prata e ouro leem as **camadas reais** geradas no computador (`data/insercao`, `data/bronze`, `data/prata`, `data/ouro`): **não há dado inventado no GitHub**. Se uma camada ainda não existe, o teste dela é pulado e a mensagem diz o comando para gerá-la (`make insercao`, `make bronze`, `make prata` ou `make ouro`).

```bash
make test                                         # tudo (~2 min 30 s com as camadas geradas)
.venv/bin/python -m pytest -q testes/test_ouro.py # uma camada só
.venv/bin/python -m pytest -q testes/ -k idempotente
```

Resultado de referência (05/12/2026, no Fedora, com as camadas reais, commit 4c2cb79): 25 testes, todos passando, em ~2 min 30 s. O teste do Iceberg precisa do `pyiceberg` do `requirements.txt`.

| Arquivo | Camada | Usa | O que garante |
|---|---|---|---|
| `test_insercao.py` | inserção | nada (rede simulada) | GCP falha → cai no site oficial; não baixa de novo o que já existe; nunca deixa arquivo pela metade |
| `test_bronze.py` | bronze (Delta) | `data/insercao` | cópia fiel (mesmas linhas da inserção); guarda o arquivo de origem; idempotente (mesma origem não cria versão); versão e lote registrados, versão antiga legível (time travel) |
| `test_prata.py` | prata (Parquet) | `data/bronze`, `data/prata` | contrato (chave única, nulos, tipos) conferido no que está em disco; nada some (bronze = prata + quarentena, em linhas e em R$); domínios do crédito (UF das 9, 2013-2023, CNPJ de 8 e município de 7 dígitos, valor ≥ 0); quarentena só com motivos conhecidos; Proagro e situação do município são marcas, não filtros; município só das 9 UFs; desmatamento do município = soma dos biomas; idempotente (roda a prata duas vezes) |
| `test_ouro.py` | ouro (Parquet) | `data/prata`, `data/ouro` | 11 saídas e 4 CSV; chave única e nulos pelo contrato; 5 definições de exposição; universo fecha com a prata (Amazônia Legal, 2013-2023, sem Proagro); cada real cai em um só estado (exposto, não exposto, sem dado, fora do bioma); percentuais de 0 a 100; sensibilidade só diminui quando o limiar sobe; IPCA de jan/2013 a jul/2024; idempotente (roda a ouro duas vezes); **Iceberg:** grava todas as saídas num catálogo temporário, lê de volta igual ao Parquet, a 2ª rodada não cria snapshot, chave e doc das colunas gravadas |

## Como funciona
- **`conftest.py`:** põe as pastas das camadas no `sys.path` e entrega as camadas reais (`bronze_real`, `prata_real`, `ouro_real`). Outra pasta de dados: `PS_IMPACTA_INSERCAO`, `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA`, `PS_IMPACTA_OURO`.
- **Invariantes, não números copiados:** os testes conferem somas que fecham e limites. Se os dados mudam, o teste continua valendo, e se uma regra quebra ele reprova.
- **Idempotência:** roda a camada duas vezes e compara `count(*)` e `sum(hash(linha))` de cada arquivo. Na bronze, compara a versão Delta de cada tabela.
- **Mesmas checagens do pipeline:** o contrato usa `etl/prata/check.py` e `ouro.checar_saida`, as mesmas funções que a prata e a ouro rodam ao gravar.

## Dados de exemplo ficam fora do GitHub
Uma suíte extra com dados inventados (57 testes, roda sem dados reais e em ~20 s) pode ficar em `testes/sinteticos/`. Essa pasta está no `.gitignore`: existe só no computador de quem a criou e nunca vai para o GitHub. Para o GitHub e a documentação, valem só os testes sobre as camadas reais.

## O que os testes não cobrem
- Sem as camadas geradas, os testes de bronze, prata e ouro são pulados: num clone limpo (ou no CI) só a inserção roda.
- O download real do GCP e do site oficial (a inserção é testada com funções falsas).
- Cada camada continua rodando as próprias checagens ao final (`[PASS]`/`[FALHA]`, código de saída 1 se falhar) e `make conferir-ouro` roda as seis checagens do case.
