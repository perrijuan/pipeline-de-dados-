# 05 · Dicionário de colunas e chaves (o essencial)

Fonte: esquemas lidos dos Parquet locais (Base dos Dados) e dos arquivos originais em 03/12/2026. Revise antes de publicar; o dicionário oficial é o do Banco Central / Base dos Dados.

## Sicor · operação (`bigquery/sicor/operacao/AAAA.parquet`)
| Coluna | Tipo | Significado | Uso/Cuidado |
|--------|------|-------------|-------------|
| `ano_emissao`, `mes_emissao`, `data_emissao` | int/date | quando o crédito foi contratado | base do “ano t” |
| `sigla_uf` | texto | UF da operação | as 9 UFs da Amazônia Legal |
| `id_referencia_bacen` | texto | identifica o contrato | `count(DISTINCT)` = contratos |
| `numero_ordem` | texto | parcela dentro do contrato | chave com a anterior |
| `valor_parcela_credito` | double | valor da parcela (R$ **nominais**) | métrica principal |
| `id_categoria_emitente` | texto | porte: `2222` pequeno, `3333` médio, `4444` grande; `7777/8888` repasses a cooperativas | liga a `CategoriaEmitente.csv` |
| `id_empreendimento` | texto | liga à finalidade (Custeio, Investimento, Comercialização, Industrialização) | tabela `Empreendimento.csv` |
| `id_instrumento_credito` | texto | tipo de cédula; **`99` = Termo de Adesão ao Proagro** (excluir) | sem zero à esquerda no Parquet |
| `id_fonte_recurso`, `id_programa` | texto | origem do recurso e programa (Pronaf etc.) | recortes opcionais |
| `id_tipo_seguro` | texto | Proagro Tradicional (1) / Mais (2) [relato] | opcional |
| `cnpj_basico_instituicao_financeira` | texto (8 díg.) | instituição | liga a `SICOR_LISTA_IFS.csv` (segmento) |

## Sicor · complemento de recurso público (`.../recurso_publico_complemento_operacao`)
| Coluna | Significado |
|--------|-------------|
| `ano_emissao`, `id_referencia_bacen`, `numero_ordem` | chave para ligar à operação |
| `id_municipio` | município do empreendimento (7 dígitos IBGE) — **única fonte de município** |

## Prodes (`bigquery/prodes/municipio_bioma.parquet`)
| Coluna | Significado |
|--------|-------------|
| `ano`, `id_municipio`, `bioma` | chave (2010–2023 no recorte coletado) |
| `desmatado` | área desmatada **acumulada** (km²) |
| `area_total`, `vegetacao_natural`, `nao_vegetacao_natural`, `hidrografia` | contexto da área (km²) |
Arquivo original do INPE (`prodes_municipal.txt`): `CodIbge`, `Bioma`, `Desmatamento2000`, `incremento2001…2023`, `Floresta2023`, etc.

## IBGE (`bigquery/ibge/municipio.parquet`)
`id_municipio` (7 dígitos), `nome`, `sigla_uf`, `amazonia_legal` (1 = faz parte), `centroide` (para o mapa), entre outras.

## Tabelas de apoio do Sicor (`original/sicor/*.csv`, `;`, latin-1, cabeçalho com `#`)
| Arquivo | Chave | Traz |
|---------|-------|------|
| `Empreendimento.csv` | `#CODIGO` | `FINALIDADE`, `ATIVIDADE`, `PRODUTO` |
| `CategoriaEmitente.csv` | `#CODIGO` | `DESCRICAO` (porte), limites |
| `SICOR_LISTA_IFS.csv` | `#CNPJ_IF` | `NOME_IF`, `SEGMENTO_IF` (banco público/privado, cooperativa…) |
| `InstrumentoCredito.csv`, `Programa.csv`, `FonteRecursos.csv` | `#CODIGO` | descrições |

## Colunas derivadas da base gold (sugestão)
`ano`, `id_municipio`, `finalidade`, `porte`, `segmento_if`, `valor_nominal`, `n_contratos`, `inc_prodes_km2` (ano−1), `inc_prodes_3a_km2`, `classificavel` (bool), `exposto_1a`, `exposto_3a`, `limiar_km2`.

Mapa dos nomes originais do BCB → Base dos Dados (útil na reconciliação): `REF_BACEN → id_referencia_bacen`, `NU_ORDEM → numero_ordem`, `CNPJ_IF → cnpj_basico_instituicao_financeira`, `DT_EMISSAO → data_emissao`, `CD_INST_CREDITO → id_instrumento_credito`, `CD_CATEG_EMITENTE → id_categoria_emitente`, `CD_ESTADO → sigla_uf`, `CD_EMPREENDIMENTO → id_empreendimento`, `VL_PARC_CREDITO → valor_parcela_credito`.
