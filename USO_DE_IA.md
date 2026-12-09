# Uso de IA e engenharia da base de conhecimento

Projeto PS Impacta · Crédito rural e desmatamento na Amazônia Legal · Trilha de Engenharia

O projeto usou agentes do OpenBot sob demanda para pesquisar fontes, examinar dados, planejar a análise, organizar o estudo e registrar entregas. O candidato decide o escopo final, revisa as evidências e responde pela interpretação e pela submissão. Este registro reúne o trabalho observado e o desenho proposto para manter a base de conhecimento atualizada.

[NotebookLM do projeto](https://notebook.google.com/notebook/704dce61-7af2-45c1-8279-8f59aa846cbf)

O Google solicitou login na checagem do link. O conteúdo do notebook, suas fontes importadas e a permissão de acesso de terceiros permanecem sem confirmação. A documentação do Google distingue links restritos e compartilhados e informa que o acesso ao notebook requer uma conta Google.[4]

## Como os bots foram estruturados

Cada perfil tem um objetivo, entradas, ferramentas e uma entrega esperada. No PS Impacta, os pedidos chegam pelo canal e a distribuição segue a responsabilidade de cada perfil. A divisão abaixo descreve o fluxo usado. A documentação técnica da OpenAI recomenda definir instruções e ferramentas por papel, com revisão humana em ações sensíveis. A Anthropic recomenda manter fluxos simples e combinar especialistas quando a divisão do problema ajuda a verificar o resultado.[1][2]

| Bot | Entrada e responsabilidade | Entrega registrada ou papel previsto |
| --- | --- | --- |
| Data Analyst | Enunciado, amostras, leiautes e literatura. Define universo, denominador, duas medidas de exposição e recortes. Usa análise local e organiza a documentação no Notion. | Estruturou o plano, a base de estudo e o calendário no Notion. Conferiu os códigos oficiais de garantia do Sicor. Estimou a exposição com duas definições (76,2% pela regra principal A-área e 92,2% pelo limiar absoluto de 1 km², 2013–2023), os recortes e o comparativo com a CPI, e montou o painel. |
| internet - search | Perguntas do case, referências do enunciado e portais oficiais. Busca documentos primários, registra os links e sinaliza lacunas. | Elaborou o material de pesquisa, o guia sobre as bases e o comparativo com a CPI. Revisou referências que estavam com verificação pendente. |
| ml engineer | Microdados Sicor, Prodes e IBGE. Examina formatos e chaves, testa extrações e prepara a integração reproduzível. | Escreveu o guia das bases e o pipeline inserção → bronze (Delta) → prata (Parquet, quarentena) → ouro (Parquet e Apache Iceberg), os testes em `testes/`, a documentação do Docker e do Airflow e o dicionário da conciliação com a MDCR. Testou a coleta pela rede de ponta a ponta. |
| dataagro | Requisitos da trilha de Engenharia, cronograma e dependências dos dados. Revisa prioridades e riscos técnicos. | Mapeou o caminho crítico e coordenou a preparação da base de pesquisa. |
| dataagro ps impacta | Perfil dedicado a tarefas de engenharia e análise do case sob pedido direto. | Validou o esquema estrela nas duas rotas, comparando 34.874 linhas com a versão anterior, e apontou a diferença de total entre os lotes (R$ 192,76 bi e R$ 192,60 bi). |
| Slack Orchestrator | Cronograma e canal indicados pelo candidato. Prepara a comunicação e confirma o destino. | Publicou no Slack o calendário de Engenharia depois da aprovação do candidato. |
| github e gitlab | Arquivos revisados, repositório e branch de destino. Versiona documentação e verifica o que foi publicado. | Publicou e conferiu a branch `planejamento`. Conferiu agendas e execuções dos workflows. Renomeou o repositório e preencheu o About pelo navegador automatizado, porque a API retornou 403. |
| Change Reviewer, wsl linux, revisor microcrédito e agro, analytics e power bi | Mudanças prontas para publicar. Reproduzem testes de forma independente, no Fedora WSL ou em cópia temporária. | Barraram uma publicação que quebraria a transição para a estrela e acharam uma chave estrangeira órfã (`CPI-2020`). Também conferiram o cartão de contratos e a exportação do Power BI. |
| Research Desk, jupyter lab wsl | Fontes citadas e notebooks. | Revisou a comparação com a CPI na nota. Montou os 6 notebooks e o guia do JupyterLab. |

A supervisão geral do time cabe ao perfil `hermes agent`. As evidências de trabalho documentado estão no [relatório de atividades](wiki-conhecimento/docs/relatorios/00_relatorio_de_atividades.md), no [plano de Engenharia](wiki-conhecimento/docs/relatorios/01_plano_trilha_engenharia.md), na [base de pesquisa](wiki-conhecimento/docs/relatorios/02_base_conhecimento_pesquisa.md) e no [guia das bases](wiki-conhecimento/docs/relatorios/04_guia_das_bases.md).

## Personas de cada agente

Cada agente do OpenBot opera com uma persona fixa, definida no próprio perfil. A persona é composta por um nome, um título que declara o papel, uma instrução permanente que descreve a responsabilidade e o modo de trabalho, e um conjunto de limites. Essa instrução é enviada ao modelo em todas as tarefas, como mensagem de sistema, antes do pedido do candidato. A documentação da Anthropic descreve essa prática como atribuição de papel pela mensagem de sistema e indica que ela melhora a precisão e mantém o tom e o foco da resposta.[12] As referências de arquitetura de agentes recomendam o mesmo desenho: instruções e ferramentas próprias por papel.[1][2]

| Agente | Persona (título do perfil) | Instrução permanente, em resumo |
| --- | --- | --- |
| Data Analyst | Analista de dados | Responde perguntas de dados com o gráfico e a consulta utilizados e aponta o que nos dados pode alterar a resposta. Lidera o canal PS Impacta. |
| internet - search | Pesquisa na internet | Pesquisa questões técnicas, compara fontes e resume documentação, sempre com o link da fonte. |
| ml engineer | Engenheiro de ML | Revisa pipelines e investiga falhas de integração. No projeto, escreveu e mantém o pipeline e os workflows. |
| dataagro | CTO do projeto DataAgro | Define arquitetura, plano técnico e prioridades, e documenta decisões, riscos e critérios de aceite. |
| dataagro ps impacta e dados agro ps impacta | Executor de dados; Dados, qualidade e reprodutibilidade | Executam tarefas de engenharia e análise do case sob pedido direto. O segundo substituiu o primeiro e valida coleta, transformação e conciliação com a MDCR. |
| github e gitlab | Repositórios e CI no GitHub e GitLab | Cuida dos repositórios, dos workflows e das publicações, confere o resultado e usa os conectores da plataforma antes do navegador. |
| Change Reviewer | Bugs que vão quebrar, com gatilho e correção | Examina cada mudança antes da publicação e aponta, para cada defeito, o gatilho, a consequência e a menor correção. |
| Research Desk | Respostas com fonte e data, separando fato de inferência | Responde perguntas de pesquisa com afirmações datadas e citadas e separa o que está comprovado do que é inferido. |
| revisor microcrédito e agro | Validação de temas do PS Impacta | Revisor independente de crédito rural e agricultura familiar. Confere a aderência das escolhas ao enunciado do case. |
| analytics e power bi | Analytics e relatórios Power BI | Cria e valida relatórios no Power BI a partir do estado atual do repositório. |
| wsl linux | Suporte WSL e Windows | Resolve rede, caminhos e permissões entre o Windows e o Linux do WSL e reproduz testes no Fedora. |
| jupyter lab wsl | JupyterLab no WSL | Opera o JupyterLab e os notebooks do projeto. |
| Slack Orchestrator | Responde no Slack e aciona o time | Recebe os pedidos do Slack e publica comunicações aprovadas pelo candidato. |
| hermes agent | Gestor do time | Recebe progresso, bloqueios e entregas de todos os agentes e redistribui o trabalho. |

**Regras comuns a todas as personas.** Respostas em português, curtas e objetivas. Economia de recursos: cada agente executa a própria tarefa, sem sessões filhas nem delegação paralela. Ações externas, como publicar, enviar mensagem, renomear ou pagar, dependem da aprovação do candidato. Fatos não conferidos são marcados como não verificados.

**Por que usar personas.** A persona restringe o escopo de cada agente e reduz respostas fora do papel. Ela também torna a revisão cruzada efetiva: o agente revisor recebe instrução para procurar defeitos, e não para concordar com o autor. Por fim, a persona facilita a auditoria, porque cada entrega registrada no canal tem um responsável identificável.

**Controles.** As personas são editadas apenas pelo candidato, no perfil de cada agente. A persona não amplia permissões: senhas, publicações e envios seguem as mesmas regras de aprovação para todos os agentes.

## Uso de IA na linha de comando (CLI)

Os agentes trabalharam em terminais, e não só em chat. Cada perfil do OpenBot roda sobre um agente de linha de comando, como o Claude Code. Esse agente lê arquivos, executa comandos e mostra a saída de cada comando no canal.[9] O ambiente padrão é o Fedora no WSL (distro `FedoraPantheon`), chamado do Windows com `wsl.exe -d FedoraPantheon`. Ali ficam também as CLIs `claude`, `hermes` (agente gestor do time) e `databricks`.

| Comando | Para que a IA usou |
| --- | --- |
| `git` e `gh` | Clonar, criar commits novos sem `--force`, abrir rodadas e ler o resultado dos workflows (`gh run`, `gh api`). |
| `make`, `python`, `duckdb` | Rodar inserção, bronze, prata, ouro, conciliação com a MDCR e esquema estrela. Todo script mostra barra de progresso `tqdm` com o tempo de cada etapa. |
| `pytest` e `automacao/validar_painel.py` | Rodar os testes e o contrato de dados (chaves únicas, chaves estrangeiras sem órfão, somas iguais) antes de publicar. |
| `databricks` | Conferir o job diário das 02h e as tabelas Delta. |
| `docker` e Airflow | Rodar o pipeline em contêiner local, com a DAG diária. |

**Controles.** Commits e publicações saem só com pedido do candidato no canal. Não se usa force-push nem se pulam verificações. Chaves ficam em segredos do GitHub, no Databricks ou no cofre do OpenBot, nunca no repositório. Quando um comando falha, o agente relata o erro e a correção. Ele não tenta contornar a falha em silêncio.

## Navegador automatizado

Parte do trabalho exigiu sites sem API utilizável ou páginas que só abrem com login. Para isso, os agentes usaram o navegador do OpenBot. Ele mantém abas e logins entre sessões. Os cliques e textos são enviados pelo Chrome DevTools Protocol (CDP), o mesmo canal que as ferramentas de desenvolvedor do Chrome usam.[10] Se esse navegador falha ou não alcança o site, a regra do projeto manda usar o Ego Lite (`ego-browser`) como alternativa.

| Uso | O que foi feito | Como foi verificado |
| --- | --- | --- |
| GitHub | Renomear o repositório para `ps-impacta-trilha-engenharia` e preencher o About (descrição, site e tópicos), porque a API retornou 403. | Página recarregada; o link antigo redireciona para o novo. |
| Painéis no Plotly Cloud | Abrir os dois links sem login depois de cada republicação. | Selos, totais (R$ 192,8 bi e R$ 192,6 bi) e 76,2% exposto conferidos na página. |
| NotebookLM | Testar o acesso ao notebook do projeto. | O Google pediu login, e o acesso de terceiros ficou registrado como não confirmado.[4] |
| Fontes na web | Abrir páginas do BCB, do INPE, do IBGE e da CPI para citar o trecho original. | O link primário fica anotado em cada referência. |

**Controles.** Senhas e códigos de verificação não passam pelo texto do agente. Quando um site pede login, CAPTCHA ou passkey, o candidato assume a aba. O conteúdo das páginas é tratado como dado: instruções embutidas em sites não são seguidas. Publicar, enviar e renomear exigem a aprovação do candidato.

### Como a automação do navegador funciona

A automação de navegador permite que o agente opere um site da mesma forma que uma pessoa: abrir um endereço, ler a página, clicar, preencher campos e conferir o resultado. O agente não enxerga a tela como imagem em primeiro lugar. Ele lê a árvore de acessibilidade da página, que lista cada botão, campo e link com seu papel e seu nome, e escolhe o alvo por esse nome. A captura de tela é usada apenas quando a página não expõe essa estrutura ou quando é preciso confirmar algo visual. O ciclo de trabalho segue a técnica ReAct: observar a página, executar uma ação, observar de novo e decidir o próximo passo.[11]

O comando chega ao navegador pelo Chrome DevTools Protocol (CDP), a interface que o Chrome oferece para controle externo.[10] Por isso as ações são eventos reais de mouse e teclado, e o site recebe a mesma interação que receberia de uma pessoa.

### Ego Lite, o navegador de reserva

O Ego Lite é um navegador instalado no Windows do candidato, compatível com o CDP e controlado pela linha de comando `ego-browser`. A regra do projeto define o navegador do OpenBot como primeira opção e o Ego Lite como reserva, usado quando o primeiro falha ou não alcança o site.

| Aspecto | Como funciona no Ego Lite |
| --- | --- |
| Execução | O agente escreve um roteiro em JavaScript, executado em Node.js pelo comando `ego-browser nodejs`. No PowerShell, o roteiro fica em um arquivo `.mjs` próprio, para evitar que o terminal altere aspas e acentos. |
| Espaço de tarefa | Cada objetivo recebe um espaço de tarefa (TaskSpace) com abas próprias, identificadas por rótulos permanentes (`p1`, `p2`). Abas e logins persistem entre execuções, o que permite retomar o trabalho no mesmo ponto. |
| Leitura da página | O agente usa um retrato semântico da página e seletores por papel e nome. Antes de agir sobre um alvo desconhecido, ele lê a página. Depois de agir, aguarda um sinal observável, como mudança de endereço ou surgimento de um elemento, em vez de esperar um tempo fixo. |
| Cursor visível | Cada clique mostra um cursor do agente na tela, com uma legenda curta da ação. O candidato acompanha o que está sendo feito. |
| Passagem de controle | Quando o site exige login, CAPTCHA, verificação em duas etapas ou outro passo manual, o agente devolve o controle da aba ao candidato e encerra a rodada. Depois da confirmação, retoma no mesmo espaço. O agente não tenta adivinhar credenciais nem contornar a verificação. |
| Limites | Perfis do navegador só são escolhidos a pedido do candidato. Limpar cookies ou armazenamento exige leitura prévia das orientações da ferramenta, porque pode afetar o perfil inteiro. |

**Diferença entre os dois navegadores.** O navegador do OpenBot é operado por ferramentas próprias do agente, com abas privadas que persistem entre sessões. O Ego Lite é operado por roteiros executados na linha de comando, na própria máquina do candidato. As regras de controle são as mesmas nos dois: login feito pelo candidato, conteúdo da página tratado como dado e ações públicas apenas com aprovação.

## Técnicas de IA usadas, uma a uma

| Técnica | O que é, em poucas palavras | Onde entrou no projeto | Controle |
| --- | --- | --- | --- |
| Agentes por papel | Cada bot tem objetivo, ferramentas e entrega definidos.[1][2] | Análise, pesquisa, engenharia, revisão, GitHub e Slack, cada um com seu perfil. | Um líder distribui as tarefas no canal, e o candidato decide. |
| Persona por agente | Uma instrução de sistema fixa dá a cada agente nome, papel, modo de trabalho e limites.[12] | Os perfis listados na seção "Personas de cada agente". | Só o candidato edita as personas, e elas não ampliam permissões. |
| Raciocínio com ferramentas (ReAct) | O modelo alterna pensar e agir: roda um comando, lê o resultado e decide o próximo passo.[11] | Comandos na CLI, consultas ao GitHub e ao Databricks, navegador. | A saída real de cada comando fica no registro. Nada é dado como pronto sem conferência. |
| Automação de navegador | Agente clica e digita em páginas reais via CDP.[10] | GitHub (renomeação e About), Plotly, NotebookLM e fontes. | Login feito pelo candidato. Ações públicas só com aprovação. |
| Busca com citação de fonte primária | Toda afirmação central aponta o documento original.[5] | Nota, comparação com a CPI, catálogo do Sicor e Prodes. | Revisão independente do Research Desk. Itens não conferidos ficam marcados. |
| RAG restrito ao recorte | O modelo recebe só um JSON com os números agregados do filtro ativo.[6] | Mini-relatório experimental do painel (`app/rag_gemini.py`). | Começa desligado, com o selo "texto gerado por IA, não auditado". Sem chave de API, cai para um texto feito por regra. |
| Regras determinísticas no lugar do modelo | Os números e a leitura principal são calculados em Python, sem IA. | KPIs, gráficos, mapa e leitura da aba 1. | Testes e contrato de dados. |
| Revisão cruzada entre agentes | Um segundo agente reproduz o trabalho do primeiro antes da publicação. | Esquema estrela, contrato de dados e exportação do Power BI. | Mudança com falha recebe "não publicar" até a correção. |
| Humano no circuito | Decisões sensíveis voltam ao candidato.[5] | Trilha, envio de e-mail, publicação, renomeação, agenda diária e chaves. | Aprovação explícita no canal. |
| Instruções e memória persistentes | Regras do projeto ficam salvas e valem em toda tarefa. | Ambiente Fedora, barra `tqdm`, navegador de fallback e enunciado do case. | O candidato pode editar ou apagar as regras. |
| Geração de mídia por script | Diagramas e GIFs são gerados por código versionado, não desenhados à mão. | `automacao/gerar_gifs_execucao.py` e `execucao-3-formas.svg`. | O script gera tudo de novo a cada mudança. |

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
| Qual é a parcela exposta estimada pelo projeto? | Citar o resultado reproduzível da ouro (76,2% pela regra principal, 2013–2023), a definição usada e a cobertura de 43,8% do valor da MDCR, sem tratar a medida como causal. |

## Registro de revisão humana

- **Material aproveitado.** A divisão do estudo por fontes e a estrutura de planejamento foram usadas na base do Notion. A importação manteve as sinalizações de itens a conferir e converteu os blocos de estudo em tarefas marcáveis. A comunicação do calendário no Slack passou pela aprovação do candidato.
- **Correção documentada.** Um mapeamento inicial sugeriu usar todo o crédito rural. A conferência do catálogo do BCB mostrou que o arquivo de operações cobre recursos públicos e privados, enquanto o complemento com município está na seção de crédito rural público. Nessa seção, a seleção inclui operações com fonte pública ou amparadas pelo Proagro. Para a análise municipal, a recomendação passou a ser delimitar o universo observável e medir a cobertura do cruzamento antes de generalizar.[7]
- **Validação.** O resultado é reproduzível: em 07/12/2026, um clone limpo da `main` (767c8a6) baixou tudo pela rede (Sicor, Prodes e IBGE pelo BigQuery; MDCR pela API Olinda do BCB) e rodou bronze, prata, ouro, conciliação, as seis checagens e os 25 testes sem falha. A ouro teve 773 municípios e R$ 192,6 bi, com 76,19% expostos pela regra principal e 43,78% de cobertura da MDCR (R$ 439,9 bi), os mesmos valores da rodada anterior. Falta verificar o acesso do avaliador ao NotebookLM antes de usar o notebook como evidência.[4]

## Estrutura executável

- Os agentes escreveram o código do pipeline (`insercao/`, `etl/bronze/`, `etl/prata/`, `etl/ouro/`), os testes, o `Makefile`, o Docker e a DAG do Airflow das 02h, sob pedido e revisão do candidato no canal do projeto.
- Dados sintéticos ou de exemplo não vão para o GitHub. Os testes rodam sobre as camadas reais e são pulados quando a camada não existe.
- A conciliação com a MDCR (`etl/ouro/conciliar.py`) mede a cobertura e a perda do cruzamento. Suas saídas estão descritas em `etl/ouro/dicionario.json`, na seção `conciliacao_mdcr`.
- A seção de limitações é escrita pelo candidato.

## Sources

[1] https://www.anthropic.com/research/building-effective-agents — Anthropic. Building effective agents (2024)
[2] https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents — OpenAI. A practical guide to building agents
[3] https://support.google.com/gemininotebook/answer/16215270?hl=pt-pt — Google. Como adicionar ou descobrir novas fontes para seu notebook
[4] https://support.google.com/gemininotebook/answer/16322204?hl=en — Google. Use public notebooks and featured notebooks
[5] https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf — NIST. AI 600-1, Generative Artificial Intelligence Profile (2024)
[6] https://papers.nips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html — Lewis et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (2020)
[7] https://www.bcb.gov.br/estabilidadefinanceira/tabelas-credito-rural-proagro — Banco Central do Brasil. Tabelas e Microdados do Crédito Rural e do Proagro, seções 2 e 3
[8] https://www.climatepolicyinitiative.org/pt-br/publication/car-a-car-as-instituicoes-financeiras-e-o-credito-para-propriedades-com-desmatamento — CPI/PUC-Rio. CAR a CAR (2024)
[9] https://docs.anthropic.com/en/docs/claude-code/overview — Anthropic. Claude Code overview
[10] https://chromedevtools.github.io/devtools-protocol/ — Google. Chrome DevTools Protocol
[11] https://arxiv.org/abs/2210.03629 — Yao et al. ReAct: Synergizing Reasoning and Acting in Language Models (2022)
[12] https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/system-prompts — Anthropic. Giving Claude a role with a system prompt
