# Pesquisa profunda para responder ao case

Data da consolidação: 09/12/2026. Este documento cruza o enunciado, os arquivos do repositório, os dados publicados na branch `data-view` e as fontes primárias. Ele serve como base de arguição e como roteiro factual da apresentação.

## 1. Resposta executiva

**Resposta central.** Entre 2013 e 2023, pela regra principal A-área, **76,19% do valor analisável** — **R$ 146,8 bilhões nominais de R$ 192,6 bilhões** — foi contratado em municípios da Amazônia Legal que tinham perdido pelo menos **1 km² de vegetação nativa por 1.000 km² de área municipal** no último ciclo Prodes encerrado antes da emissão do crédito.

**Universo.** O valor analisável é o crédito do Sicor com município identificado no complemento público, nos 773 municípios da Amazônia Legal. São **1.878.718 parcelas** e **1.394.089 contratos distintos**. A cobertura é de **43,78%** do valor da MDCR dentro da Amazônia Legal (**R$ 192,6 bi de R$ 439,9 bi**), com queda de **62,12% em 2013** para **31,10% em 2023**.

**Robustez.** A mesma regra aplicada à MDCR completa dentro da Amazônia Legal dá **73,80%**, contra **76,19%** na ouro. Portanto, o resultado não depende apenas da seleção do complemento do Sicor, embora a cobertura incompleta impeça extrapolar o número para todo o crédito rural.

**Sensibilidade.** A exposição é muito sensível à definição: **92,18%** com limiar absoluto de 1 km² no último ciclo; **97,05%** com 1 km² somado nos três últimos ciclos; **54,94%** quando apenas o bioma Amazônia conta; e cai de **88,20% → 76,19% → 57,17% → 28,19%** quando o limiar relativo sobe de 0,5 → 1 → 2 → 5 km² por 1.000 km².

**Leitura correta.** A medida é uma **exposição municipal descritiva**. Ela responde “quanto crédito foi contratado em municípios com desmatamento recente?”; não responde “quanto crédito causou desmatamento?”, “qual imóvel desmatou?” nem “o desmatamento era ilegal?”.

## 2. O que o case exige e onde está respondido

| Exigência do enunciado | Resposta no projeto |
|---|---|
| Base município–ano, 2013–2023, com crédito e desmatamento gerada por código | Pipeline em `insercao/`, `etl/bronze/`, `etl/prata/`, `etl/ouro/`; saídas em Parquet e esquema estrela para o painel |
| Delimitar o universo de crédito e justificar | Universo observável = operações com município no complemento público do Sicor; MDCR usada como referência de cobertura |
| Definir exposição e ao menos uma alternativa | Regra principal A-área e alternativas A, B, A-Amz e curva de limiares |
| Parcela exposta, evolução e recortes | 76,19%; série anual; finalidade, porte, instituição; painel permite filtrar |
| Confrontar com CPI | Slide e relatório comparam 77,9% municipal em 2020–2023 com 36%/17%/7% da CPI, explicando cinco diferenças metodológicas |
| Interpretar à luz da literatura | Seção 7 deste documento |
| Painel público e demonstração | Dois painéis Plotly publicados, alimentados por GitHub Actions e Databricks; Power BI adicional no repositório |
| Auditabilidade | README, ETAPAS, dicionário, testes, conciliação MDCR, quarentena, linhagem por lote e histórico de commits |

## 3. Fontes primárias e o que cada uma permite medir

### 3.1 Sicor / Banco Central

O portal do Banco Central separa dois universos:

1. **Microdados do crédito rural e do Proagro**: operações contratadas com recursos públicos e privados, desde 01/01/2013.
2. **Microdados do crédito rural público**: apenas operações seguradas pelo Proagro ou cujas fontes de recursos são públicas. O próprio BCB afirma que o universo da primeira seção é maior que o da segunda. É nessa segunda seção que está o **complemento com município** (`SICOR_COMPLEMENTO_OPERACAO_BASICA.gz`).

Consequência metodológica: não é possível geolocalizar todas as operações de crédito rural por município usando apenas os microdados públicos. O projeto delimita o universo ao crédito com município no complemento — em geral operações com fontes públicas, equalização ou Proagro — e mede a perda de cobertura contra a MDCR.

Fonte: [BCB — Tabelas e Microdados do Crédito Rural e do Proagro](https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro).

### 3.2 MDCR / Banco Central

A Matriz de Dados do Crédito Rural fornece contratos agregados por município, mês, finalidade, fonte, programa e atividade. Ela não substitui os microdados para os recortes exigidos, mas é a referência correta para medir cobertura e testar robustez.

No projeto, a conciliação compara a ouro com a MDCR dentro da Amazônia Legal:

| Medida | Ouro/Sicor complementar | MDCR na Amazônia Legal |
|---|---:|---:|
| Valor total 2013–2023 | R$ 192,60 bi | R$ 439,89 bi |
| Cobertura | 43,78% | referência |
| Exposição A-área | 76,19% | 73,80% |
| Cobertura em 2013 | 62,12% | referência |
| Cobertura em 2023 | 31,10% | referência |

Fonte: [BCB — MDCR, contratos por município](https://dadosabertos.bcb.gov.br/dataset/matrizdadoscreditorural/resource/c8c64db1-17e7-4bb7-a0d5-7be34fb47e34).

### 3.3 Prodes / INPE

O Prodes é o sistema oficial de monitoramento anual da supressão de vegetação nativa. Os pontos relevantes são:

- mede **remoção total da vegetação primária** em áreas superiores a 1 hectare;
- usa metodologia incremental: a cada ano entram apenas novos incrementos;
- o ano Prodes vai de agosto do ano anterior a julho do ano de referência;
- a detecção depende de imagens de satélite e pode ser afetada por nuvens; o dado é adequado para monitoramento anual, não para datar o dia do desmatamento;
- o projeto usa a tabela município–bioma, calcula incrementos dentro de cada bioma e só depois soma por município, evitando tratar a ausência temporária de um bioma como desmatamento.

Fontes: [INPE — Prodes Brasil](https://data.inpe.br/biomasbr/prodes-monitoramento-anual-da-supressao-de-vegetacao-nativa/) e [metodologia Prodes/Deter](https://data.inpe.br/biomasbr/wp-content/uploads/sites/3/2026/04/METODOLOGIA-UTILIZADA-NOS-SISTEMAS-PRODES.pdf).

### 3.4 IBGE / Amazônia Legal

A Amazônia Legal tem **773 municípios** e **5.014.107,875 km²**, cerca de **58,924%** do território brasileiro. O projeto usa a lista e a malha da edição 2024 como recorte fixo. Isso é simples e reprodutível, mas não reconstrói mudanças de limites municipais ao longo de 2013–2023.

Fonte: [IBGE — Amazônia Legal](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/estrutura-territorial/15819-amazonia-legal.html).

## 4. Definição operacional de exposição

A regra principal é:

> Um município está exposto para uma operação quando o incremento de supressão de vegetação no último ciclo Prodes encerrado antes da emissão foi de pelo menos **1 km² por 1.000 km² de área municipal**.

O alinhamento temporal é conservador:

- Janeiro a julho do ano civil Y pertence ao ciclo Prodes Y, ainda em andamento; usa-se o ciclo Y−1.
- Agosto a dezembro do ano civil Y pertence ao ciclo Prodes Y+1, em andamento; também se usa o último ciclo encerrado, Y.

Em SQL, a prata calcula `ano_prodes_emissao` e a ouro usa `ano_prodes_ref = ano_prodes_emissao - 1`. Assim, o projeto **não conta desmatamento posterior à contratação**. Essa é uma diferença importante em relação à CPI.

A escolha relativa à área evita que municípios muito grandes sejam classificados como expostos apenas por terem grande extensão territorial. Em compensação, a área total municipal não é a área de vegetação remanescente, portanto o denominador é uma aproximação analítica, não uma medida ecológica ideal.

## 5. Resultados detalhados

### 5.1 Evolução anual — regra principal A-área

| Ano | Crédito analisável (R$ bi) | Exposto (R$ bi) | Exposição |
|---:|---:|---:|---:|
| 2013 | 11,95 | 8,75 | 73,23% |
| 2014 | 15,49 | 11,59 | 74,85% |
| 2015 | 14,13 | 10,92 | 77,30% |
| 2016 | 9,75 | 7,48 | 76,71% |
| 2017 | 15,12 | 11,26 | 74,50% |
| 2018 | 16,82 | 12,15 | 72,22% |
| 2019 | 15,34 | 11,35 | 74,04% |
| 2020 | 17,65 | 13,58 | 76,95% |
| 2021 | 23,81 | 18,61 | 78,15% |
| 2022 | 25,25 | 19,81 | 78,48% |
| 2023 | 27,30 | 21,23 | 77,78% |
| **Total** | **192,60** | **146,75** | **76,19%** |

A taxa ficou em faixa estreita, entre **72,22% (2018)** e **78,48% (2022)**. O valor nominal contratado cresceu ao longo da série, mas a exposição não acompanhou esse crescimento de forma proporcional.

### 5.2 Sensibilidade

| Definição | Exposição |
|---|---:|
| A-área, principal: ≥ 1 km² por 1.000 km² no último ciclo | **76,19%** |
| A: ≥ 1 km² no último ciclo | **92,18%** |
| B: ≥ 1 km² somado nos últimos três ciclos | **97,05%** |
| A-Amz: ≥ 1 km² no último ciclo, apenas bioma Amazônia | **54,94%** |

Curva da regra relativa:

| Limiar, km² por 1.000 km² | Exposição |
|---:|---:|
| 0,5 | 88,20% |
| 1,0 | 76,19% |
| 2,0 | 57,17% |
| 5,0 | 28,19% |
| 10,0 | 11,64% |

Interpretação: não existe um “número oficial” de exposição municipal. O resultado principal deve sempre ser comunicado junto com a regra e com a sensibilidade.

### 5.3 Finalidade do crédito

| Finalidade | Valor analisável | Valor exposto | Exposição | Participação no valor |
|---|---:|---:|---:|---:|
| Investimento | R$ 110,38 bi | R$ 82,02 bi | 74,31% | 57,31% |
| Custeio | R$ 77,19 bi | R$ 61,01 bi | 79,03% | 40,08% |
| Comercialização | R$ 4,87 bi | R$ 3,57 bi | 73,43% | 2,53% |
| Industrialização | R$ 0,16 bi | R$ 0,15 bi | 93,99% | 0,09% |

A exposição de industrialização é alta, mas a base é muito pequena. A leitura substantiva deve se concentrar em investimento e custeio.

### 5.4 Porte do produtor

| Porte | Valor analisável | Valor exposto | Exposição |
|---|---:|---:|---:|
| Grande | R$ 83,30 bi | R$ 62,92 bi | 75,54% |
| Médio | R$ 54,76 bi | R$ 42,52 bi | 77,65% |
| Pequeno | R$ 54,25 bi | R$ 41,07 bi | 75,71% |

As diferenças por porte são pequenas na agregação municipal. Elas não sustentam uma conclusão forte sem análise adicional por composição regional, finalidade e instituição.

### 5.5 Tipo de instituição

| Instituição | Valor analisável | Valor exposto | Exposição | Participação no valor |
|---|---:|---:|---:|---:|
| Públicos | R$ 147,16 bi | R$ 114,36 bi | 77,71% | 76,41% |
| Cooperativas | R$ 23,43 bi | R$ 16,52 bi | 70,48% | 12,17% |
| Privados | R$ 21,80 bi | R$ 15,76 bi | 72,27% | 11,32% |
| Financeiras | R$ 0,20 bi | R$ 0,12 bi | 58,93% | 0,10% |

Bancos públicos concentram a maior parte do universo analisável. As diferenças de taxa podem refletir composição geográfica e de carteira, não necessariamente práticas institucionais.

### 5.6 Concentração territorial

Pela regra principal, **611 dos 773 municípios** tiveram algum valor exposto no período; **772** tiveram crédito na base do painel. Os cinco municípios com maior valor exposto — Balsas (MA), Porto Velho (RO), Nova Ubiratã (MT), Sorriso (MT) e Paragominas (PA) — concentram **7,10%** do total exposto. Os dez maiores concentram **12,03%** e os quinze maiores, **16,14%**.

Por UF, Mato Grosso responde por cerca de **40,78%** do valor exposto no universo, com **69,43%** de exposição. Tocantins tem exposição alta (**93,19%**) e participação de **17,12%** do total exposto. Esse aprofundamento é útil para priorização territorial, mas continua sendo uma medida municipal.

## 6. Confronto com a CPI/PUC-Rio

### 6.1 O que a CPI mediu

A CPI/PUC-Rio cruzou Sicor, Sicar e Prodes. O estudo considerou operações de crédito rural subsidiado contratadas entre agosto de 2019 e julho de 2024 e desmatamento Prodes de 2009 a 2023. Encontrou:

- **36%** do crédito subsidiado associado a imóveis com desmatamento desde 2009;
- **R$ 205,6 bi** expostos de **R$ 567,7 bi** com CAR identificado;
- outros **R$ 61,1 bi** sem CAR associado, totalizando R$ 628,9 bi;
- **17%** associado a propriedades com desmatamento entre 2020 e 2023;
- **7%** quando o cruzamento usa as glebas financiadas autodeclaradas e alertas do MapBiomas.

Dois detalhes metodológicos são centrais:

1. a associação ocorre quando o CAR tem interseção superior a 1 hectare com polígono Prodes, **independentemente de o desmatamento ser anterior ou posterior ao crédito**;
2. quando uma operação tem vários CARs, usa-se o maior CAR como principal. Os autores afirmam que isso torna o resultado um **lower bound**.

Fonte: [CPI/PUC-Rio — CAR a CAR, 2024](https://www.climatepolicyinitiative.org/pt-br/publication/car-a-car-as-instituicoes-financeiras-e-o-credito-para-propriedades-com-desmatamento/).

### 6.2 Por que os números não são equivalentes

| Dimensão | Projeto PS Impacta | CPI/PUC-Rio |
|---|---|---|
| Universo | Crédito com município no complemento público do Sicor, na Amazônia Legal | Crédito rural subsidiado no Brasil com CAR associado |
| Unidade | Município da operação | Imóvel CAR ou gleba financiada |
| Período do crédito | 2013–2023; confronto restrito a 2020–2023 | 2020–2024 em anos Prodes |
| Regra temporal | Apenas último ciclo Prodes encerrado antes da emissão | Qualquer desmatamento 2009–2023, antes ou depois do crédito |
| Limiar | ≥ 1 km² por 1.000 km² de área municipal | interseção > 1 hectare com o CAR |
| Denominador | R$ 192,6 bi com município identificado | R$ 567,7 bi com CAR identificado |
| Valores no confronto | R$ de julho/2024 | R$ de julho/2024 |
| Agregação | Toda parcela do município recebe o mesmo status | Sobreposição espacial no imóvel/gleba |

No recorte 2020–2023, o projeto encontra **77,88%** pela regra principal em valores reais de julho/2024. Com uma janela cumulativa municipal desde 2010, o resultado sobe para **98,68%**. O contraste mostra que a agregação municipal satura rapidamente: em municípios grandes da Amazônia Legal, algum desmatamento recente é comum, então quase todo crédito acaba classificado como exposto.

**Conclusão do confronto:** os 76%/78% do projeto e os 36%/17%/7% da CPI medem objetos diferentes. A CPI estima exposição do imóvel; o projeto estima coincidência municipal. O projeto não deve apresentar seu percentual como “maior” ou “menor” em termos substantivos sem antes explicar a escala.

## 7. Interpretação à luz da literatura

1. **Angelsen & Kaimowitz (1999):** o efeito do crédito é teoricamente ambíguo. Crédito pode financiar expansão sobre floresta ou intensificação produtiva que reduz pressão sobre novas áreas. Portanto, exposição não é evidência de direção causal.
2. **Assunção, Gandour, Rocha & Rocha (2020):** a Resolução CMN 3.545/2008 reduziu o desmatamento em cerca de 60% no contrafactual estimado, principalmente em municípios pecuários; 75% da queda de crédito veio de empréstimos para pecuária, sobretudo médios e grandes. Isso mostra que crédito pode ser causalmente relevante quando há restrição de crédito — mas é uma avaliação de política, não uma medida de exposição.
3. **Assunção & Rocha (2019):** a lista de municípios prioritários reduziu desmatamento principalmente por monitoramento e fiscalização, sem efeito detectável sobre crédito. Logo, coincidência territorial entre crédito e desmatamento também pode refletir fiscalização, preços, fronteira agrícola e outras condições.
4. **Faria et al. (2025):** em 5.354 municípios brasileiros entre 2013 e 2019, crédito de investimento aparece negativamente associado ao desmatamento, enquanto formas de crédito subsidiado/não controlado têm sinais positivos em alguns biomas; na Amazônia Legal a associação geral estimada é negativa. A composição da fonte e da finalidade importa.
5. **Ruggiero, Pereda & Pfaff (2026):** com 452 municípios do bioma Amazônia entre 2006 e 2017, crédito para pecuária aumenta desmatamento em fronteiras remotas onde pasto avança sobre floresta; crédito para lavoura aumenta desmatamento onde a agricultura avança sobre pastagem e remanescentes; nas fronteiras antigas o efeito some. O sinal depende do contexto.

Síntese: o projeto contribui com uma **medida de exposição e priorização**, não com uma estimativa causal. Seu resultado pode motivar perguntas de política pública — onde concentrar auditoria, monitoramento e análise de imóvel — mas não autoriza afirmar que as instituições financiaram desmatamento ilegal ou que o crédito causou supressão de vegetação.

## 8. Contexto regulatório

A Resolução CMN 3.545/2008 condicionou crédito rural no bioma Amazônia à comprovação de regularidade ambiental e fundiária. A Resolução CMN 5.193/2024 avança ao vedar crédito para projetos com supressão de vegetação nativa e ao exigir, a partir de **02/01/2026**, consulta ao Prodes para verificar supressão após **31/07/2019**. A CPI aponta avanços e lacunas: recursos são fungíveis, a regra se concentra em recursos controlados/direcionados, e faltam mecanismos robustos de monitoramento e sanções.

Como a série do projeto termina em 2023, ela deve ser lida como uma **linha de base anterior à implementação dessa regra**, não como avaliação da Resolução 5.193.

Fontes: [Resolução 3.545/2008](https://www.bcb.gov.br/pre/normativos/res/2008/pdf/res_3545_v1_O.pdf), [CPI — Resolução CMN 5.193/2024](https://www.climatepolicyinitiative.org/pt-br/publication/credito-rural-e-sustentabilidade-avancos-e-retrocessos-da-resolucao-cmn-no-5-193-2024/) e [INPE/OBT — Prodes nas regras do crédito rural](http://www.obt.inpe.br/OBT/noticias-obt-inpe/dados-do-prodes-passam-a-integrar-as-regras-do-credito-rural).

## 9. Engenharia e auditabilidade

O pipeline implementado no repositório é relevante para a trilha de engenharia porque transforma o resultado em processo reprodutível:

1. inserção baixa Sicor, complemento, Prodes, IBGE e MDCR da Base dos Dados ou dos sites oficiais;
2. bronze guarda os dados brutos em Delta Lake, com lote e linhagem;
3. prata tipa, padroniza chaves e envia linhas inválidas para quarentena sem perdê-las;
4. ouro calcula exposição, sensibilidade, recortes, cobertura e comparação CPI;
5. conciliação compara a ouro com a MDCR;
6. seis checagens precisam passar antes da publicação;
7. a ouro é exportada em esquema estrela para o painel e Power BI;
8. a branch `data-view` é atualizada por automação; o manifesto mais recente registrado em 09/12/2026 aponta geração a partir do commit `ea9c6cd`;
9. há duas rotas públicas de painel: GitHub Actions/Plotly Cloud e Databricks/Plotly Cloud.

## 10. Limitações que precisam estar explícitas

1. **Não há causalidade.** A coincidência municipal não mede efeito do crédito.
2. **Não identifica quem desmatou.** Todo crédito de um município exposto entra no numerador, inclusive de produtores sem desmatamento.
3. **Não cobre todo o crédito rural.** A cobertura cai para 31,10% em 2023; recursos livres e parte relevante da LCA/MCR aparecem quase sem município.
4. **Não existe número único.** O resultado varia fortemente com limiar, janela e bioma.
5. **Não separa legal de ilegal.** O Prodes identifica supressão, não sua autorização.
6. **A unidade municipal é grosseira.** Janelas cumulativas saturam a exposição.
7. **Área municipal não é área de vegetação remanescente.** O limiar relativo é uma normalização pragmática.
8. **O ano Prodes não é ano civil.** O projeto usa ciclo encerrado, mas isso ainda é uma aproximação temporal.
9. **Recorte territorial fixo.** A lista IBGE 2024 é aplicada a toda a série.
10. **CPI não é benchmark numérico direto.** Universo, escala, janela e tratamento temporal diferem.
11. **Crédito é fungível.** Mesmo uma análise no nível da gleba não provaria o uso efetivo do dinheiro.
12. **Classificação institucional é derivada.** O tipo de instituição depende do segmento informado nas tabelas do BCB.

## 11. Respostas curtas para a arguição

**Por que não usar todo o crédito rural?**
Porque o município não está disponível para todas as operações nos microdados públicos. O complemento municipal existe para crédito rural público — operações com fonte pública ou Proagro — e o projeto mede a perda contra a MDCR em vez de escondê-la.

**Por que o resultado é tão maior que o da CPI?**
Porque a unidade municipal é agregada e satura rapidamente. A CPI mede sobreposição no imóvel ou gleba; o projeto mede se houve desmatamento suficiente em qualquer parte do município. Além disso, os universos e períodos diferem.

**Por que usar o ciclo Prodes anterior?**
Para não classificar como exposição um desmatamento que ainda não tinha acontecido na data do crédito. A regra é temporalmente conservadora.

**Por que a regra principal é relativa à área?**
Para reduzir o viés de tamanho municipal. Ela mede intensidade de perda por 1.000 km². A alternativa absoluta é mostrada porque não há limiar oficial.

**O que os 76,2% significam em uma frase?**
Três quartos do valor observável foram contratados em municípios que já apresentavam supressão recente de vegetação acima de uma intensidade mínima, segundo dados oficiais.

**O que eles não significam?**
Não significam que 76,2% do crédito financiou desmatamento, foi para imóveis desmatados ou infringiu norma.

## 12. Fontes consultadas

- [BCB — Tabelas e Microdados do Crédito Rural e do Proagro](https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro)
- [BCB — MDCR, contratos por município](https://dadosabertos.bcb.gov.br/dataset/matrizdadoscreditorural/resource/c8c64db1-17e7-4bb7-a0d5-7be34fb47e34)
- [INPE — Prodes Brasil](https://data.inpe.br/biomasbr/prodes-monitoramento-anual-da-supressao-de-vegetacao-nativa/)
- [INPE — Metodologia Prodes/Deter](https://data.inpe.br/biomasbr/wp-content/uploads/sites/3/2026/04/METODOLOGIA-UTILIZADA-NOS-SISTEMAS-PRODES.pdf)
- [IBGE — Amazônia Legal](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/estrutura-territorial/15819-amazonia-legal.html)
- [CPI/PUC-Rio — CAR a CAR: instituições financeiras e crédito para propriedades com desmatamento](https://www.climatepolicyinitiative.org/pt-br/publication/car-a-car-as-instituicoes-financeiras-e-o-credito-para-propriedades-com-desmatamento/)
- [CPI/PUC-Rio — Resolução CMN 5.193/2024](https://www.climatepolicyinitiative.org/pt-br/publication/credito-rural-e-sustentabilidade-avancos-e-retrocessos-da-resolucao-cmn-no-5-193-2024/)
- [Assunção et al. — The Effect of Rural Credit on Deforestation](https://doi.org/10.1093/ej/uez060)
- [Assunção & Rocha — Getting greener by going black](https://doi.org/10.1017/s1355770x18000499)
- [Ruggiero, Pereda & Pfaff — When does higher credit lower forest area?](https://www.pnas.org/doi/10.1073/pnas.2516366123)
- [Faria et al. — Rural credit policy and deforestation](https://doi.org/10.1007/s10018-024-00421-4)
