# 03 · Onde tomar cuidado (armadilhas reais do case)

Os números abaixo foram obtidos rodando o `consultas.py` (Apêndice F do guia completo) nos dados locais (nove UFs da Amazônia Legal, 2013–2023). Marcamos **[medido]** quando você pode reproduzir e **[relato]** quando vem de outra tarefa do canal e eu não refiz.

## A. Universo de crédito
1. **Termo de Adesão ao Proagro não é crédito.** `id_instrumento_credito = 99`. Exclua e documente. Atenção: no Parquet o código vem sem zero à esquerda (`5`, não `05`); use `try_cast(... AS INTEGER)`.
2. **Município só existe para recursos públicos.** A tabela de complemento traz o município. Parcela do valor localizada na Amazônia Legal **[medido]**: 61,6% (2013) → 30,5% (2023). Se não reportar essa perda ao lado do resultado, o leitor acredita que 100% foi analisado.
3. **Denominador = crédito *classificável*** (município da Amazônia Legal **com** dado Prodes). Não divida pelo total do Sicor.
4. **Parcela ≠ contrato.** Um contrato (`id_referencia_bacen`) tem várias parcelas (`numero_ordem`). Para “número de contratos” use `count(DISTINCT id_referencia_bacen)`.
5. **Valores nominais.** Crédito de 2013 e de 2023 não são comparáveis sem deflacionar (ex.: IPCA). Diga explicitamente que a série é nominal.
6. **Fonte de recurso e programa mudam o universo** (público × livre; Pronaf, Pronamp…). Defina o universo antes de calcular.

## B. Chaves e JOINs
7. **Chave composta.** A chave é (`ano_emissao`, `id_referencia_bacen`, `numero_ordem`) **[medido]**: 2.514.059 operações e 1.878.718 linhas de complemento, ambas sem duplicidade. Se juntar só por `id_referencia_bacen`, você multiplica valores.
8. **Teste de fan-out depois de cada JOIN:** soma antes = soma depois (ex 3 deu R$ 445,2 bi nos dois lados, diferença de centavos por arredondamento).
9. **Códigos são texto.** `id_municipio` tem 7 dígitos e deve ser `VARCHAR`; `id_instrumento_credito`, categorias, programas e CNPJs também (nas tabelas de apoio vêm com zero à esquerda, como `"01"`, e no Parquet sem, como `5`). Ler como número ou comparar texto com formatos diferentes faz o JOIN falhar em silêncio. Padronize (zero à esquerda) ou compare por `try_cast`.
10. **Municípios: 773 no IBGE/Amazônia Legal, 772 com Prodes [medido].** Um município sem linha no Prodes é *dado ausente*, não desmatamento zero. Mantenha `NULL` e exclua do denominador.
11. **Biomas.** A Amazônia Legal inclui Cerrado e Pantanal em parte dos municípios. O Prodes da Base dos Dados tem uma linha por (município, bioma). Some os biomas **ou** filtre `bioma = 'Amazônia'` e documente a escolha (resultados mudam).

## C. Prodes e exposição
12. **`desmatado` é acumulado.** O incremento do ano = diferença para o ano anterior (por município e bioma). O arquivo original do INPE traz `incrementoAAAA`; no município testado (Alta Floresta D’Oeste) os dois **batem em todos os anos 2011–2023 [medido]**. Primeiro valor da série (2010) não tem incremento.
13. **Janela de 3 anos só a partir de 2014**, porque a série Prodes usada começa em 2010 **[medido nos notebooks]**. Não preencha com zero.
14. **Calendário.** Prodes: ano agosto–julho. Crédito: data de emissão (ano civil). Escreva a regra (ex.: crédito em *t* ↔ ano Prodes *t−1*) e teste outra.
15. **Limiar de 1 km² satura.** Em 2023, exposição de **90,8%** com 1 km² e **97,4%** com 0,1 km²; cai para 71,7% (5 km²), 60,3% (10), 37,7% (25) e 18,4% (50) **[medido, ex 7]**. Uma medida que quase todos cumprem discrimina pouco: por isso o case pede definição alternativa (relativa à área do município também).
16. **Município grande ≠ município pequeno.** Limiar absoluto favorece municípios grandes; teste limiar relativo (`incremento / area_total`).

## D. Fontes e reconciliação
17. **Base dos Dados × original do BCB.** Em 2023 as diferenças por UF ficaram entre 0% e −0,26% **[medido, ex 8]**. Outra tarefa do canal relatou diferença anual de até 0,44% (2022) **[relato, não refiz]**. A causa é desconhecida: registre, não “conserte” em silêncio.
18. **MDCR (Matriz de Dados do Crédito Rural)** é a conferência de totais por município recomendada e **ainda está pendente** no projeto. Sem ela, não afirme “totais validados”.
19. **Estban é saldo, Sicor é fluxo.** Não compare os dois como se fossem a mesma coisa.

## E. Interpretação (requisito 6)
20. **Falácia ecológica.** Município exposto não quer dizer que *aquele* crédito financiou *aquele* desmatamento. A medida é descritiva.
21. **Não compare direto com a CPI (36%).** Universo diferente (crédito subsidiado com CAR identificado), unidade diferente (imóvel × município), período diferente (2020–2024 × 2013–2023) e desmatamento diferente (desde 2009 × anual recente).
22. **Literatura causal** (Assunção et al.) usa desenho quase-experimental; seu trabalho **não** o faz. Diga “o que permite e o que não permite afirmar”.

## F. Engenharia e entrega
23. **Reprodutibilidade:** versões fixadas (`pyproject.toml`), semente/ordem fixa, saída idêntica em duas execuções.
24. **Segredos e dados:** nenhuma credencial do GCP, nenhum microdado no repositório. Somente agregados.
25. **BigQuery:** sempre filtro de ano + `dry_run` + `maximum_bytes_billed`. `LIMIT` não reduz custo.
26. **Memória:** os Parquet somam GBs. Use DuckDB (lê direto do disco, só as colunas pedidas) em vez de carregar tudo no pandas.
27. **Valide você mesmo.** O arguidor vai perguntar “como você sabe que está certo?”. Tenha pronta a lista de testes (módulo 5).

## Tabela rápida: sintoma → causa provável
| Sintoma | Causa provável |
|---------|----------------|
| Total depois do JOIN maior que antes | chave não é única (fan-out) |
| Muitos municípios sem Prodes | código lido como número / zero à esquerda; ou município fora do bioma |
| Exposição ≈ 100% sempre | limiar baixo demais (saturação) |
| Série que “cai” de 2013 a 2023 | cobertura de município caiu (item 2), não o crédito |
| Acentos quebrados | CSV em latin-1 lido como UTF-8 |
| Número do painel ≠ do relatório | duas versões de cálculo; centralize em uma função/consulta |
