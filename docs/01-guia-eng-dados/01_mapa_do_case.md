# 01 · Mapa do case

## A pergunta (descritiva)
> Qual parcela do crédito rural contratado na Amazônia Legal entre 2013 e 2023 foi para municípios com desmatamento recente, e como isso varia por **finalidade**, **porte** do produtor e **tipo de instituição**?

Não pede efeito causal. Pede: base município–ano reprodutível, universo justificado, **duas definições** de exposição, comparação com a CPI (36%) e interpretação cautelosa.

## Os 6 requisitos × o que de engenharia de dados cada um exige
| # | Requisito do case | Conceito de eng. de dados | Onde estudar |
|---|-------------------|---------------------------|--------------|
| 1 | Base município–ano, do bruto ao final, **por código** | Pipeline reprodutível, camadas, idempotência | `02` módulos 1, 3, 7 |
| 2 | Delimitar e justificar o universo de crédito | Perfilamento, regras de negócio, auditoria de perdas | `02` módulo 5; `03` itens 1–3 |
| 3 | Definir exposição + 1 alternativa | Parametrização, análise de sensibilidade | consultas 6 e 7 do Apêndice F |
| 4 | Parcela exposta: tempo, finalidade, porte, instituição | Joins com tabelas de apoio, agregação | `02` módulo 4 |
| 5 | Comparar com a CPI (36%) | Documentar diferenças de universo/unidade/período | `03` item 12 |
| 6 | Interpretar com cautela | Limites de inferência (falácia ecológica) | `03` itens 10–12 |

## Fontes e o que cada uma entrega
| Base | Origem | Granularidade | Chave principal | Papel |
|------|--------|---------------|-----------------|-------|
| Sicor operação | BCB (`.gz` mensal por ano) ou Base dos Dados `br_bcb_sicor.operacao` | parcela de crédito | (`id_referencia_bacen`, `numero_ordem`, `ano_emissao`) | valor, finalidade, porte, instituição, UF |
| Sicor complemento (recurso público) | idem `recurso_publico_complemento_operacao` | operação | mesma chave | **município** (só recursos públicos) |
| Prodes município–bioma | INPE/TerraBrasilis ou `br_inpe_prodes.municipio_bioma` | município × bioma × ano | `id_municipio`, `bioma`, `ano` | desmatamento anual |
| Municípios IBGE | `br_bd_diretorios_brasil.municipio` | município | `id_municipio` (7 dígitos) | lista da Amazônia Legal (`amazonia_legal = 1`) |
| MDCR (BCB) | portal de dados abertos | município (agregado) | — | **conferência de totais** (pendente) |
| Estban (BCB) | BCB / `br_bcb_estban` | banco × município × mês | — | saldos; apoio opcional |

## Desenho em camadas (o que já existe no projeto)
```
bronze/original   arquivos como baixados (gz, csv, txt, zip) + _manifesto.csv (origem, bytes, sha256)
bronze/bigquery   Parquet da Base dos Dados (um arquivo por ano, só nove UFs)
silver            tabelas limpas, tipos corretos, chaves padronizadas (zero à esquerda, UF, ano)
gold              base município–ano final (crédito por finalidade/porte/instituição + incremento Prodes + flag de exposição)
```
Regra de ouro: **camada acima nunca altera a de baixo**; qualquer número do painel deve ser rastreável até o arquivo bruto (hash no manifesto).

## Granularidade alvo (gold)
Uma linha por `(ano, id_municipio, finalidade, porte, tipo_instituição)` com `valor`, `n_contratos`, `incremento_prodes_km2`, `inc_3_anos_km2` e `classificavel`. Daí saem o painel (trilha engenharia) e todas as tabelas do relatório.
