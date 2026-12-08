# Guia das bases: formato e cuidados (conferido em 01/12/2026, atualizado em 04/12/2026)

Amostras reais nesta pasta. Os números das seções 1 a 4 foram medidos em 01/12 nos arquivos originais baixados, exceto onde aparece "a confirmar". A seção **5** traz o que mudou até 03/12: a bronze local, o grão de cada conjunto medido nos notebooks e a camada prata.

## O problema em 1 linha
Somar o crédito rural (Sicor) por município e ano, marcar os municípios com desmatamento recente (Prodes) e calcular a parcela do crédito que foi para eles. Fazer isso para todo o período 2013–2023 e para cada recorte: finalidade, porte e tipo de instituição.

```
Sicor operação (1 linha = 1 operação) ──REF_BACEN+NU_ORDEM──> Sicor complemento (CD_IBGE_MUNICIPIO)
        │ CD_EMPREENDIMENTO ──> Empreendimento.csv (FINALIDADE, ATIVIDADE, PRODUTO)
        │ CNPJ_IF ──> tipo de instituição (tabela de-para, a montar)
        ▼
  crédito município × ano × finalidade × porte × instituição
        │ código IBGE 7 dígitos + ano
        ▼
  Prodes município × bioma (formato largo) → somar biomas → formato longo município × ano
        │ filtrar lista da Amazônia Legal (IBGE, 772 municípios)
        ▼
  base analítica município-ano 2013–2023 → exposição (definição A e B) → painel
```

## 1. Sicor: microdados de operações (BCB)
- Origem: `https://www.bcb.gov.br/htms/sicor/DadosBrutos/SICOR_OPERACAO_BASICA_ESTADO_<ANO>.gz` (um arquivo por ano; 2013 tem 57 MB e 2023 tem 65 MB compactados). Separador `;`, codificação latin1, decimal com ponto.
- Formato: **1 linha = 1 operação**, com 47 colunas. A chave é `#REF_BACEN` + `NU_ORDEM` e não tem duplicidade em 2023. Há 334.599 linhas com NU_ORDEM > 1, que são outras parcelas ou ordens da mesma cédula.
- 2023 tem **2.129.475 operações e R$ 406,6 bi** no Brasil. Os 9 estados da Amazônia Legal, contando o MA inteiro, somam 245.182 operações e **R$ 89,4 bi**. Só o MT tem R$ 46,6 bi, mais da metade.
- Colunas-chave:
  - `VL_PARC_CREDITO`: valor da operação.
  - `DT_EMISSAO`: data de contratação, que define o ano.
  - `CD_ESTADO`: UF. **Este arquivo não tem município.**
  - `CD_EMPREENDIMENTO`: dá a finalidade, a atividade e o produto.
  - `CD_PROGRAMA`: 0001 = Pronaf; 0999 = sem programa, R$ 69,7 bi de 89,4 bi na AML. O código 0050 provavelmente é o Pronamp (a confirmar).
  - `CD_CATEG_EMITENTE`: 2222, 3333 e 4444 provavelmente são pequeno, médio e grande produtor (a confirmar no dicionário do BCB). Esta coluna é o **porte**.
  - `CNPJ_IF`: instituição financeira, base para o recorte por tipo de instituição.
  - `CD_FONTE_RECURSO`: fonte do recurso. A 0430 lidera na AML com R$ 35 bi.
  - `CD_INST_CREDITO`: instrumento de crédito. **Não é** o tipo de instituição.
- **Município**: está em `SICOR_COMPLEMENTO_OPERACAO_BASICA.gz` (454 MB), com as colunas `#REF_BACEN;NU_ORDEM;REF_BACEN_EFETIVO;AGENCIA_IF;CD_IBGE_MUNICIPIO;NUM_CEDULA_IF`. O join com as operações é por REF_BACEN + NU_ORDEM, e o município já vem com o código IBGE de 7 dígitos.
- **Finalidade**: está em `https://www.bcb.gov.br/htms/sicor/Empreendimento.csv`, com 3.319 códigos. As colunas são FINALIDADE (Custeio, Investimento, Comercialização, Industrialização), ATIVIDADE (Agrícola ou Pecuária) e PRODUTO. O arquivo é latin1 e tem vigência (`DATA_INICIO`, `DATA_FIM`).
- Outros arquivos que existem: `SICOR_PROPRIEDADES.gz` (CAR, 502 MB), `SICOR_GLEBAS_WKT.gz` (1,26 GB) e `SICOR_LIBERACAO_RECURSOS.gz`. Só são necessários para o aprofundamento opcional, o cruzamento por gleba.
- A API agregada do BCB (Olinda/SICOR v2) tem tabelas por município e por IF, mas **as tabelas por município e por IF devolveram erro 500 hoje**. Por isso não dá para depender dela.

## 2. Prodes municipal (INPE)
- Origem: `http://www.dpi.inpe.br/prodesdigital/tabelatxt.php?ano=2023&estado=&ordem=MUNICIPIO&type=tabela&output=txt&`, um CSV de 1,3 MB.
- Formato: **largo**, com 1 linha por **município × bioma**. São 6.536 linhas para 5.570 municípios, porque um município que cruza mais de um bioma aparece repetido. As colunas são `CodIbge`, `Estado`, `Bioma`, `AreaKm2`, `Desmatamento2000`, `incremento2001` … `incremento2023`, `Floresta2023`, `NaoFloresta` e `Hidrografia`, todas em km².
- Cuidados:
  1. **Somar os biomas por CodIbge** antes do join; sem isso a base fica com duplicidade.
  2. **Ano Prodes ≠ ano civil**: o incremento de um ano t vai de agosto de t−1 a julho de t (a confirmar na nota técnica do INPE). É preciso documentar o alinhamento com o crédito.
  3. A tabela traz todos os biomas. Na Amazônia Legal, o Cerrado (MT, TO e MA) entra pelo Prodes Cerrado, que tem metodologia e histórico diferentes.
  4. Ordem de grandeza: a soma de `incremento2023` em todo o Brasil e em todos os biomas é 19.551 km².
- Para exposição relativa, `AreaKm2` serve de denominador (desmatamento recente / área do município).

## 3. IBGE: municípios da Amazônia Legal
- São 772 municípios: AC, AM, AP, PA, RO, RR, TO e MT inteiros, mais parte do MA (a oeste de 44° W). A lista oficial fica no geoftp do IBGE (`Mun_Amazonia_Legal_2022.xlsx`), mas **o servidor não respondeu daqui hoje (timeout)**. Em 03/12 a lista deixou de ser pendência: a bronze tem 773 municípios da Amazônia Legal (seção 5).
- Alternativa: a tabela `br_bd_diretorios_brasil.municipio` da Base dos Dados tem a coluna `amazonia_legal`, mas exige BigQuery.
- Chave de junção única: **código IBGE de 7 dígitos** (`CD_IBGE_MUNICIPIO` no Sicor, `CodIbge` no Prodes).

## 4. Tipo de instituição (falta uma fonte)
O Sicor só traz o `CNPJ_IF`. Para classificar em banco público, privado ou cooperativa, é preciso um de-para. As opções são: (a) o segmento por IF da API Olinda/SICOR (`SegmentoIF`), que hoje deu erro 500; (b) o IF.data do BCB; (c) uma classificação manual dos maiores CNPJs, que cobrem quase todo o valor.

## 5. Atualização de 03/12: bronze local, grão de cada conjunto e prata
Fonte: notebooks de granularidade (nesta wiki, em `docs/etl/pipeline/granularidade/`) e camada prata da branch `data-etl-elt` (`etl/prata/`), rodados no Fedora sobre a bronze da Base dos Dados (Parquet). Cada conjunto foi analisado sozinho, sem juntar com os outros. Não foi reexecutado por mim; os números são os relatados pelo ml engineer e pelo Data Analyst.

Os nomes de colunas da bronze seguem a Base dos Dados, não o BCB original: `id_referencia_bacen` (`#REF_BACEN`), `numero_ordem` (`NU_ORDEM`), `valor_parcela_credito` (`VL_PARC_CREDITO`), `id_empreendimento`, `id_categoria_emitente`, `id_instrumento_credito` e `cnpj_basico_instituicao_financeira`.

### Grão por conjunto
| Conjunto | Grão | O que importa para a prata |
|---|---|---|
| Sicor operação | parcela: `id_referencia_bacen` + `numero_ordem` (+ ano) | 2,51 mi parcelas para 1,94 mi contratos, então **contrato ≠ parcela**; ~18 mil linhas com datas de plantio/colheita inválidas (ano < 1900), que devem virar `NULL` |
| Sicor complemento | parcela, a mesma chave | 1 município por parcela, sem conflito (0 em 1.878.718 chaves); parcelas com município caem de **81% (2013) para 63,5% (2023)**, uma limitação de cobertura |
| Prodes | município × bioma × ano, área **acumulada** | município em 2 ou 3 biomas repete a linha: **somar os biomas antes** de calcular o incremento. O ml engineer achou 128 municípios multibioma na cópia da Base dos Dados; o Data Analyst achou 962 na fonte original do INPE (o Data Analyst sugere preservar município × bioma × ano e derivar município × ano com checagem de completude). Série começa em 2010; nenhum incremento negativo |
| IBGE município | município | 773 na Amazônia Legal, sem repetição; a cópia acumulada do Prodes tem 772. Falta conferir quais códigos diferem |
| BCB tabelas de apoio | 1 linha por código | finalidade (3.319), porte (6) e instituição (652) sem repetição, então a junção com a parcela é 1 para 1 |

**Regra:** tabelas de grãos diferentes não se juntam na prata. O crédito é somado por município e ano na camada ouro, antes de encontrar o desmatamento do ano anterior (município-ano com município-ano).

### Prata (`etl/prata/`, grava em `data/prata/`, fora do Git)
| Tabela | Grão | O que faz |
|---|---|---|
| `municipio` | `id_municipio` | só a Amazônia Legal (773) |
| `desmatamento` | `id_municipio`, `ano` | soma os biomas, depois calcula o incremento anual com `LAG` (10.808 linhas) |
| `credito` | `id_referencia_bacen`, `numero_ordem`, `ano` | 2013–2023, sem o instrumento 99 (Proagro), município do complemento, valor em `DECIMAL`, texto vazio vira `NULL` (2.514.059 parcelas) |

- **Checagens** (`check.py`): chave única, colunas obrigatórias sem `NULL`, `valor >= 0`, **1 valor por chave** antes da junção e **junção sem multiplicar linhas** (mesmo grão da origem). Rodadas pelo ml engineer: todas passaram.
- **Idempotência:** cada tabela é sobrescrita (nunca append) e ordenada; o teste roda a prata duas vezes e compara linhas e hashes.
- **Nulos que a prata mantém:** `credito.id_municipio` em 635.341 linhas (25,3%), que a ouro decide como tratar; `desmatamento.incremento_km2` em 772 linhas, o primeiro ano de cada município.
- **Instrumento 99:** o notebook de granularidade relata que ele não aparece na operação desta fonte; o filtro continua na prata. A confirmar.
- **Padrão de ferramentas:** DuckDB para o SQL e Polars para os DataFrames; sem pandas.

## 6. Atualização de 04/12: prata de 9 tabelas e ouro

A seção 5 descreve a prata de 03/12 (3 tabelas). Desde então ela cresceu e ganhou a ouro; detalhes em [docs/etl/pipeline/](../etl/pipeline/README.md).

- **Prata (9 tabelas):** `credito`, `municipio` (as 9 UFs inteiras, com `eh_amazonia_legal`), `desmatamento_bioma`, `desmatamento` (soma dos incrementos por bioma) e 5 dimensões do BCB (`empreendimento`, `categoria_emitente`, `instituicao`, `fonte_recurso`, `programa`). O instrumento 99 (Proagro) passou a ser **marcado** (`eh_termo_adesao_proagro`), não filtrado. Linhas inválidas vão para a quarentena, e a conta fecha: bronze = prata + quarentena (linhas e valor).
- **Códigos com zeros à esquerda:** a operação traz `id_programa` e `id_fonte_recurso` sem os zeros (`1`, `300`) e as tabelas do BCB com eles (`0001`, `0300`); a prata leva os dois a 4 dígitos para a descrição casar.
- **Ouro (relatada pelo Data Analyst; reexecutei só a ouro e as seis checagens):** 76,2% do valor analisável (R$ 146,8 bi de R$ 192,6 bi) em municípios com desmatamento recente pela regra principal (≥ 1 km² por 1.000 km² de área no último ciclo Prodes encerrado), 92,2% pela regra de 1 km² absoluto. O universo cobre 43,8% do valor das nove UFs (conciliação com a MDCR), e 56% do valor não tem município (LCA direcionada, MCR 6.2 e recursos livres quase sem complemento). Relatório completo: [08_resultados_ouro.md](08_resultados_ouro.md).
- **Ainda em aberto:** confirmar no dicionário do BCB o sumiço do instrumento 99; rodar o pipeline duas vezes com dados reais para ver a idempotência; o complemento de todas as cidades das 9 UFs ainda não foi baixado de novo, então `fora_amazonia_legal` ainda não aparece.

## Arquivos nesta pasta
- `sicor_op_2023.gz`: operações de 2023 completas, 65 MB.
- `sicor_op_2023_amostra_AML.csv`: 200 primeiras operações da AML, para abrir no Excel.
- `sicor_empreendimento.csv`: de-para da finalidade.
- `sicor_metadata.xml`: campos das tabelas agregadas do BCB.
- `prodes_mun_2023.txt`: Prodes por município × bioma, 2001–2023.
- `ibge_municipios.json`: todos os municípios com UF (API do IBGE).

## Próximos passos de engenharia
1. ~~Baixar o complemento e validar o join~~ feito na prata: junção 1 para 1; 25,3% das parcelas ficam sem município.
2. ~~Lista oficial da Amazônia Legal~~ resolvida pela bronze (773 municípios). Falta conferir os 772 × 773 entre IBGE e Prodes.
3. Validar os totais por UF e por ano contra a Matriz de Dados do Crédito Rural (MDCR) do BCB. **Feito**: `etl/ouro/conciliar.py` dá 76,19% de exposição na ouro contra 73,80% na MDCR, aprovado pelo revisor ([seção 7 do relatório da ouro](08_resultados_ouro.md)).
4. Confirmar os códigos de porte (`id_categoria_emitente`) e de programa (Pronamp) no dicionário do Sicor.
5. ~~Colocar finalidade, porte e instituição na prata~~ feito em 04/12 (dimensões `empreendimento`, `categoria_emitente`, `instituicao`).
6. Decidir o tratamento das datas inválidas (viram `NULL`) e das parcelas sem município na ouro.
7. ~~Ouro: crédito por município e ano cruzado com o desmatamento do ciclo anterior~~ feito em 04/12; resultados em [08_resultados_ouro.md](08_resultados_ouro.md).
