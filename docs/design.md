# Desenho técnico

## Fluxo

```mermaid
flowchart LR
  A["Sites oficiais"] --> B["Bronze HTTP"]
  C["Base dos Dados / BigQuery"] --> D["Bronze BigQuery"]
  B -. "adaptador previsto" .-> E["Contrato normalizado"]
  D -. "adaptador previsto" .-> E
  F["Amostra JSON"] --> E
  E --> G["Silver: operações integradas"]
  G --> H["Gold: município-ano e exposição por recorte"]
  H -. "publicação prevista" .-> I["Painel e mapa"]
```

Os dois caminhos de coleta são independentes. Os adaptadores previstos vão registrar a origem de cada campo e reconciliar cobertura, unidade e chaves antes de alimentar o mesmo contrato. O modo local executável começa pela amostra normalizada. No caso real, a chave do Sicor e o critério de exclusão de operações sem crédito devem ser confirmados no leiaute da fonte.

## Contrato de dados

A entrada JSON tem três listas e segue o esquema em [sample.json](../data/input/sample.json).

| Lista ou saída | Campo | Definição |
| --- | --- | --- |
| IBGE, Prodes, Sicor | `id_municipio` | Identificador IBGE de sete dígitos, em texto. Na lista IBGE, cada linha representa um município da Amazônia Legal. No Sicor, código nulo ou fora da lista sai do recorte. |
| Prodes | `ano`, `area_km2` | Ano Prodes (2010–2023) e incremento municipal em km². O adaptador deve entregar uma observação por município-ano e documentar como consolidou os recortes da fonte. Zero representa observação sem incremento. |
| Sicor | `id_operacao`, `ano` | Chave única da operação normalizada e ano da contratação (2013–2023). |
| Sicor | `valor_centavos` | Valor contratado nominal, inteiro e não negativo, em centavos de real. |
| Sicor | `finalidade`, `porte`, `tipo_instituicao` | Dimensões normalizadas. A amostra usa categorias fictícias e o adaptador real deve registrar a origem de cada classificação. |
| Silver e Gold municipal | `area_ano_km2` | Incremento no ano da contratação. O campo pode ficar vazio e não entra na exposição retrospectiva. |
| Silver e Gold municipal | `exposto_1ano`, `exposto_3anos` | Indicador de pelo menos 1 km² acumulado nos anos anteriores da janela. Exige todas as observações da janela e fica vazio se faltar alguma. |
| Gold municipal | `contratos`, `credito_centavos` | Contagem de operações deduplicadas e soma dos valores por município-ano e combinação de dimensões. A área municipal se repete entre combinações e deve ser lida uma vez por município-ano. |
| Gold exposição | `recorte`, `grupo`, `janela_anos` | Dimensão resumida, categoria dentro dela e janela da classificação. O recorte `total` reúne todos os contratos elegíveis. |
| Gold exposição | `credito_centavos`, `credito_classificado_centavos`, `credito_exposto_centavos` | Soma dos valores elegíveis, soma com classificação disponível e soma marcada como exposta. Cada dimensão é agregada separadamente. |
| Gold exposição | `cobertura`, `parcela_exposta` | Frações de 0 a 1: classificado/elegível e exposto/classificado, respectivamente. Ficam vazias quando o próprio denominador é zero. |

## Operação proposta

- Particionar as fontes por edição, ano e origem. Preservar os arquivos brutos com manifesto e checksum para permitir reprocessamento.
- Acionar o processamento quando houver nova versão das fontes. Uma revisão do ano Prodes \(t\) exige recalcular a área atual em \(t\) e a exposição até \(t+3\).
- Validar chaves duplicadas, soma de crédito por estado e ano, perdas de junção e cobertura Prodes. Comparar com a MDCR em universo e recorte compatíveis.
- Guardar as tabelas em Parquet particionado. Atualizar a referência que o painel lê após a validação do lote completo. Manter a versão anterior para recuperação.
- Registrar tempo, tamanho, qualidade e falhas nos logs do orquestrador. Alertar o responsável em caso de falha, queda material de cobertura ou atraso em relação à meta inicial de um dia útil após a disponibilidade da fonte.
