# Dicionário da base analítica

Este dicionário descreve a base analítica da camada ouro (`data/ouro`): unidade, origem e definição de cada variável. A versão lida pelo código está em [`etl/ouro/dicionario.json`](etl/ouro/dicionario.json). O contrato de cada tabela da prata (tipo, nulos aceitos e regra de limpeza) está em `TABELAS`, no arquivo [`etl/prata/prata.py`](etl/prata/prata.py).

## Fontes

| Sigla | Base | Fonte original | Na Base dos Dados | Unidade |
|---|---|---|---|---|
| SICOR-OP | Sicor, operações básicas | Banco Central, dados abertos | `br_bcb_sicor` | parcela de operação |
| SICOR-COMP | Sicor, complemento com município (crédito com recurso público ou Proagro) | Banco Central | `br_bcb_sicor` | operação |
| SICOR-COD | Tabelas de códigos do Sicor (empreendimento, categoria do emitente, instituição, fonte, programa) | Banco Central | `br_bcb_sicor` | código |
| PRODES | Prodes municipal por bioma | INPE, TerraBrasilis | `br_inpe_prodes.municipio_bioma` | município × bioma × ano Prodes |
| IBGE | Diretório de municípios e lista da Amazônia Legal | IBGE | `br_bd_diretorios_brasil.municipio` | município |
| IPCA | IPCA mensal, série SGS 433 | Banco Central, SGS | não se aplica | mês |
| MDCR | Matriz de Dados do Crédito Rural (validação) | Banco Central, API Olinda | não disponível | município × mês |

Quando o BigQuery não está disponível, a inserção baixa as mesmas bases dos sites oficiais (`make rodada OFICIAL=1`).

## Universo

Entram as operações do Sicor com município identificado no complemento, emitidas de 2013 a 2023, em município da Amazônia Legal segundo o IBGE. Saem as linhas do instrumento 99 (termo de adesão ao Proagro), que não representam crédito. O universo cobre 43,8% do valor da MDCR das nove UFs no período. A perda do cruzamento é medida na tabela `cobertura` e na conciliação com a MDCR.

## Tabelas da ouro

| Tabela | Grão |
|---|---|
| `dim_municipio` | município da Amazônia Legal |
| `desmatamento_mun_ano` | município × ano Prodes |
| `credito_mun_ano` | município × ano civil × finalidade (com linha de total) |
| `credito_ref` | município × ano civil × ciclo Prodes de referência × finalidade × porte × tipo de instituição |
| `definicao` | definição de exposição |
| `exposicao` | célula de `credito_ref` × definição |
| `cobertura` | ano × dimensão × categoria |
| `recortes` | definição × ano × dimensão × categoria |
| `sensibilidade` | definição × limiar |
| `comparacao_cpi` | definição, período 2020 a 2023, em reais de julho de 2024 |
| `ipca` | mês |

## Variáveis

### Município e tempo

| Variável | Tipo | Definição | Origem (base e campo bruto) | Regra |
|---|---|---|---|---|
| `id_municipio` | texto, 7 dígitos | Código IBGE do município | SICOR-COMP `CD_IBGE_MUNICIPIO`; PRODES `id_municipio`; IBGE `id_municipio` | chave de junção entre as bases |
| `nome_municipio` | texto | Nome do município | IBGE `nome` | sem transformação |
| `sigla_uf` | texto | Sigla da UF | IBGE `sigla_uf` | caixa alta |
| `tem_prodes` | lógico | Município aparece em algum ano da série Prodes | PRODES | derivada: presença na série |
| `tem_amazonia` | lógico | Município tem área no bioma Amazônia | PRODES `bioma`, `area_total` | derivada: área no bioma maior que zero |
| `ano` | inteiro | Ano civil de emissão do crédito | SICOR-OP `DT_EMISSAO` | ano da data |
| `mes` | inteiro | Mês de emissão (tabela `ipca`: mês do índice) | SICOR-OP `DT_EMISSAO`; IPCA | mês da data |
| `ano_prodes` | inteiro | Ano final do ciclo Prodes (agosto de t−1 a julho de t) | PRODES `ano` | sem transformação |
| `ano_prodes_ref` | inteiro | Ciclo Prodes mais recente encerrado antes da emissão do crédito | derivada de `DT_EMISSAO` e do calendário Prodes | ciclo que termina em 31 de julho anterior à emissão |

### Desmatamento

| Variável | Tipo | Definição | Origem (base e campo bruto) | Regra |
|---|---|---|---|---|
| `area_municipio_km2` | decimal, km² | Área total do município | PRODES `area_total` | soma dos biomas |
| `incremento_1` | decimal, km² | Desmatamento do ciclo, todos os biomas | PRODES `desmatado` | acumulado do ano menos o do ano anterior, dentro de cada bioma, depois somado |
| `incremento_3` | decimal, km² | Desmatamento somado nos três ciclos até o ano | PRODES `desmatado` | soma de `incremento_1` em t, t−1 e t−2 |
| `incremento_amazonia` | decimal, km² | Desmatamento do ciclo só no bioma Amazônia | PRODES `desmatado`, `bioma` | mesma regra de `incremento_1`, filtrada no bioma |
| `incremento_desde_2010` | decimal, km² | Desmatamento acumulado desde 2010 | PRODES `desmatado` | soma dos incrementos de 2010 até o ano |
| `desmatamento_no_ano_km2` | decimal, km² | Desmatamento do ciclo Prodes que termina no ano civil | PRODES | `incremento_1` do ciclo t |
| `desmatamento_amazonia_no_ano_km2` | decimal, km² | Idem, só no bioma Amazônia | PRODES | `incremento_amazonia` do ciclo t |

### Crédito

| Variável | Tipo | Definição | Origem (base e campo bruto) | Regra |
|---|---|---|---|---|
| `finalidade` | texto | Custeio, investimento, comercialização ou industrialização; nula na linha de total | SICOR-OP `CD_EMPREENDIMENTO` → SICOR-COD Empreendimento, campo `FINALIDADE` | de-para pelo código |
| `total_finalidades` | lógico | Marca a linha de total do município-ano | derivada | soma de todas as finalidades |
| `porte` | texto | Pequeno, médio, grande ou outro | SICOR-OP `CD_CATEG_EMITENTE` → SICOR-COD CategoriaEmitente, campo `DESCRICAO` | classificação pelo início da descrição; repasse a cooperativa vira "outro" |
| `tipo_instituicao` | texto | Cooperativa, público, privado, financeira, outro ou sem segmento | SICOR-OP `CNPJ_IF` (8 dígitos) → SICOR-COD instituições, campo `SEGMENTO_IF` | cooperativa: segmento com "cooperativ"; público: banco público ou de desenvolvimento; privado: banco privado; financeira: sociedade de crédito |
| `valor_nominal` | decimal, R$ | Valor contratado, em reais correntes | SICOR-OP `VL_PARC_CREDITO` | soma das parcelas da célula |
| `valor_real_jul2024` | decimal, R$ | Valor em reais de julho de 2024 | `valor_nominal` e IPCA | `valor_nominal` × `fator_jul2024` do mês de emissão |
| `parcelas` | inteiro | Número de parcelas (linhas da prata) | SICOR-OP | contagem de linhas |
| `contratos` | inteiro | Número de contratos | SICOR-OP `#REF_BACEN` | contagem de referências distintas |

### Exposição

| Variável | Tipo | Definição | Origem | Regra |
|---|---|---|---|---|
| `definicao` | texto | Nome da definição de exposição | regra do estudo, tabela `definicao` | parâmetro fixo no código da ouro |
| `janela_anos` | inteiro | Ciclos Prodes somados (0 = acumulado desde 2010) | regra do estudo | 1, 3 ou 0 |
| `unidade` | texto | `km2` (absoluto) ou `km2_por_1000` (km² por 1.000 km² de área) | regra do estudo | relativo divide pela `area_municipio_km2` |
| `bioma` | texto | Biomas considerados: todos ou Amazônia | regra do estudo | escolhe `incremento_1` ou `incremento_amazonia` |
| `limiar` | decimal | Limiar inclusivo, na unidade da regra | regra do estudo | exposto quando `medida` ≥ `limiar` |
| `recente` | texto | Descrição legível do que conta como desmatamento recente | regra do estudo | texto |
| `principal` | lógico | Marca a definição principal (A-área: 1 km² por 1.000 km² no ciclo anterior) | regra do estudo | verdadeiro só para A-área |
| `medida` | decimal | Desmatamento do município no ciclo `ano_prodes_ref`, na unidade da definição | PRODES, via `desmatamento_mun_ano` | nula quando falta dado Prodes |
| `status` | texto | `exposto`, `nao_exposto`, `sem_dado` ou `fora_do_bioma` | derivada | dado ausente não é tratado como zero |

### Recortes, cobertura e preços

| Variável | Tipo | Definição | Origem | Regra |
|---|---|---|---|---|
| `dimensao` | texto | Recorte: total, finalidade, porte ou tipo de instituição | derivada | as dimensões não se cruzam entre si |
| `categoria` | texto | Categoria dentro do recorte | derivada | valores de `finalidade`, `porte` ou `tipo_instituicao` |
| `cobertura_pct` | decimal, % | Valor do grupo no universo dividido pelo valor do grupo nas nove UFs | SICOR-OP e SICOR-COMP | mede a perda do cruzamento por município |
| `ipca_pct` | decimal, % | Variação mensal do IPCA | IPCA, série SGS 433 | sem transformação; cópia em `etl/ouro/ipca_sgs_433.json` |
| `fator_jul2024` | decimal | Fator de correção até julho de 2024 | IPCA | produto de (1 + `ipca_pct`/100) dos meses seguintes até julho de 2024 |

## Conciliação com a MDCR e marts

As colunas da conciliação (`data/ouro/conciliacao/*.csv`) e das views de consumo (`data/ouro/marts.duckdb`) estão descritas nas seções `conciliacao_mdcr` e `marts` de [`etl/ouro/dicionario.json`](etl/ouro/dicionario.json). A MDCR é usada só para validar a cobertura e a exposição, não entra no cálculo principal.

## Rastreio até o dado bruto

Toda linha da prata guarda `_arquivo` (arquivo de origem) e `_lote` (lote da inserção). A bronze guarda cada carga como versão Delta, e cada snapshot Iceberg da ouro registra o commit do código que o gerou. Uma variável da ouro pode ser seguida até o arquivo baixado da fonte.

## Decisões de junção

As decisões de junção, a cobertura medida por UF e o que cada base permite responder estão em [FONTES_COBERTURA_DECISOES.md](wiki-conhecimento/docs/etl/pipeline/FONTES_COBERTURA_DECISOES.md).
