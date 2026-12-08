# Notebooks por conjunto de dados

Cada notebook lê **um único arquivo** da bronze, sem juntar com nenhum outro, para estudar o **grão** (o que uma linha representa), as chaves, os nulos e o quanto uma junção multiplicaria as linhas. O objetivo é decidir como cada tabela entra na camada prata. DuckDB + Polars, sem pandas. Execuções gravadas.

| Notebook | Arquivo | Grão confirmado | Junção com a parcela |
|---|---|---|---|
| `01_sicor_saldos` | `SICOR_SALDOS_2023.gz` (1 de 13) | parcela × ano-base × mês | escolher um mês antes |
| `02_sicor_glebas` | `SICOR_GLEBAS_WKT_2013..2023.gz` | parcela × índice da gleba | agregar antes |
| `03_sicor_liberacao_recursos` | `SICOR_LIBERACAO_RECURSOS.gz` | parcela × data | agregar antes |
| `04_sicor_mutuarios` | `SICOR_MUTUARIOS.gz` | operação × documento | ligação por operação |
| `05_sicor_propriedades` | `SICOR_PROPRIEDADES.gz` | parcela × documento × SNCR × CIB × CAR | agregar antes |
| `06_sicor_desclassificacao` | `SICOR_DESCLASSIFICACAO.gz` | parcela × data × motivo × tipo | agregar por parcela |
| `07_sicor_cooperados` | `SICOR_LISTA_COOPERADOS.gz` | parcela × documento (252 linhas por parcela) | nunca somar valor |
| `08_proagro_parcelas` | `SICOR_PARCELAS_PROAGRO.gz` | sem chave única | agregar antes |
| `09_proagro_cop_basico` | `SICOR_COP_BASICO.gz` | sem chave única | DISTINCT + regra |
| `10_proagro_rcp_basico` | `SICOR_RCP_BASICO.gz` | parcela | 1 para 1 |
| `11_proagro_sumula_julgamento` | `SICOR_SUMULA_JULGAMENTO.gz` | parcela | 1 para 1 |
| `12_proagro_complemento_cop` | `SICOR_COMPLEMENTO_COP.gz` | sem chave única | DISTINCT + regra |
| `13_proagro_complemento_rcp` | `SICOR_COMPLEMENTO_RCP.gz` | parcela | 1 para 1 |
| `14_proagro_glebas` | `SICOR_RCP_GLEBAS_*.gz` | parcela × índice da gleba | agregar antes |

Proagro (08–14) é recorte opcional do case. Cada notebook termina com a seção **Conclusão e efeito na prata**.

Operação, complemento, Prodes, IBGE e tabelas de apoio do BCB não estão aqui; a análise de grão delas está em `prata/granularidade/` na branch `data-etl-elt`.

## Como ler um notebook
1 configuração · 2 leitura (linhas rejeitadas e cabeçalho) · 3 amostra e perfil de nulos · 4 chaves candidatas · 5 linhas por parcela (multiplicador de junção) · 6 o que varia dentro da parcela · 7 domínios, datas e valores · 8 checagens específicas · conclusão.

## Ambiente
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m ipykernel install --user --name ps-impacta --display-name 'Python (PS Impacta)'
```
Defina `PS_IMPACTA_BRONZE` com o caminho de `.../Coleta bronze/datalake/bronze` (fora do Git). Sem a variável, o caminho padrão é o do Fedora do projeto. Os maiores (01, 02, 05, 14) levam de 1 a 4 minutos, com o limite de memória do DuckDB em 7 GB (`/tmp/duck_grao` recebe o excedente).

## Privacidade
CPF/CNPJ aparecem mascarados (`***`) e nunca são impressos; só contagens e tamanhos. Nenhuma geometria é gravada. Nenhum microdado no repositório.

## Limites
Cada notebook lê um arquivo (saldos: 1 de 13). Significados de campo não confirmados na documentação estão marcados nas conclusões. A conciliação com a MDCR é feita na ouro, em `etl/ouro/conciliar.py`. Valores nominais; leitura descritiva.
