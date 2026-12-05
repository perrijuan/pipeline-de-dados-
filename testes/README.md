# Testes (pytest) da inserção, bronze, prata e ouro

Os testes de bronze, prata e ouro leem as **camadas reais** geradas no seu computador (`data/insercao`, `data/bronze`, `data/prata`, `data/ouro`).
Não há dado inventado no repositório. Se uma camada ainda não foi gerada, o teste dela é **pulado** e a mensagem diz qual comando rodar.

```bash
make test                                    # tudo: python -m pytest -q testes/  (25 testes, ~2 min 30 s com as camadas geradas)
python -m pytest -q testes/test_ouro.py      # só a ouro
python -m pytest -q testes/ -k idempotente   # só "rodar de novo dá o mesmo"
```

Para gerar as camadas antes: `make insercao bronze prata ouro`. Outra pasta de dados: `PS_IMPACTA_INSERCAO`, `PS_IMPACTA_DELTA`, `PS_IMPACTA_PRATA`, `PS_IMPACTA_OURO`.

| Arquivo | Usa | O que prova |
|---|---|---|
| `test_insercao.py` | nada (rede simulada) | GCP falha -> cai no site oficial; não baixa de novo; não deixa arquivo pela metade |
| `test_bronze.py` | `data/insercao` | cópia fiel (mesmas linhas), versão e lote registrados, rodar de novo não cria versão, versão antiga legível |
| `test_prata.py` | `data/bronze`, `data/prata` | contrato (chave única, nulos, tipos), nada some (bronze = prata + quarentena, em linhas e em R$), domínios do crédito (UF, ano, CNPJ, município, valor), motivos da quarentena, marcas do Proagro e da situação do município, Prodes por bioma, idempotência (roda a prata duas vezes) |
| `test_ouro.py` | `data/prata`, `data/ouro` | contrato das 11 saídas, 5 definições, universo fecha com a prata, cada real em um só estado, percentuais de 0 a 100, sensibilidade monotônica, IPCA completo, idempotência (roda a ouro duas vezes), Iceberg (grava as 11 tabelas, lê de volta igual, 2ª rodada sem snapshot novo, chave e doc das colunas gravados) |

`conftest.py` põe o código das camadas no caminho e entrega as camadas reais (`bronze_real`, `prata_real`, `ouro_real`).

**Dados de exemplo.** Uma suíte extra com dados inventados (57 testes, roda sem dados reais) pode ficar em `testes/sinteticos/`.
Essa pasta está no `.gitignore`: existe só no computador de quem a criou e nunca vai para o GitHub.

A bronze pula quando a pasta de inserção está ausente ou vazia. Se já houver arquivos, uma entrada esperada que estiver faltando é apontada como coleta incompleta.
