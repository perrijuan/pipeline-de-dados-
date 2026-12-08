# Camada prata

Recebe a bronze Delta como chegou e entrega tabelas tipadas, com nomes padronizados, **uma linha por chave** e **nenhuma linha apagada em silêncio**. Regra do case (universo final, exposição, limiar, deflação, junção crédito × Prodes) fica para a ouro.

```bash
python etl/prata/prata.py                # sai com código 1 se alguma checagem falhar; grão quebrado para a carga
python etl/prata/prata.py --dicionario   # imprime o dicionário de dados (gerado do contrato)
pytest testes/test_prata.py            # confere a prata real (contrato, nada some, domínios, idempotência); pula se data/prata não existir
```
Entrada `PS_IMPACTA_DELTA` (padrão `data/bronze`), saída `PS_IMPACTA_PRATA` (padrão `data/prata`). Uma barra `tqdm` pelas 9 tabelas mostra o tempo; as linhas `[PASS]`/`[INFO]` saem acima dela. A camada seguinte, a [ouro](ouro.md), lê só estes Parquets.

## Como está organizado (`prata.py`)
- **Contrato** (`TABELAS`): para cada tabela, o SQL, a chave (grão) e cada coluna com tipo, política de nulos (`nunca`, teto em fração ou `esperado`) e regra. O mesmo contrato gera o dicionário abaixo.
- **Macros DuckDB**: `txt` (espaços limpos, vazio vira NULL), `cod` (zeros à esquerda, nunca corta), `norm` (minúsculas sem acento), `dt` (data com formato explícito), `dia` (ano antes de 1900 vira NULL).
- **Views da bronze**: cabeçalhos em snake_case (`#CODIGO` vira `codigo`) e `_lote` da carga. Toda tabela leva `_arquivo` e `_lote` (linhagem).
- **Junção**: a única é de enriquecimento 1 para 1 (município do complemento na parcela). Se uma parcela tiver dois municípios, a carga para.

## Tabelas
| Tabela | Grão (chave) | O que muda em relação à bronze |
|---|---|---|
| `municipio` | `id_municipio` | todas as cidades das 9 UFs, com `eh_amazonia_legal` em vez de filtrar |
| `desmatamento_bioma` | `id_municipio`, `bioma`, `ano_prodes` | incremento calculado dentro de cada bioma |
| `desmatamento` | `id_municipio`, `ano_prodes` | soma dos incrementos por bioma (não diferença da soma) e `biomas_sem_incremento` |
| `empreendimento`, `categoria_emitente`, `instituicao`, `fonte_recurso`, `programa` | código | dimensões do BCB; `porte` e `tipo_instituicao` categorizados a partir dos valores medidos |
| `credito` | `id_referencia_bacen`, `numero_ordem`, `ano_emissao` | 1 linha por parcela, 2013–2023; Proagro (instrumento 99) é **marcado**, não filtrado; `situacao_municipio`; `ano_prodes_emissao` |

## Quarentena: nada some
Linha que quebra regra dura vai para `data/prata/_quarentena/<tabela>.parquet`, com `motivo` e a linha inteira em JSON. A conta fecha: **linhas (e valor) da bronze no período = prata + quarentena**.

| Regra | Ação |
|---|---|
| chave nula | quarentena |
| valor nulo ou negativo | quarentena |
| UF fora das 9 | quarentena |
| CNPJ sem 8 dígitos ou município sem 7 | quarentena |
| ano fora de 2013–2023 | filtro, contado no relatório |
| plantio ou colheita antes de 1900 | vira NULL, contado |
| código sem descrição na dimensão | mantém, contado |
| incremento do Prodes negativo | mantém, contado |
| dois municípios para a mesma parcela | **para a carga** |
| chave repetida na prata | **para a carga** |

## Checagens (`check.py`)
Chave única; nulos pelo contrato; colunas e tipos iguais ao contrato; reconciliação de linhas em toda tabela e de valor no crédito; domínios (`sigla_uf` nas 9 UFs, `id_municipio` com 7 dígitos, `cnpj_basico_if` com 8). Idempotência: cada arquivo é sobrescrito e ordenado, sem `current_timestamp`; o teste roda duas vezes e compara tabelas **e quarentena**.

## Pré-requisitos na inserção
Complemento e IBGE de todas as cidades das 9 UFs (não só da Amazônia Legal), Prodes desde 2009 e as tabelas `FonteRecursos.csv` e `Programa.csv`. Com o complemento antigo (só Amazônia Legal), `fora_amazonia_legal` não aparece: parcelas fora viram `sem_complemento`.

## Dicionário de dados
| Tabela | Coluna | Tipo | Nulos | Regra |
|---|---|---|---|---|
| `municipio` | `id_municipio` (chave) | VARCHAR | nunca | IBGE, 7 dígitos |
| `municipio` | `nome_municipio` | VARCHAR | nunca | txt |
| `municipio` | `nome_municipio_norm` | VARCHAR | nunca | minúsculas sem acento, para juntar por nome |
| `municipio` | `sigla_uf` | VARCHAR | nunca | só as 9 UFs |
| `municipio` | `id_municipio_bcb` | VARCHAR | esperado | código do BCB, para cruzar com MDCR e Estban |
| `municipio` | `eh_amazonia_legal` | BOOLEAN | nunca | marcação; a prata não filtra |
| `municipio` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `municipio` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
| `desmatamento_bioma` | `id_municipio` (chave) | VARCHAR | nunca | 7 dígitos |
| `desmatamento_bioma` | `bioma` (chave) | VARCHAR | nunca | txt |
| `desmatamento_bioma` | `ano_prodes` (chave) | SMALLINT | nunca | ano Prodes (agosto a julho) |
| `desmatamento_bioma` | `area_total_km2` | DECIMAL(12,4) | esperado | área do município no bioma |
| `desmatamento_bioma` | `desmatado_acumulado_km2` | DECIMAL(12,4) | nunca | acumulado até o ano |
| `desmatamento_bioma` | `incremento_km2` | DECIMAL(12,4) | esperado | acumulado menos o do ano anterior, no mesmo bioma; NULL no 1º ano |
| `desmatamento_bioma` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `desmatamento_bioma` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
| `desmatamento` | `id_municipio` (chave) | VARCHAR | nunca | 7 dígitos |
| `desmatamento` | `ano_prodes` (chave) | SMALLINT | nunca | ano Prodes |
| `desmatamento` | `area_total_km2` | DECIMAL(14,4) | esperado | soma dos biomas |
| `desmatamento` | `desmatado_acumulado_km2` | DECIMAL(14,4) | nunca | soma dos biomas |
| `desmatamento` | `incremento_km2` | DECIMAL(14,4) | esperado | soma dos incrementos por bioma, não diferença da soma |
| `desmatamento` | `biomas_sem_incremento` | INTEGER | nunca | biomas sem ano anterior naquele ano |
| `desmatamento` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `desmatamento` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
| `empreendimento` | `id_empreendimento` (chave) | VARCHAR | nunca | #CODIGO |
| `empreendimento` | `finalidade` | VARCHAR | esperado | txt |
| `empreendimento` | `atividade` | VARCHAR | esperado | txt |
| `empreendimento` | `modalidade` | VARCHAR | esperado | txt |
| `empreendimento` | `produto` | VARCHAR | esperado | txt |
| `empreendimento` | `data_inicio` | DATE | esperado | dd/mm/aaaa |
| `empreendimento` | `data_fim` | DATE | esperado | dd/mm/aaaa; 31/12/2099 (em vigor) vira NULL |
| `empreendimento` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `empreendimento` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
| `categoria_emitente` | `id_categoria_emitente` (chave) | VARCHAR | nunca | #CODIGO |
| `categoria_emitente` | `descricao` | VARCHAR | nunca | txt |
| `categoria_emitente` | `porte` | VARCHAR | nunca | pequeno, medio, grande ou outro (repasse a cooperativa, todas as categorias) |
| `categoria_emitente` | `data_inicio` | DATE | esperado | dd/mm/aaaa |
| `categoria_emitente` | `data_fim` | DATE | esperado | dd/mm/aaaa; 31/12/2099 (em vigor) vira NULL |
| `categoria_emitente` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `categoria_emitente` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
| `instituicao` | `cnpj_basico_if` (chave) | VARCHAR | nunca | 8 dígitos |
| `instituicao` | `nome_if` | VARCHAR | nunca | txt |
| `instituicao` | `segmento_if` | VARCHAR | esperado | como veio do BCB |
| `instituicao` | `tipo_instituicao` | VARCHAR | nunca | categoria a partir do segmento |
| `instituicao` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `instituicao` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
| `fonte_recurso` | `id_fonte_recurso` (chave) | VARCHAR | nunca | 4 dígitos |
| `fonte_recurso` | `descricao` | VARCHAR | nunca | txt |
| `fonte_recurso` | `data_inicio` | DATE | esperado | dd/mm/aaaa |
| `fonte_recurso` | `data_fim` | DATE | esperado | dd/mm/aaaa; 31/12/2099 (em vigor) vira NULL |
| `fonte_recurso` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `fonte_recurso` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
| `programa` | `id_programa` (chave) | VARCHAR | nunca | 4 dígitos |
| `programa` | `descricao` | VARCHAR | nunca | txt |
| `programa` | `financiamento` | VARCHAR | esperado | txt |
| `programa` | `data_inicio` | DATE | esperado | dd/mm/aaaa |
| `programa` | `data_fim` | DATE | esperado | dd/mm/aaaa; 31/12/2099 (em vigor) vira NULL |
| `programa` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `programa` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
| `credito` | `id_referencia_bacen` (chave) | VARCHAR | nunca | txt; com numero_ordem e ano_emissao forma a chave |
| `credito` | `numero_ordem` (chave) | VARCHAR | nunca | txt |
| `credito` | `ano_emissao` (chave) | SMALLINT | nunca | 2013 a 2023 |
| `credito` | `mes_emissao` | TINYINT | nunca | 1 a 12 |
| `credito` | `data_emissao` | DATE | nunca | como veio |
| `credito` | `ano_prodes_emissao` | INTEGER | nunca | ano + 1 se o mês é agosto ou depois |
| `credito` | `sigla_uf` | VARCHAR | nunca | maiúsculas; fora das 9 UFs vai para a quarentena |
| `credito` | `id_municipio` | VARCHAR | até 40% | do complemento, 7 dígitos; um por parcela (teto inicial de nulos: 40%) |
| `credito` | `situacao_municipio` | VARCHAR | nunca | amazonia_legal, fora_amazonia_legal ou sem_complemento |
| `credito` | `id_empreendimento` | VARCHAR | até 1% | finalidade; descrição em empreendimento |
| `credito` | `id_categoria_emitente` | VARCHAR | até 1% | porte; descrição em categoria_emitente |
| `credito` | `id_programa` | VARCHAR | até 5% | 4 dígitos; descrição em programa |
| `credito` | `id_fonte_recurso` | VARCHAR | até 1% | 4 dígitos; descrição em fonte_recurso |
| `credito` | `id_tipo_seguro` | VARCHAR | esperado | txt; vazio vira NULL |
| `credito` | `id_instrumento_credito` | VARCHAR | nunca | 2 dígitos |
| `credito` | `eh_termo_adesao_proagro` | BOOLEAN | nunca | instrumento 99; a ouro filtra |
| `credito` | `cnpj_basico_if` | VARCHAR | nunca | 8 dígitos; descrição em instituicao |
| `credito` | `valor_parcela_brl` | DECIMAL(18,2) | nunca | nulo ou negativo vai para a quarentena |
| `credito` | `data_inicio_plantio` | DATE | esperado | ano antes de 1900 vira NULL |
| `credito` | `data_fim_colheita` | DATE | esperado | idem |
| `credito` | `_arquivo` | VARCHAR | nunca | arquivo da inserção |
| `credito` | `_lote` | VARCHAR | nunca | lote da carga na bronze |
