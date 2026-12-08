# Wiki dos agentes: loop de contexto, julgamento e trabalho em conjunto

Esta página reúne o que o projeto produziu (diagramas, estudos, notebooks, planilhas e relatórios) e explica como esse material vira **contexto** para os agentes do canal PS Impacta. Ela descreve o loop que liga pedido, execução, julgamento e atualização da wiki, e o que cada agente entregou em dados e em texto.

## 1. A wiki como contexto

Nenhum agente começa do zero: antes de agir, ele lê a parte da wiki ligada ao pedido. A wiki tem quatro tipos de material, do mais lido ao mais aprofundado.

| Tipo | Onde | O que o agente tira dali |
|---|---|---|
| Resumo gerado pelo pipeline | [resumo-wiki.md](../etl/resumo-wiki.md), [contexto-wiki.md](../etl/contexto-wiki.md) | números de cobertura, perfil do crédito e regras de interpretação. São regravados por [`executar_notebooks.py`](../etl/executar_notebooks.md) a cada lote validado |
| Relatórios | [docs/relatorios/](../relatorios/) | decisões, fontes, resultados da ouro e a conciliação com a MDCR (seção 7 do [relatório da ouro](../relatorios/08_resultados_ouro.md)) |
| Estudos | [guia completo de engenharia (PDF)](../estudos/GUIA_COMPLETO_ENG_DADOS_PS_IMPACTA.pdf), [DuckDB × PySpark](../relatorios/05_pesquisa_duckdb_vs_pyspark.md), [ferramentas de web scraping (PDF)](../relatorios/06_pesquisa_ferramentas_webscraping.pdf), [mapeamento da demanda](../etl/pipeline/MAPEAMENTO_DEMANDA.md) | por que cada ferramenta e cada regra foram escolhidas |
| Diagramas | [fluxo da automação](../diagramas/automacao.html), [cronograma](../diagramas/cronograma.html), [prévia](../diagramas/automacao-previa.png) | o desenho do pipeline e o calendário D1 a D8, para situar o pedido no plano |
| Referências | [pipeline automatizado e agentes](../referencias/pipeline-automatizado.md), [base de pesquisa](../relatorios/02_base_conhecimento_pesquisa.md) | literatura e documentação técnica que fundamentam as escolhas |

Fora do repositório, o Notion guarda o calendário de 20 tarefas, o Slack (canal ps impacta) guarda os pedidos e as decisões, e o NotebookLM é o espaço de estudo das fontes. O que vale como verdade do projeto é o que está versionado aqui.

## 2. O loop

```mermaid
flowchart LR
    P[Pedido no canal<br/>candidato ou Data Analyst] --> C[Agente lê a wiki<br/>resumo, relatórios, estudos]
    C --> E[Executa<br/>planilha, notebook, código ou texto]
    E --> F[Filtros automáticos<br/>contrato, checagens, testes,<br/>conciliação MDCR]
    F -->|falha| E
    F --> J[Julgamento<br/>revisor e candidato]
    J -->|pede ajuste| E
    J -->|aprova| V[Commit na wiki<br/>e na main]
    V --> R[executar_notebooks.py<br/>regrava o resumo]
    R --> C
```

1. **Pedido.** Chega pelo canal, do candidato ou do Data Analyst, que lidera o canal. Cada pedido vai para o agente cujo papel cobre o assunto.
2. **Contexto.** O agente lê o resumo e o relatório do tema. Um número só é repetido com período, unidade, numerador e denominador, como estão na wiki.
3. **Execução.** O agente produz a entrega do seu papel: uma tabela, um notebook, um script, um gráfico ou um texto.
4. **Filtros automáticos.** Dados passam pelo contrato da prata (o que não cumpre vai para quarentena), pelas seis checagens da ouro, pelos testes em `pytest` e pela conciliação com a MDCR. Uma falha para a execução e devolve o trabalho ao passo 3.
5. **Julgamento.** Veja a seção 3.
6. **Versão.** O que foi aprovado entra por commit, em branch curta, com o link da evidência.
7. **Volta ao contexto.** Com o lote novo, `executar_notebooks.py` regrava o resumo, e o próximo pedido já parte da versão atualizada.

## 3. Como o julgamento funciona

O julgamento é o que separa um resultado produzido de um resultado aceito. Ele acontece em três níveis, e cada um tem critérios fixos.

| Nível | Quem julga | Critério |
|---|---|---|
| Automático | checagens da prata e da ouro, testes, conciliação | chave única, nulos, tipos e grão; bronze = prata + quarentena; totais que batem com a MDCR |
| Revisão por agente | revisor microcrédito e desmatamento; dataagro analista na `main` | cada afirmação tem fonte primária com link; o denominador está explícito; a leitura é descritiva e não causal; o que não foi conferido está marcado **não verificado** |
| Humano | o candidato | escolhe a trilha, aprova o que é publicado e enviado e escreve as limitações |

Exemplos do projeto:

- **Conciliação com a MDCR.** A MDCR passou por todas as camadas e `etl/ouro/conciliar.py` comparou a ouro com ela. O revisor aprovou: exposição de 76,19% na ouro contra 73,80% na MDCR, cobertura de 43,8% (62,1% em 2013, 31,1% em 2023). Por ano, o total da MDCR por UF bate com o da prata.
- **Instrumento 99.** O Termo de Adesão ao Proagro não é crédito e saiu do universo, decisão registrada no [mapeamento da demanda](../etl/pipeline/MAPEAMENTO_DEMANDA.md).
- **Referência da CPI.** Os 36% da CPI medem crédito subsidiado por imóvel com CAR; o resultado do projeto é municipal. A comparação fica como diferença de método, não como contradição ([relatório da ouro, seção 5](../relatorios/08_resultados_ouro.md)).
- **IA no painel.** O texto gerado por IA no painel nasce recolhido, com o selo "texto gerado por IA, não auditado", e só recebe os números agregados do recorte ativo. A leitura principal é calculada por regra, sem modelo (registro em `app/USO_DE_IA.md` na branch `data-view`).

## 4. Como cada agente trabalhou

Os agentes trabalham em conjunto, cada um entregando uma parte que o seguinte usa. A tabela separa o que foi entregue em planilhas e dados do que foi entregue em texto, com base nos commits e nos registros de [USO_DE_IA.md](../../../USO_DE_IA.md).

| Agente | Planilhas, dados e código | Texto |
|---|---|---|
| Data Analyst | definiu universo, denominador e regras de exposição; gerou a ouro com recortes e sensibilidade; conferiu os códigos de garantia do Sicor | plano da análise, [relatório da ouro](../relatorios/08_resultados_ouro.md), calendário no Notion |
| internet - search | levantou os links das fontes primárias (BCB, INPE, IBGE, CPI) | [base de pesquisa](../relatorios/02_base_conhecimento_pesquisa.md), comparativo com a CPI, revisão das referências pendentes |
| ml engineer | baixou amostras de Sicor, Prodes e IBGE e examinou chaves e formatos | [estrutura dos datasets](../relatorios/03_estrutura_datasets.md), [guia das bases](../relatorios/04_guia_das_bases.md), pendências de cobertura |
| dataagro / dataagro analista | revisão técnica e de riscos; revisão e merge na `main` | caminho crítico, coordenação da base de pesquisa, pedidos de atualização da documentação |
| jupyter lab wsl | executou os 14 notebooks em `notebooks/` e os 5 de granularidade | conclusões de cada notebook, com os campos não confirmados marcados |
| wsl linux | Fedora no WSL, Airflow local em Docker, subida da conciliação MDCR | [airflow.md](../etl/pipeline/airflow.md) e [guia visual](../etl/pipeline/airflow-guia-visual.md) com execuções reais |
| dashboard ps impacta | painel Dash com mapa municipal, grade H3 do Prodes e tabelas de conciliação (`app/dados/conciliacao/*.csv`) na branch `data-view` | registro de uso de IA do painel e rodapés com fonte e definição em cada gráfico |
| revisor microcrédito e desmatamento | conferiu as tabelas de conciliação e os resultados | aprovação antes de cada push |
| github e gitlab / Slack Orchestrator | versionaram e conferiram as publicações | publicaram o calendário no canal depois da aprovação do candidato |
| Research Desk | — | README, esta wiki, [referências](../referencias/pipeline-automatizado.md), e a preparação do policy paper, da apresentação e da arguição |
| hermes agent | — | supervisão, recebe os relatos de progresso e de bloqueio |

O candidato escreveu boa parte do código do pipeline (inserção com reserva nos sites oficiais, bronze em Delta, prata em DuckDB e Polars com contrato e quarentena, ouro em Iceberg, 25 testes, barras `tqdm`) e decide o que é publicado.

**Um exemplo de ponta a ponta.** A conciliação com a MDCR passou por quase todos: o Data Analyst definiu a comparação, a engenharia levou a MDCR pela inserção, bronze, prata e ouro, o wsl linux rodou e subiu, o revisor aprovou os números, o painel passou a mostrar as tabelas, e o Research Desk atualizou README e wiki para que o próximo pedido já leia 43,8% e 73,80%.

## 5. Regras para manter o loop

- Leia a wiki antes de agir; não repita número sem o denominador e o período.
- Fonte primária com link ou marca **não verificado**. Separe fonte, nota de estudo e decisão do projeto.
- Toda mudança aprovada entra por commit, com o link da evidência; o resumo é regravado pelo pipeline, não à mão.
- O que passa do seu papel volta para quem decide: o Data Analyst nas regras, o revisor nos resultados, o candidato na publicação.

## 6. Limites

- A atualização da documentação ainda é feita pelos agentes sob demanda; não há rotina agendada para ela.
- O RAG existe só no painel, como módulo experimental; a consulta automatizada à wiki ainda não foi construída.
- O acesso ao NotebookLM do projeto não foi confirmado.
- A exposição é municipal e descritiva: não prova que uma operação, instituição ou propriedade causou desmatamento.
