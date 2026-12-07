# Uso de IA e engenharia da base de conhecimento

Projeto PS Impacta · Crédito rural e desmatamento na Amazônia Legal · Trilha de Engenharia

O projeto usou agentes do OpenBot sob demanda para pesquisar fontes, examinar dados, planejar a análise, organizar o estudo e registrar entregas. O candidato decide o escopo final, revisa as evidências e responde pela interpretação e pela submissão. Este registro reúne o trabalho observado e o desenho proposto para manter a base de conhecimento atualizada.

[NotebookLM do projeto](https://notebook.google.com/notebook/704dce61-7af2-45c1-8279-8f59aa846cbf)

O Google solicitou login na checagem do link. O conteúdo do notebook, suas fontes importadas e a permissão de acesso de terceiros permanecem sem confirmação. A documentação do Google distingue links restritos e compartilhados e informa que o acesso ao notebook requer uma conta Google.[4]

## Como os bots foram estruturados

Cada perfil tem um objetivo, entradas, ferramentas e uma entrega esperada. No PS Impacta, os pedidos chegam pelo canal e a distribuição segue a responsabilidade de cada perfil. A divisão abaixo descreve o fluxo usado. A documentação técnica da OpenAI recomenda definir instruções e ferramentas por papel, com revisão humana em ações sensíveis. A Anthropic recomenda manter fluxos simples e combinar especialistas quando a divisão do problema ajuda a verificar o resultado.[1][2]

| Bot | Entrada e responsabilidade | Entrega registrada ou papel previsto |
| --- | --- | --- |
| Data Analyst | Enunciado, amostras, leiautes e literatura. Define universo, denominador, duas medidas de exposição e recortes. Usa análise local e organiza a documentação no Notion. | Estruturou o plano, a base de estudo e o calendário no Notion. Conferiu os códigos oficiais de garantia do Sicor. A estimativa final permanece pendente. |
| internet - search | Perguntas do case, referências do enunciado e portais oficiais. Busca documentos primários, registra os links e sinaliza lacunas. | Elaborou o material de pesquisa, o guia sobre as bases e o comparativo com a CPI. Revisou referências que estavam com verificação pendente. |
| ml engineer | Microdados Sicor, Prodes e IBGE. Examina formatos e chaves, testa extrações e prepara a integração reproduzível. | Baixou amostras, escreveu o guia das bases e documentou pendências de cobertura e classificação institucional. A integração completa é uma entrega do projeto. |
| dataagro | Requisitos da trilha de Engenharia, cronograma e dependências dos dados. Revisa prioridades e riscos técnicos. | Mapeou o caminho crítico e coordenou a preparação da base de pesquisa. |
| dataagro ps impacta | Perfil dedicado a tarefas de engenharia e análise do case sob pedido direto. | Papel de execução previsto. Os registros consultados ainda não trazem uma entrega atribuída a esse perfil. |
| Slack Orchestrator | Cronograma e canal indicados pelo candidato. Prepara a comunicação e confirma o destino. | Publicou no Slack o calendário de Engenharia depois da aprovação do candidato. |
| github e gitlab | Arquivos revisados, repositório e branch de destino. Versiona documentação e verifica o que foi publicado. | Publicou e conferiu a branch `planejamento`, com relatórios e calendário. |

A supervisão geral do time cabe ao perfil `hermes agent`. As evidências de trabalho documentado estão no [relatório de atividades](wiki-conhecimento/docs/relatorios/00_relatorio_de_atividades.md), no [plano de Engenharia](wiki-conhecimento/docs/relatorios/01_plano_trilha_engenharia.md), na [base de pesquisa](wiki-conhecimento/docs/relatorios/02_base_conhecimento_pesquisa.md) e no [guia das bases](wiki-conhecimento/docs/relatorios/04_guia_das_bases.md).

## Base de conhecimento

**O que já existe.** O GitHub guarda os documentos versionados, incluindo o [mapa dos datasets](wiki-conhecimento/docs/relatorios/03_estrutura_datasets.md). O Notion organiza a leitura, o planejamento e o calendário. O Slack comunica entregas e decisões. O NotebookLM é o espaço indicado para estudar e consultar as fontes do projeto. Resumos, mídias e respostas geradas devem registrar quais fontes foram usadas para que suas afirmações sejam conferíveis.[3][5]

**Como manter.**

1. **Catalogar.** Para cada fonte, anotar título, autoria ou órgão, URL, edição ou data-base, página ou seção, data da conferência, responsável e estado de verificação. Separar fonte primária, nota de estudo e decisão do projeto.[3][5]
2. **Verificar.** Vincular afirmações centrais ao documento original. Registrar período, unidade, numerador e denominador de cada percentual. Distinguir valor contratado, amparo do Proagro e pagamento de indenização.[5][7]
3. **Versionar.** Registrar no GitHub a mudança aprovada, a evidência e o responsável. Atualizar a cópia de estudo no Notion e conferir quais fontes o NotebookLM está consultando. O Google prevê sincronização para fontes compatíveis do Drive. A atualização deste repositório no NotebookLM segue como procedimento proposto.[3][5]
4. **Consultar.** Configurar os bots para citar o trecho usado, identificar lacunas e pedir revisão quando a decisão ultrapassar seu papel. Começar com a recuperação de documentos por tópico e verificação manual das respostas. Se o volume justificar, testar recuperação automatizada antes da geração da resposta, técnica conhecida como RAG.[1][2][6]

As questões mínimas de verificação do futuro assistente de estudo são estas.[5]

| Pergunta de teste | O que a resposta precisa demonstrar |
| --- | --- |
| O que representam os 36% da CPI? | Identificar crédito subsidiado com CAR, período do crédito e janela de desmatamento, com a fonte original.[8] |
| Qual universo o complemento municipal do Sicor cobre? | Explicar a definição de crédito rural público do BCB e apontar a seção do catálogo.[7] |
| Qual é a parcela exposta estimada pelo projeto? | Consultar um resultado reproduzível aprovado. Enquanto esse resultado estiver pendente, indicar a lacuna. |

## Registro de revisão humana

- **Material aproveitado.** A divisão do estudo por fontes e a estrutura de planejamento foram usadas na base do Notion. A importação manteve as sinalizações de itens a conferir e converteu os blocos de estudo em tarefas marcáveis. A comunicação do calendário no Slack passou pela aprovação do candidato.
- **Correção documentada.** Um mapeamento inicial sugeriu usar todo o crédito rural. A conferência do catálogo do BCB mostrou que o arquivo de operações cobre recursos públicos e privados, enquanto o complemento com município está na seção de crédito rural público. Nessa seção, a seleção inclui operações com fonte pública ou amparadas pelo Proagro. Para a análise municipal, a recomendação passou a ser delimitar o universo observável e medir a cobertura do cruzamento antes de generalizar.[7]
- **Validação pendente.** Registrar o resultado reproduzível após a integração do Sicor, do Prodes e do IBGE. Verificar o acesso do avaliador ao NotebookLM e o catálogo de fontes importadas antes de usar o notebook como evidência da entrega.[4]

## Estrutura executável

- O agente de engenharia do OpenBot organizou o pacote Python, os comandos Make e a documentação inicial. Reaproveitou os coletores HTTP e BigQuery existentes e criou uma amostra sintética e testes de integração tabular.
- O agente reproduziu localmente o aviso de depreciação na renovação do login do BigQuery, corrigiu o cálculo do horário UTC e verificou o fluxo com um teste de renovação e uma simulação do Prodes.
- A demonstração e seus totais sintéticos foram conferidos no Fedora. A revisão do candidato e a validação da integração com dados reais são etapas separadas.

## Sources

[1] https://www.anthropic.com/research/building-effective-agents — Anthropic. Building effective agents (2024)
[2] https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents — OpenAI. A practical guide to building agents
[3] https://support.google.com/gemininotebook/answer/16215270?hl=pt-pt — Google. Como adicionar ou descobrir novas fontes para seu notebook
[4] https://support.google.com/gemininotebook/answer/16322204?hl=en — Google. Use public notebooks and featured notebooks
[5] https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf — NIST. AI 600-1, Generative Artificial Intelligence Profile (2024)
[6] https://papers.nips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html — Lewis et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (2020)
[7] https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro — Banco Central do Brasil. Tabelas e Microdados do Crédito Rural e do Proagro, seções 2 e 3
[8] https://www.climatepolicyinitiative.org/pt-br/publication/car-a-car-as-instituicoes-financeiras-e-o-credito-para-propriedades-com-desmatamento — CPI/PUC-Rio. CAR a CAR (2024)
