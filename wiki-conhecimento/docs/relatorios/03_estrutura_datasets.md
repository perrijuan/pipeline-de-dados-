# Estrutura dos Datasets — PS Impacta (Sicor, Prodes, IBGE)

Consulta rápida para entender o problema e a forma (colunas, chaves, cuidados) de cada base pública. Fontes listadas com links verificados.

---

## 1. Sicor / Banco Central — operações de crédito rural

**O que é:** Sistema de Operações do Crédito Rural e do Proagro. Registra operações de crédito rural com valor, finalidade, programa, fonte de recurso e instituição financeira.

**Portal (verificado):** https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro

### Tabelas de domínio (arquivos CSV no portal do BCB)
- Alíquotas Proagro por município
- Ciclo do Cultivar
- Empreendimento
- Finalidade
- Municípios do Sicor
- Tipo de Beneficiário
- Tipo de Conformidade

### Microdados do crédito rural público (arquivos .gz no portal do BCB)
- SICOR_PROPRIEDADES.gz — propriedades vinculadas a operações com recursos públicos (imóvel/CAR)
- SICOR_MUTUARIOS.gz — mutuários (produtores)
- SICOR_COMPLEMENTO_OPERACAO_BASICA_RENEGOCIACAO.gz — complemento de renegociação

### Base dos Dados (BigQuery) — Sicor microdados (verificado)
**Link:** https://basedosdados.org/dataset/544c9d22-97b7-479a-8eca-94762840b465
- Tabela central: `microdados_operacao` — cada linha representa uma operação de crédito rural com atributos cadastrais (valores contratados, finalidade, programa, etc.)
- Entidades relacionadas: Empreendimento, Saldo, Recurso Público Gleba, Recurso Público Mutuário, Recurso Público Propriedade, Proagro: parcelas, Proagro: súmulas de julgamento
- Campo exemplo: `finalidade` (STRING), cobertura 2013 – 2026-05
- Atualização mensal pelas instituições financeiras

### MDCR — Matriz de Dados do Crédito Rural (verificado)
**Link:** https://dadosabertos.bcb.gov.br/dataset/matrizdadoscreditorural
- Dados agregados de operações de crédito rural (Sicor), por município/ano
- Recursos via OData: https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/
- Recursos úteis: FonteRecursosIF, FaixaUF, InvestMunicipioProduto, SegmentoIFRegiaoUF, SegmentoTipoPessoa

### Cuidados (Sicor)
- O microdado público é um subconjunto; o universo completo de operações é maior que o divulgado.
- Confirmar qual tabela traz o **município da operação** (não está verificado na fonte primária).
- Tipo de instituição (banco público, privado, cooperativa) não vem direto no Sicor — precisa de tabela de-para (ex.: IF.data do BCB), não verificado.
- Dados entre jan/1983 e jun/1994 têm curadoria incipiente (múltiplas moedas); para este caso (2013–2023) não se aplica.
- Atualização mensal: versões podem mudar entre downloads; registrar a data da extração.

---

## 2. Prodes / INPE — desmatamento anual

**O que é:** Programa de Monitoramento do Desmatamento da Amazônia Legal por Satélite. Desmatamento anual por corte raso.

**Portal (verificado):** https://terrabrasilis.dpi.inpe.br/
**Prodes Annual Monitoring (verificado):** https://data.inpe.br/biomasbr/en/prodes-annual-monitoring-of-native-vegetation-suppression/
**Downloads:** https://terrabrasilis.dpi.inpe.br/downloads/
**Dashboard taxas anuais:** https://terrabrasilis.dpi.inpe.br/app/dashboard/deforestation/biomes/legal_amazon/rates

### Forma dos dados
- Opção de download: "Legal Amazon – Prodes (Desmatamento)"
- Arquivo exemplo: "Annual deforestation increment – Shapefile (2008/2023)"
- Agregação por município e bioma (disponível via TerraBrasilis / Base dos Dados: `br_inpe_prodes.municipio_bioma`)

### Cuidados (Prodes)
- Ano do Prodes vai de **agosto a julho**; o crédito segue o ano civil — alinhar/documentar a conversão.
- Parte da Amazônia Legal é Cerrado — somar biomas por município e anotar a diferença de cobertura.
- Cobertura na Base dos Dados: 2000 a 2023.

---

## 3. IBGE — municípios da Amazônia Legal e chaves de junção

**O que é:** Lista de municípios brasileiros com código IBGE de 7 dígitos (2 primeiros dígitos = UF) e relação com a Amazônia Legal.

**Códigos dos municípios (verificado):** https://www.ibge.gov.br/explica/codigos-dos-municipios.php
**Municípios da Amazônia Legal 2024 (verificado):** https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/amazonia_legal/2024/Municipios_da_Amazonia_Legal_2024.ods
**Sedes (shapefiles):** https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/amazonia_legal/2024/Sedes_Mun_Amazonia_Legal_2024_shp.zip

### Campos (Amazônia Legal 2024)
- NM_UF: nome do estado
- NM_MUN: nome do município
- PORC_INT: porcentagem da área do município dentro da Amazônia Legal (0–100%)
- 772 municípios, 874 polígonos (alguns municípios têm ilhas subordinadas)

**Base dos Dados — Códigos dos Municípios IBGE (link não verificado):** https://basedosdados.org/dataset/1fc937d9-a774-4ce0-8f23-02cb04de67cd

### Cuidados (IBGE)
- Usar o **código IBGE de 7 dígitos como chave única** para casar Sicor, Prodes e IBGE.
- Códigos podem mudar entre anos; registrar duplicidades e perdas de cobertura ao juntar bases.
- Nem todo município listado na fonte do Sicor usa o mesmo código do IBGE — validar o mapeamento.

---

## 4. Estban / Banco Central (fonte opcional)

**O que é:** Estatística Bancária Mensal — saldos mensais de balancete por banco e município da agência, incluindo financiamentos rurais.

**Cobertura:** 1988 a jun/2026 (não verificado na fonte primária)
**Portal:** https://dadosabertos.bcb.gov.br/dataset/?tags=rural (link exato não verificado)

### Cuidados
- Fonte alternativa para crédito municipal; uso opcional, documentar se usado.
- Não é o foco principal do caso (Sicor é a base de operações).

---

## 5. Base dos Dados (BigQuery) — versão tratada

**Link:** https://basedosdados.org (link exato não verificado)
- Versões tratadas de Sicor, Prodes, IBGE, consultáveis por SQL dentro da cota gratuita.
- Consultas devem filtrar por ano.
- Documentar de onde vem cada variável e a cobertura efetiva no recorte escolhido.

---

## 6. Como as bases se juntam (visão geral)

| Base | Chave de junção | O que traz para a base município×ano |
|------|----------------|--------------------------------------|
| Sicor | município (código IBGE 7 dígitos) | valor e número de contratos por ano, finalidade, porte, instituição |
| Prodes | município + ano | desmatamento anual (corte raso) |
| IBGE | código IBGE 7 dígitos | lista da Amazônia Legal, chaves, PORC_INT |
| Estban | município + banco | saldos de financiamentos rurais (opcional) |

**Base analítica final:** município × ano, 2013–2023, Amazônia Legal, com crédito (valor, contratos, por finalidade) e desmatamento anual.

---

## Links conferidos (verificados)

- Sicor portal BCB: https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro — verificado
- MDCR BCB: https://dadosabertos.bcb.gov.br/dataset/matrizdadoscreditorural — verificado
- OData SICOR BCB: https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/ — verificado
- Sicor Base dos Dados: https://basedosdados.org/dataset/544c9d22-97b7-479a-8eca-94762840b465 — verificado
- Prodes TerraBrasilis: https://terrabrasilis.dpi.inpe.br/ — verificado
- Prodes Annual Monitoring: https://data.inpe.br/biomasbr/en/prodes-annual-monitoring-of-native-vegetation-suppression/ — verificado
- Prodes downloads: https://terrabrasilis.dpi.inpe.br/downloads/ — verificado
- IBGE códigos municípios: https://www.ibge.gov.br/explica/codigos-dos-municipios.php — verificado
- IBGE Amazônia Legal 2024 (ODS): https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/amazonia_legal/2024/Municipios_da_Amazonia_Legal_2024.ods — verificado

## Itens não verificados (não confirmados em fonte primária)

- Qual tabela do Sicor traz exatamente o município da operação
- Tabela de-para de tipo de instituição (IF.data do BCB)
- URLs exatas dos arquivos .gz do Sicor (SICOR_PROPRIEDADES, SICOR_MUTUARIOS, etc. estão no portal BCB, mas o link direto não foi clicado/verificado)
- Link exato do Estban no portal de dados abertos do BCB
- Link exato da Base dos Dados para Prodes e IBGE

Todos os números de cobertura citados vêm do enunciado do caso (lido diretamente).