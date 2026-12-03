# PS Impacta · Contexto para a wiki e para os bots

Reúne o contexto das antigas pastas `02-analise-sicor-prodes` e `03-auditoria-duckdb`, hoje centralizadas no guia completo (`docs/` da branch `analise-de-dados`) e no notebook 04 (Parte VI do PDF, seções 8–12 do notebook). Os resultados gerados pelo pipeline oficial ficam em [`resumo-wiki.md`](resumo-wiki.md).

---

## Parte 1 · Cobertura do Sicor e exposição (antiga pasta `02-analise-sicor-prodes`)


### Pergunta e recorte

Quanta exposição a desmatamento recente se observa no crédito rural com município identificável na Amazônia Legal? A análise é descritiva e cobre as emissões do Sicor de 2013 a 2023. O crédito é medido em reais nominais pelas parcelas, e os contratos são as referências Bacen distintas. A atribuição de município usa referência + ordem dentro do ano e a lista da Amazônia Legal do IBGE.

### O que saiu dos notebooks

| Medida | Resultado |
|---|---|
| Cobertura geográfica em 2013 | 61,64% do valor registrado nas nove UFs foi localizado no recorte municipal |
| Cobertura geográfica em 2023 | 30,54% do valor nas nove UFs, ou R$ 27,30 bi de R$ 89,37 bi, em 750 municípios |
| Exposição em 2023, janela de 1 ano | 90,78% do crédito classificável, ou R$ 24,78 bi e 96.451 de 126.666 contratos |
| Exposição em 2023, janela de 3 anos | 97,03% do mesmo valor classificável, ou R$ 26,49 bi e 109.558 de 126.666 contratos |
| Sensibilidade em 2023 | 6,25 pontos percentuais de diferença entre as duas janelas |

A cobertura inclui todo o Maranhão no denominador das nove UFs. Ela caiu 31,10 pontos percentuais entre 2013 e 2023. Em 2023, Mato Grosso tinha R$ 46,58 bi registrados e só 20,98% do valor se localizou no recorte. Isso faz da cobertura um dado que deve acompanhar toda comparação anual. Os percentuais de exposição descrevem apenas a parcela localizável com informação completa do Prodes.

A janela maior marca mais municípios por construção, com o mesmo limiar. Em 2023, as duas janelas usaram os mesmos R$ 27,30 bi de denominador. Os recortes por finalidade, porte e segmento institucional estão no notebook 02. O segmento usa o cadastro de instituições coletado e pode não refletir seu histórico. Grupos com poucos contratos pedem cuidado, e contagens distintas de contratos não são aditivas entre grupos.

### Regras para interpretar e reproduzir

- O Prodes do INPE tem incrementos anuais em km² por município e bioma. Na versão Parquet da Base dos Dados, `desmatado` é acumulado. As diferenças de um ano para o outro concordaram com os incrementos originais em **11.713 pares** município-bioma-ano, todos dentro de 0,11 km². A série municipal observada abrangeu 772 dos 773 municípios do diretório e inclui mais de um bioma. [INPE · Prodes](https://data.inpe.br/biomasbr/prodes-monitoramento-anual-da-supressao-de-vegetacao-nativa/) · [Base dos Dados · Prodes](https://basedosdados.org/dataset/e5c87240-ecce-4856-97c5-e6b84984bf42)
- Para o ano de emissão `t`, classificar como exposto o crédito de municípios com pelo menos 1 km² de incremento no Prodes em `t−1` ou pelo menos 1 km² acumulado em `t−3…t−1`. As duas proporções usam o conjunto com dados nos três anos anteriores. Município ou janela sem informação ficam fora da classificação.
- O complemento do Sicor tem cobertura seletiva de localização. Usar os percentuais como evidência descritiva de exposição territorial e evitar atribuir desmatamento a uma propriedade, operação ou instituição individual. Os dados não permitem inferir que a operação causou desmatamento. [Banco Central · tabelas do Sicor e Proagro](https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro)
- Os 36% da CPI se referem ao crédito subsidiado de 2020–2024 e ao cruzamento com imóveis do CAR, com registro de desmatamento desde 2009. As diferenças de unidade geográfica, período, universo e regra impedem interpretar a diferença percentual como uma mudança de exposição entre os dois estudos. [CPI · CAR a CAR](https://www.climatepolicyinitiative.org/wp-content/uploads/2024/12/CAR-a-CAR-As-Instituicoes-Financeiras-e-o-Credito-para-Propriedades-com-Desmatamento.pdf#page=3)

### Rastreabilidade

As seções 2–4 e 8–9 de `04_guia_completo_python.ipynb` mostram denominadores, valor localizável, controles de junção, conferência do Prodes e recortes. Ambos foram executados com DuckDB para leitura das cópias locais da camada bronze. A comparação integral de totais com a MDCR e uma validação histórica da classificação institucional permanecem pendentes.

---

## Parte 2 · Exposição territorial e auditoria das fontes (antiga pasta `03-auditoria-duckdb`)


### O que foi medido

Crédito rural registrado no Sicor de 2013 a 2023, localizado em municípios da Amazônia Legal pelo complemento de operações com recursos públicos. O valor corresponde à soma nominal das parcelas com município identificável, UF consistente e três anos de dados anteriores do Prodes. O Termo de Adesão ao Proagro (instrumento 99) foi excluído.

O município é sinalizado se o Prodes registrou ao menos 1 km² de desmatamento no ano anterior à emissão (janela de 1 ano) ou no total dos três anos anteriores (janela de 3 anos). Somamos os incrementos dos biomas do município. As duas janelas usam o mesmo denominador. O crédito sem localização identificável ou com janela incompleta fica fora da taxa. A exposição indica que o crédito chegou a um município sinalizado. Para associar crédito ao desmatamento do imóvel, seriam necessários dados de imóveis e uma junção geoespacial.

### Resultados para citar

| Período | Valor classificável | Exposto na janela de 1 ano | Exposto na janela de 3 anos |
| --- | ---: | ---: | ---: |
| 2013–2023 | R$ 192,60 bi | 92,26% (R$ 177,69 bi) | 97,08% (R$ 186,98 bi) |
| 2023 | R$ 27,30 bi | 90,78% (R$ 24,78 bi) | 97,03% (R$ 26,49 bi) |

As taxas de 2013–2023 dividem a soma dos valores expostos pela soma dos valores classificáveis e ponderam os anos pelo volume nominal observado. Em 2023, o valor classificável equivale a 30,54% do crédito registrado nas nove UFs na cópia da Base dos Dados. Esse total estadual inclui todo o Maranhão e serve como referência para o alcance da localização. A taxa de exposição descreve o crédito classificável.

### Concentração nos municípios

Em 2023, os dez municípios com maior valor exposto somaram **12,57% do valor exposto** na janela de 1 ano e **11,76%** na de 3 anos. A participação dos dez maiores era 20,85% na janela de 1 ano em 2013. Porto Velho (RO), Água Boa (MT) e Paragominas (PA) lideraram o ranking financeiro da janela de 1 ano em 2023. Esse ranking usa o valor do crédito no município sinalizado. O ranking por área desmatada responderia a outra pergunta.

### Conferência das duas coletas do Sicor

Entre 2013 e 2023, **59 das 99 combinações UF–ano** tiveram os mesmos totais de valor e contagem de linhas no original do Banco Central e na cópia da Base dos Dados. A maior diferença anual relativa foi em 2022. A cópia tratada registrou **R$ 338,13 mi a menos (0,44%)** no conjunto das nove UFs, dos quais **R$ 329,18 mi** correspondem à diferença em Mato Grosso. O notebook de auditoria compara totais. A origem das diferenças e a correspondência por operação ainda precisam ser verificadas. A comparação com a MDCR fica pendente.

### Como os bots devem responder

- Identifique o nível municipal, o período, a janela do Prodes e a unidade do valor em cada resposta. Use **valor classificável** como denominador da taxa de exposição.
- Para concentração, use **valor exposto** como denominador. O grupo dos dez maiores é recalculado para cada ano e janela.
- A comparação com os 36% da CPI requer ressalvar as diferenças de unidade, universo e período. A referência da CPI usa imóveis do CAR associados a crédito subsidiado em 2020–2024. O resultado deste case usa municípios da Amazônia Legal em 2013–2023. [CPI · CAR a CAR](https://www.climatepolicyinitiative.org/wp-content/uploads/2024/12/CAR-a-CAR-As-Instituicoes-Financeiras-e-o-Credito-para-Propriedades-com-Desmatamento.pdf#page=3)
- Consulte as seções 10–11 de `04_guia_completo_python.ipynb` e as Partes VI.3, VI.4 e VI.7 do PDF para concentração e auditoria. Os notebooks 01–03 trazem cobertura geográfica, contratos e recortes por finalidade, porte e instituição.
