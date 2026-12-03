# PS Impacta · exposição territorial e auditoria das fontes

## O que foi medido

Crédito rural registrado no Sicor de 2013 a 2023, localizado em municípios da Amazônia Legal pelo complemento de operações com recursos públicos. O valor corresponde à soma nominal das parcelas com município identificável, UF consistente e três anos de dados anteriores do Prodes. O Termo de Adesão ao Proagro (instrumento 99) foi excluído.

O município é sinalizado se o Prodes registrou ao menos 1 km² de desmatamento no ano anterior à emissão (janela de 1 ano) ou no total dos três anos anteriores (janela de 3 anos). Somamos os incrementos dos biomas do município. As duas janelas usam o mesmo denominador. O crédito sem localização identificável ou com janela incompleta fica fora da taxa. A exposição indica que o crédito chegou a um município sinalizado. Para associar crédito ao desmatamento do imóvel, seriam necessários dados de imóveis e uma junção geoespacial.

## Resultados para citar

| Período | Valor classificável | Exposto na janela de 1 ano | Exposto na janela de 3 anos |
| --- | ---: | ---: | ---: |
| 2013–2023 | R$ 192,60 bi | 92,26% (R$ 177,69 bi) | 97,08% (R$ 186,98 bi) |
| 2023 | R$ 27,30 bi | 90,78% (R$ 24,78 bi) | 97,03% (R$ 26,49 bi) |

As taxas de 2013–2023 dividem a soma dos valores expostos pela soma dos valores classificáveis e ponderam os anos pelo volume nominal observado. Em 2023, o valor classificável equivale a 30,54% do crédito registrado nas nove UFs na cópia da Base dos Dados. Esse total estadual inclui todo o Maranhão e serve como referência para o alcance da localização. A taxa de exposição descreve o crédito classificável.

## Concentração nos municípios

Em 2023, os dez municípios com maior valor exposto somaram **12,57% do valor exposto** na janela de 1 ano e **11,76%** na de 3 anos. A participação dos dez maiores era 20,85% na janela de 1 ano em 2013. Porto Velho (RO), Água Boa (MT) e Paragominas (PA) lideraram o ranking financeiro da janela de 1 ano em 2023. Esse ranking usa o valor do crédito no município sinalizado. O ranking por área desmatada responderia a outra pergunta.

## Conferência das duas coletas do Sicor

Entre 2013 e 2023, **59 das 99 combinações UF–ano** tiveram os mesmos totais de valor e contagem de linhas no original do Banco Central e na cópia da Base dos Dados. A maior diferença anual relativa foi em 2022. A cópia tratada registrou **R$ 338,13 mi a menos (0,44%)** no conjunto das nove UFs, dos quais **R$ 329,18 mi** correspondem à diferença em Mato Grosso. O notebook de auditoria compara totais. A origem das diferenças e a correspondência por operação ainda precisam ser verificadas. A comparação com a MDCR fica pendente.

## Como os bots devem responder

- Identifique o nível municipal, o período, a janela do Prodes e a unidade do valor em cada resposta. Use **valor classificável** como denominador da taxa de exposição.
- Para concentração, use **valor exposto** como denominador. O grupo dos dez maiores é recalculado para cada ano e janela.
- A comparação com os 36% da CPI requer ressalvar as diferenças de unidade, universo e período. A referência da CPI usa imóveis do CAR associados a crédito subsidiado em 2020–2024. O resultado deste case usa municípios da Amazônia Legal em 2013–2023. [CPI · CAR a CAR](https://www.climatepolicyinitiative.org/wp-content/uploads/2024/12/CAR-a-CAR-As-Instituicoes-Financeiras-e-o-Credito-para-Propriedades-com-Desmatamento.pdf#page=3)
- Consulte `03_auditoria_fontes_sicor.ipynb` para os totais das duas coletas e `04_concentracao_municipal.ipynb` para o cálculo, as séries e o ranking. Os notebooks anteriores na pasta `notebooks-analise` trazem cobertura geográfica, contratos e recortes por finalidade, porte e instituição.
