# Fontes, cobertura e decisões de junção

Atende ao trecho do enunciado: *"documentar no repositório de onde vem cada variável, qual a
cobertura efetiva no recorte escolhido e que decisões tomou ao juntar as bases"*.

Recorte: municípios da Amazônia Legal, 2013–2023. Status: **2023 medido; 2013–2022 a rodar**
(as tabelas marcadas "a medir" são preenchidas pelo relatório `sicor_cobertura_municipio.csv`).

## 1. O que cada base permite responder

| Base | Fonte | Unidade | Período usado | Responde | Não responde |
|---|---|---|---|---|---|
| Sicor, operações (`SICOR_OPERACAO_BASICA_ESTADO_<ano>.gz`) | Banco Central | operação (parcela) | 2013–2023 | valor, finalidade, atividade, porte, programa, fonte de recurso, instituição (CNPJ), seguro | município (só a UF) |
| Sicor, complemento (`SICOR_COMPLEMENTO_OPERACAO_BASICA.gz`) | Banco Central | operação | todos os anos num arquivo | município da operação (`CD_IBGE_MUNICIPIO`) | operações sem recurso público nem Proagro (não constam) |
| Sicor, tabelas de códigos | Banco Central | código | atual | nome de finalidade, atividade, porte, programa, instrumento, fonte | mudanças históricas de código |
| Prodes municipal | INPE (TerraBrasilis / prodesdigital) | município × bioma × ano Prodes | série até 2023 | desmatamento anual por corte raso (km²), área do município | data exata; desmatamento fora da Amazônia antes do início da série de cada bioma |
| Municípios da Amazônia Legal | IBGE (geoftp, edição 2024) | município | atual | quais municípios entram; malha para o mapa | mudanças de fronteira ao longo de 2013–2023 |
| Municípios do Brasil (API de localidades) | IBGE | município | atual | nome, UF, código de 7 dígitos | — |
| MDCR (validação; passa por inserção, bronze, prata e ouro) | Banco Central | município × mês | 2013– | total de crédito por município, para conferir o Sicor | recortes por porte e instituição |

## 2. De onde vem cada variável da base município-ano

| Variável | Origem | Regra |
|---|---|---|
| `cod_ibge` | complemento do Sicor `CD_IBGE_MUNICIPIO`; Prodes `CodIbge` | chave de junção, 7 dígitos |
| `ano` | Sicor `DT_EMISSAO` (ano civil da emissão) | — |
| `finalidade`, `atividade` | Sicor `CD_EMPREENDIMENTO` → `Empreendimento.csv` | de-para pelo código |
| `cd_categ_emitente` (porte) | Sicor `CD_CATEG_EMITENTE` → `CategoriaEmitente.csv` | 2222 pequeno, 3333 médio, 4444 grande |
| `cd_programa` | Sicor `CD_PROGRAMA` → `Programa.csv` | 0001 Pronaf, 0050 Pronamp, 0999 sem programa |
| `cnpj_if` (instituição) | Sicor `CNPJ_IF` | tipo de instituição: de-para pendente |
| `cd_fonte_recurso` | Sicor `CD_FONTE_RECURSO` → `FonteRecursos.csv` | base para "crédito subsidiado" |
| `cd_tipo_seguro` | Sicor `CD_TIPO_SEGURO` | 1 Proagro Tradicional, 2 Proagro Mais |
| `valor_brl` | Sicor `VL_PARC_CREDITO` | soma, R$ nominais |
| `n_contratos` | Sicor `#REF_BACEN` | contagem de distintos |
| `desmat_km2` | Prodes, soma dos biomas do município | ano Prodes = agosto (t−1) a julho (t) |
| `area_km2` | Prodes | para o limiar relativo |

## 3. Cobertura efetiva medida (Sicor 2023)

Universo: operações nas 9 UFs com municípios da Amazônia Legal, sem o instrumento 99.

| UF | Operações | Sem município | Valor (R$ bi) | Valor sem município (R$ bi) | % do valor sem município |
|---|---:|---:|---:|---:|---:|
| AC | 6.263 | 1.613 | 1,14 | 0,53 | 46% |
| AM | 2.705 | 1.446 | 0,38 | 0,22 | 58% |
| AP | 524 | 23 | 0,05 | 0,02 | 40% |
| MA | 101.377 | 9.340 | 10,88 | 6,60 | 61% |
| MT | 49.096 | 27.932 | 46,59 | 36,82 | 79% |
| PA | 26.753 | 7.465 | 9,57 | 5,25 | 55% |
| RO | 40.204 | 12.249 | 8,29 | 3,83 | 46% |
| RR | 2.474 | 1.053 | 0,89 | 0,43 | 48% |
| TO | 15.786 | 8.298 | 11,62 | 7,52 | 65% |
| **Total** | **245.182** | **69.419** | **89,4** | **61,2** | **68%** |

Leitura: só **32% do valor** (R$ 28,2 bi) chega à base com município. O complemento só traz
operações com recurso público ou Proagro; a perda em MT sugere peso alto de recursos livres,
hipótese ainda não testada por fonte de recurso.
Resultado 2023: 15.187 linhas de detalhe, 786 municípios (antes do filtro oficial do MA).

2013–2022: a medir com o mesmo script.

## 4. Decisões ao juntar as bases

1. **Universo de crédito (a confirmar pelo candidato):** crédito do Sicor com município
   identificado no complemento, isto é, operações com recurso público ou Proagro. Motivo: é o
   único caminho aberto para chegar ao município no nível da operação. O total de todo o crédito
   por UF fica registrado como referência e a MDCR serve para validar.
2. **Exclusão do instrumento 99** (Termo de Adesão ao Proagro): não é financiamento.
3. **Filtro geográfico:** primeiro pelas 9 UFs; depois pela lista oficial do IBGE (edição 2024),
   que corta os municípios do MA fora da Amazônia Legal. Usa-se uma lista única para todos os
   anos (fronteira fixa).
4. **Chave:** `#REF_BACEN` + `NU_ORDEM` liga operação e complemento; `cod_ibge` liga Sicor, Prodes e IBGE.
5. **Duplicidades:** uma operação pode ter várias parcelas; o valor soma as parcelas e o número
   de contratos conta `#REF_BACEN` distintos. Teste pendente: chave única no agregado final.
6. **Tempo:** crédito em ano civil; Prodes em ano agosto–julho. A exposição usa o desmatamento
   do ano Prodes anterior à contratação (e, como alternativa, a soma dos três anteriores), o que
   evita contar desmatamento posterior ao crédito.
7. **Prodes:** soma dos biomas do município; ausência de dado ≠ desmatamento zero (fica marcada).
8. **Valores nominais:** sem deflação na base; a correção, se houver, é feita na análise.

## 5. Outras fontes públicas

Nenhuma usada até agora. Candidatas, se entrarem, documentadas aqui: MapBiomas (uso do solo),
Censo Agropecuário 2017 (estrutura produtiva), `datazoom.amazonia` (conferir totais do Prodes),
MDCR (validar totais do Sicor), IF.data (tipo de instituição pelo CNPJ).

## 6. Pendências

- Medir a cobertura de 2013–2022.
- Aplicar a lista oficial da Amazônia Legal e contar os municípios.
- Validar totais com a MDCR em recorte compatível. Feito em `etl/ouro/conciliar.py`.
- De-para de CNPJ para tipo de instituição.
- Regra de crédito subsidiado (fontes e programas).
