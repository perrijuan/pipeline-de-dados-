# Mapeamento: itens do enunciado → dados → status (engenharia, 02/12)

Legenda: ✅ pronto ou confirmado · 🟡 dado disponível, ainda falta processar · 🔴 falta fonte ou decisão

| # | O que pedem | Como responder | Dados e campos | Status |
|---|---|---|---|---|
| 1 | Base município-ano 2013–2023 com valor e nº de contratos por finalidade e desmatamento anual, gerada por código | Pipeline: download → join → agregação → validação de totais | Sicor `OPERACAO_BASICA_ESTADO_<ano>` + `COMPLEMENTO` (`CD_IBGE_MUNICIPIO`) + `Empreendimento.csv` (FINALIDADE) + Prodes `tabelatxt.php` | 🟡 fontes testadas; falta baixar 2013–2022 e o complemento (454 MB) e escrever o código |
| 1 | Recorte da Amazônia Legal | Lista oficial dos 772 municípios | IBGE `Mun_Amazonia_Legal_2022.xlsx` | 🔴 o servidor do IBGE não respondeu daqui; a alternativa é a Base dos Dados ou baixar a lista à mão |
| 2 | Universo de crédito | Proposta: todo o crédito rural do Sicor (custeio, investimento, comercialização e industrialização), excluindo as linhas que não são financiamento | `CD_INST_CREDITO` = 99 é o "Termo de Adesão ao Proagro", que **não é crédito** e deve ser excluído | 🟡 decisão do candidato; a regra de exclusão já está mapeada |
| 3 | Duas definições de exposição | A: município com incremento Prodes > 0 no ano ou nos 2 anteriores (janela). B: incremento ≥ X% da área do município (limiar relativo) | Prodes `incremento<ano>` e `AreaKm2` (somados por bioma) | 🟡 as definições ficam com o Data Analyst; os campos já existem |
| 4 | Parcela exposta, evolução e recortes | Σ crédito em municípios expostos / Σ crédito total, por ano e por recorte | Finalidade: Empreendimento ✅. Porte: `CD_CATEG_EMITENTE` ✅ (2222 pequeno ≤ R$ 500 mil; 3333 médio ≤ R$ 3,5 mi; 4444 grande). Programa: 0001 Pronaf, 0050 Pronamp ✅. Instituição: `CNPJ_IF` | 🔴 tipo de instituição sem de-para (público, privado ou cooperativa) |
| 5 | Confronto com a CPI (36%) | Recortar o nosso resultado para o **crédito subsidiado** e para os anos de 2020–2023, chegando o mais perto possível do universo da CPI, e explicar as diferenças restantes (imóvel vs. município, desmatamento desde 2009 vs. janela recente) | `CD_FONTE_RECURSO` e `CD_PROGRAMA` definem o subsidiado (a regra precisa ser definida) | 🟡 falta a regra de "subsidiado" |
| 6 | Interpretação cautelosa | Texto com base na literatura (Assunção 2020; Ruggiero 2026; Faria 2025) | — | pesquisa e candidato |

## Proagro (aprofundamento sugerido)
O Proagro é um seguro público que paga o crédito de custeio quando o produtor perde a safra. Ele pode render bons insights porque:
- mostra se o crédito exposto também é **segurado com dinheiro público**, ou seja, se o risco do crédito em municípios com desmatamento está sendo transferido ao Tesouro;
- permite comparar a adesão ao Proagro entre municípios expostos e não expostos, por porte (o Pronaf tem o Proagro Mais).

Dados já localizados:
- `CD_TIPO_SEGURO` em cada operação. Na Amazônia Legal em 2023: código 9 = 233 mil operações e R$ 75,9 bi; código 3 = 9,4 mil operações e R$ 13,3 bi; códigos 1 e 2 = cerca de 2,4 mil operações e R$ 0,2 bi. **O significado de cada código não foi confirmado** (a tabela TipoSeguro do BCB não foi encontrada); o provável é 9 = sem seguro.
- `VL_ALIQ_PROAGRO`: alíquota do Proagro na operação.
- `CD_INST_CREDITO` = 99: termos de adesão ao Proagro.

Ainda falta: os dados de **coberturas pagas** (sinistros) do Proagro por município. Não estão nos arquivos brutos que testei; é preciso procurar no BCB (dados do Proagro) ou na Base dos Dados.

Custo para o cronograma: baixo, se usarmos só `CD_TIPO_SEGURO` e `VL_ALIQ_PROAGRO` (cerca de meio dia, depois do item 4). Os sinistros só entram se a fonte aparecer até 05/12.

## Ordem de engenharia sugerida
1. Hoje (02/12): baixar o Sicor 2013–2023 e o complemento; fazer o join; medir as operações sem município; validar os totais por UF e ano.
2. 03/12: Prodes no formato longo e lista da Amazônia Legal; montar a base município-ano.
3. 04/12: de-para das instituições (IF.data ou classificação manual dos maiores CNPJs) e regra de "subsidiado".
4. Depois do painel v1: colunas do Proagro (`tem_proagro`, valor segurado) na base.
