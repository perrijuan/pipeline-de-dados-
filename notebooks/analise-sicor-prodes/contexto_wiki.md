# PS Impacta · Contexto para os bots

## Pergunta e recorte

Quanta exposição a desmatamento recente se observa no crédito rural com município identificável na Amazônia Legal? A análise é descritiva e cobre as emissões do Sicor de 2013 a 2023. O crédito é medido em reais nominais pelas parcelas, e os contratos são as referências Bacen distintas. A atribuição de município usa referência + ordem dentro do ano e a lista da Amazônia Legal do IBGE.

## O que saiu dos notebooks

| Medida | Resultado |
|---|---|
| Cobertura geográfica em 2013 | 61,64% do valor registrado nas nove UFs foi localizado no recorte municipal |
| Cobertura geográfica em 2023 | 30,54% do valor nas nove UFs, ou R$ 27,30 bi de R$ 89,37 bi, em 750 municípios |
| Exposição em 2023, janela de 1 ano | 90,78% do crédito classificável, ou R$ 24,78 bi e 96.451 de 126.666 contratos |
| Exposição em 2023, janela de 3 anos | 97,03% do mesmo valor classificável, ou R$ 26,49 bi e 109.558 de 126.666 contratos |
| Sensibilidade em 2023 | 6,25 pontos percentuais de diferença entre as duas janelas |

A cobertura inclui todo o Maranhão no denominador das nove UFs. Ela caiu 31,10 pontos percentuais entre 2013 e 2023. Em 2023, Mato Grosso tinha R$ 46,58 bi registrados e só 20,98% do valor se localizou no recorte. Isso faz da cobertura um dado que deve acompanhar toda comparação anual. Os percentuais de exposição descrevem apenas a parcela localizável com informação completa do Prodes.

A janela maior marca mais municípios por construção, com o mesmo limiar. Em 2023, as duas janelas usaram os mesmos R$ 27,30 bi de denominador. Os recortes por finalidade, porte e segmento institucional estão no notebook 02. O segmento usa o cadastro de instituições coletado e pode não refletir seu histórico. Grupos com poucos contratos pedem cuidado, e contagens distintas de contratos não são aditivas entre grupos.

## Regras para interpretar e reproduzir

- O Prodes do INPE tem incrementos anuais em km² por município e bioma. Na versão Parquet da Base dos Dados, `desmatado` é acumulado. As diferenças de um ano para o outro concordaram com os incrementos originais em **11.713 pares** município-bioma-ano, todos dentro de 0,11 km². A série municipal observada abrangeu 772 dos 773 municípios do diretório e inclui mais de um bioma. [INPE · Prodes](https://data.inpe.br/biomasbr/prodes-monitoramento-anual-da-supressao-de-vegetacao-nativa/) · [Base dos Dados · Prodes](https://basedosdados.org/dataset/e5c87240-ecce-4856-97c5-e6b84984bf42)
- Para o ano de emissão `t`, classificar como exposto o crédito de municípios com pelo menos 1 km² de incremento no Prodes em `t−1` ou pelo menos 1 km² acumulado em `t−3…t−1`. As duas proporções usam o conjunto com dados nos três anos anteriores. Município ou janela sem informação ficam fora da classificação.
- O complemento do Sicor tem cobertura seletiva de localização. Usar os percentuais como evidência descritiva de exposição territorial e evitar atribuir desmatamento a uma propriedade, operação ou instituição individual. Os dados não permitem inferir que a operação causou desmatamento. [Banco Central · tabelas do Sicor e Proagro](https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro)
- Os 36% da CPI se referem ao crédito subsidiado de 2020–2024 e ao cruzamento com imóveis do CAR, com registro de desmatamento desde 2009. As diferenças de unidade geográfica, período, universo e regra impedem interpretar a diferença percentual como uma mudança de exposição entre os dois estudos. [CPI · CAR a CAR](https://www.climatepolicyinitiative.org/wp-content/uploads/2024/12/CAR-a-CAR-As-Instituicoes-Financeiras-e-o-Credito-para-Propriedades-com-Desmatamento.pdf#page=3)

## Rastreabilidade

`01_cobertura_sicor.ipynb` mostra denominadores, valor localizável e controles de junção. `02_prodes_exposicao.ipynb` mostra regras alternativas, conferência do Prodes, gráficos e recortes. Ambos foram executados com DuckDB para leitura das cópias locais da camada bronze. A comparação integral de totais com a MDCR e uma validação histórica da classificação institucional permanecem pendentes.
