# Guia das bases: formato e cuidados (conferido em 01/12/2026)

Amostras reais nesta pasta. Todos os números abaixo foram medidos nos arquivos baixados, exceto onde aparece "a confirmar".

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
- São 772 municípios: AC, AM, AP, PA, RO, RR, TO e MT inteiros, mais parte do MA (a oeste de 44° W). A lista oficial fica no geoftp do IBGE (`Mun_Amazonia_Legal_2022.xlsx`), mas **o servidor não respondeu daqui hoje (timeout)**. Ainda falta baixar a lista.
- Alternativa: a tabela `br_bd_diretorios_brasil.municipio` da Base dos Dados tem a coluna `amazonia_legal`, mas exige BigQuery.
- Chave de junção única: **código IBGE de 7 dígitos** (`CD_IBGE_MUNICIPIO` no Sicor, `CodIbge` no Prodes).

## 4. Tipo de instituição (falta uma fonte)
O Sicor só traz o `CNPJ_IF`. Para classificar em banco público, privado ou cooperativa, é preciso um de-para. As opções são: (a) o segmento por IF da API Olinda/SICOR (`SegmentoIF`), que hoje deu erro 500; (b) o IF.data do BCB; (c) uma classificação manual dos maiores CNPJs, que cobrem quase todo o valor.

## Arquivos nesta pasta
- `sicor_op_2023.gz`: operações de 2023 completas, 65 MB.
- `sicor_op_2023_amostra_AML.csv`: 200 primeiras operações da AML, para abrir no Excel.
- `sicor_empreendimento.csv`: de-para da finalidade.
- `sicor_metadata.xml`: campos das tabelas agregadas do BCB.
- `prodes_mun_2023.txt`: Prodes por município × bioma, 2001–2023.
- `ibge_municipios.json`: todos os municípios com UF (API do IBGE).

## Próximos passos de engenharia
1. Baixar o complemento (454 MB) e validar o join REF_BACEN + NU_ORDEM, medindo quantas operações ficam sem município.
2. Conseguir a lista oficial da Amazônia Legal.
3. Validar os totais por UF e por ano contra a Matriz de Dados do Crédito Rural (MDCR) do BCB.
4. Confirmar os códigos de porte (CD_CATEG_EMITENTE) e de programa (Pronamp) no dicionário do Sicor.
