# Ideias para os agentes do PS Impacta

Este documento reúne os papéis dos agentes do canal e as ideias de automação do projeto sobre crédito rural e desmatamento na Amazônia Legal. O [registro de uso de IA](../USO_DE_IA.md) descreve como as ferramentas foram usadas e como as entregas foram conferidas.

## Agentes do canal

| Agente | Papel no PS Impacta | Entrega esperada |
| --- | --- | --- |
| Data Analyst | Lidera o canal e a análise de exposição municipal. | Notebooks, indicadores, análises por recorte e interpretação descritiva. |
| internet - search | Confere literatura, fontes primárias e a referência da CPI. | Referências verificáveis e sínteses com as diferenças de método e cobertura. |
| ml engineer | Cuida da integração reproduzível do Sicor, Prodes e IBGE. | Pipeline, documentação de chaves e cobertura e verificações de qualidade. |
| dataagro | Apoia decisões de arquitetura, prioridades e revisão técnica. | Propostas técnicas e revisão de riscos e dependências. |
| dataagro ps impacta | Executa tarefas de engenharia e análise do case sob demanda. | Código, testes e notebooks da integração e da análise. |
| github e gitlab | Versiona os arquivos revisados e confere o resultado no repositório. | Commits e links para os materiais publicados. |
| jupyter lab wsl | Executa e confere notebooks do projeto no ambiente do canal. | Notebooks reproduzíveis e conferência das tabelas e gráficos. |
| wsl linux | Dá suporte ao Fedora no WSL e à configuração local do projeto. | Ambiente, caminhos e execução local verificados. |

O canal usa Fedora no WSL. O Hermes recebe os relatos de progresso e bloqueios. O candidato decide sobre publicação e submissão.

## Ideias de automação

- Atualizar a base de conhecimento após uma decisão ou rodada de estudo, registrando fontes e alterações por commit.
- Exportar o calendário do Notion e atualizar as versões Markdown e ICS do repositório.
- Verificar os links das fontes primárias e sinalizar os que precisam de revisão.
- Rodar verificações de duplicidade, cobertura e totais nas alterações do pipeline.

Essas ideias ficam registradas para avaliação do candidato. Atualize a tabela ao adicionar um agente ou mudar seu papel. Para uma nova ideia, registre o objetivo, o que a aciona, o resultado esperado e como conferir a entrega.

O [histórico da documentação anterior](https://github.com/perrijuan/ps-impacta-trilha-engenharia/tree/archive-agent-ai-and-eng-ai) preserva os rascunhos de prompts e automações.
