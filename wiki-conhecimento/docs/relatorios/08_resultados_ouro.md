> Relatório da camada ouro, gerado pelo Data Analyst com a carga local de 04/12/2026. Números nominais, exceto onde diz R$ de julho de 2024; conciliados com a MDCR e aprovados pelo revisor em 07/12/2026 (seção 7). Reexecutei a ouro e as seis checagens no Fedora: A-área 76,19% e A 92,18% do valor analisável, sem falhas.

# Crédito rural e desmatamento recente na Amazônia Legal

Pelo critério principal, **76,2% do valor analisável entre 2013 e 2023**, ou **R$ 146,8 bilhões nominais**, foram contratados em municípios que haviam perdido pelo menos 1 km² de vegetação nativa por 1.000 km² de área no ciclo Prodes encerrado antes da contratação. O universo analisável soma R$ 192,6 bilhões e cobre 43,8% do valor das nove UFs na extração pública do Sicor (número da conciliação com a MDCR; a carga de 04/12 dava 43,3%).

## 1. Base analítica município–ano

A base ouro contém **773 municípios × 11 anos**, com 8.503 totais município–ano e 16.259 linhas adicionais por finalidade observada. O total do universo é de **1.394.089 contratos distintos** (referências Bacen) em **1.878.718 parcelas**. O total de cada município–ano é recontado na origem, porque um mesmo contrato pode aparecer em mais de uma célula. A tabela `credito_mun_ano.parquet` contém valores, contagens e incremento do Prodes do ano. A tabela `credito_ref.parquet` mantém também o ano Prodes de referência e os recortes necessários para medir exposição.

A junção usa o código municipal do IBGE da prata. Para crédito de janeiro a julho do ano civil Y, o Prodes de referência é Y−1. Para crédito de agosto a dezembro, é Y. O ponto de corte é o encerramento do ciclo em 31 de julho. A data de publicação da medição pode ser posterior. A classificação é retrospectiva, com os dados atualmente disponíveis. [INPE – Prodes](https://data.inpe.br/biomasbr/prodes-monitoramento-anual-da-supressao-de-vegetacao-nativa/) · [IBGE – Amazônia Legal](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/estrutura-territorial/15819-amazonia-legal.html)

## 2. Universo e cobertura

O recorte exige município identificado no complemento público do Sicor e classificado pelo IBGE como integrante da Amazônia Legal. A regra exclui o instrumento 99 (Termo de Adesão ao Proagro). Nenhuma parcela com esse código apareceu na carga. Das nove UFs, R$ 445,2 bi é o total nominal na prata, R$ 249,1 bi (56,0%) não têm município e R$ 3,5 bi (0,8%) têm código fora do recorte da Amazônia Legal. O restante, R$ 192,6 bi (43,3%), é o denominador.

A cobertura no universo caiu de **62,1% em 2013 para 31,1% em 2023** do valor das nove UFs. A falta de município concentra-se na LCA direcionada (mais de 99,9%), nos recursos obrigatórios do MCR 6.2 (99,4%) e nos recursos livres (mais de 99,9%). FNO, FCO, FNE e fontes equalizadas aparecem quase integralmente com município. Essa composição impede extrapolar o resultado para todo o crédito rural. O complemento público privilegia operações com equalização, recursos públicos ou Proagro. [CPI/PUC-Rio – metodologia do Sicor](https://www.climatepolicyinitiative.org/pt-br/publication/car-a-car-as-instituicoes-financeiras-e-o-credito-para-propriedades-com-desmatamento/#metodologia)

## 3. Definição de exposição

| Regra | Limiar e janela | Valor exposto |
|---|---|---:|
| A-área, principal | ≥ 1 km² por 1.000 km² de área municipal, último ciclo encerrado | **76,2%** |
| A, alternativa | ≥ 1 km², último ciclo encerrado | **92,2%** |
| B | ≥ 1 km² somado nos últimos três ciclos completos | 97,0% |
| A-Amz | ≥ 1 km², último ciclo encerrado, apenas bioma Amazônia | 54,9% |

A regra principal ajusta o limiar ao tamanho do município e mede a intensidade de perda em relação à sua área total. O corte é analítico, sem interpretação legal. Se ele sobe para 2 ou 5 km² por 1.000 km², o resultado cai a **57,2%** e **28,2%**, respectivamente. O denominador de cada linha é o universo completo. Na A-Amz, 28,4% do valor ficou fora do bioma, e 76,7% do valor classificável ficou exposto. Ausência de dado e ausência de incremento são estados distintos. Boa Esperança do Norte ficou sem Prodes e não tem contratação no recorte desta carga.

## 4. Evolução e recortes

Pela regra principal, a exposição foi **73,2% em 2013** e **77,8% em 2023**. O mínimo foi **72,2% em 2018** e o máximo, **78,5% em 2022**. A queda simultânea da cobertura reforça que a série acompanha o crédito observável em cada ano. Cada porcentagem abaixo divide o valor exposto pelo valor observado da categoria.

| Recorte | Exposição 2013–2023 |
|---|---|
| Finalidade | Custeio 79,0% · investimento 74,3% · comercialização 73,4% · industrialização 94,0% |
| Porte | Pequeno 75,7% · médio 77,6% · grande 75,5% · outro 78,1% |
| Tipo de instituição | Públicas 77,7% · privadas 72,3% · cooperativas 70,5% · financeiras 58,9% |

Investimento, com R$ 110,4 bi, é a maior finalidade por valor observado. Industrialização (R$ 163,7 mi) e financeiras (R$ 201,5 mi) têm bases pequenas em relação ao universo. A cobertura da industrialização é de 5,0% do valor dessa finalidade nas nove UFs. Para os portes pequeno e grande, a cobertura é de 79,2% e 38,0%, respectivamente. A composição observada ajuda a interpretar as diferenças.

A figura é gerada por `make grafico` em `data/ouro/exposicao_e_cobertura.png`.

## 5. Comparação com a CPI

No recorte civil **2020–2023**, a regra principal da ouro dá **77,9%**, ou **R$ 83,4 bi de R$ 107,0 bi** a preços de julho de 2024. Com uma janela cumulativa municipal desde 2010 até o último ciclo encerrado, e limiar de 1 km², o resultado é **98,7%**. A CPI encontrou **36%** no CAR com desmatamento desde 2009. No recorte de desmatamento 2020–2023, divulgou **17%** para CAR e **7%** para glebas com coordenadas. [CPI/PUC-Rio – estudo e metodologia](https://www.climatepolicyinitiative.org/pt-br/publication/car-a-car-as-instituicoes-financeiras-e-o-credito-para-propriedades-com-desmatamento/)

| Diferença | Ouro | CPI |
|---|---|---|
| Universo | Sicor público com município na Amazônia Legal | Crédito rural subsidiado no Brasil com CAR associado. O resultado das glebas usa operações georreferenciadas. |
| Unidade | Município da parcela de crédito | Imóvel inscrito no CAR ou gleba financiada |
| Período | Anos civis 2013–2023, com 2020–2023 para o confronto | Operações de ago/2019 a jul/2024, organizadas em ciclos Prodes |
| Definição | Incremento municipal do ciclo encerrado antes da emissão, com limiar relativo à área. A janela cumulativa parte de 2010, pois 2009 é a primeira observação do acumulado na prata. | Sobreposição espacial com polígonos Prodes superiores a 1 hectare, de 2009 a 2023 para os 36% |
| Agregação | O mesmo status vale para todas as parcelas daquele município naquele ciclo | A sobreposição depende da área do imóvel ou gleba vinculado à operação |

Os percentuais descrevem fenômenos em escalas diferentes. O contraste com 98,7% mostra como uma janela municipal longa pode quase saturar a medida. Ele não quantifica quanto da diferença veio de cada uma das cinco mudanças. O IPCA por mês ajusta a composição monetária no tempo e não elimina as diferenças metodológicas. [BCB – SGS 433](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/2013&dataFinal=31/07/2024)

## 6. Leitura à luz da literatura

A medida identifica a coincidência geográfica entre crédito contratado e supressão recente de vegetação no município. Ela não localiza o desmatamento na propriedade financiada e não identifica causalidade, irregularidade ou efeito de uma norma. A cobertura muda por ano, fonte de recurso e categoria, e parte das diferenças pode refletir o lugar em que cada carteira atua. A área total do município também não representa a área de vegetação remanescente.

Assunção et al. (2020) usam a mudança de regras de crédito em 2008 para estimar efeito causal em um recorte específico. Ruggiero et al. (2026) mostram que efeitos de crédito à pecuária e à lavoura variam por contexto da fronteira agrícola. A ouro responde à pergunta de exposição municipal. Ela não estima nenhum dos mecanismos desses trabalhos. [Assunção et al. (2020)](https://doi.org/10.1093/ej/uez060) · [Ruggiero et al. (2026)](https://doi.org/10.1073/pnas.2516366123)

As consultas do [dicionário da ouro](../etl/pipeline/ouro.md) reproduzem os números. As seis checagens estão em `etl/ouro/checagens.sql` (na `data-etl-elt`), para executar com `make conferir-ouro`.

## 7. Conciliação com a MDCR

A Matriz de Dados do Crédito Rural (MDCR) do BCB passa pela inserção, pela bronze, pela prata e pela ouro, e `etl/ouro/conciliar.py` compara a ouro com ela. A saída fica em `data/ouro/conciliacao` (fora do Git). A conciliação roda na DAG do Airflow e na rota `databricks/`, e foi aprovada pelo revisor.

| Medida | Ouro (Sicor) | MDCR |
|---|---|---|
| Exposição pela regra principal (A-área) | 76,19% | 73,80% |
| Cobertura do valor das nove UFs, 2013–2023 | 43,8% | referência |
| Cobertura em 2013 | 62,1% | referência |
| Cobertura em 2023 | 31,1% | referência |

A diferença de 2,39 pontos percentuais na exposição fica registrada como limite da extração pública do Sicor. A leitura continua descritiva.
