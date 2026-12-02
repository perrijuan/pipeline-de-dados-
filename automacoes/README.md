# Automações e ideias

Ideias e rascunhos de automação. Cada item tem um arquivo com: problema, gatilho, passos, riscos e estado (`ideia`, `em teste`, `ativa`).

Ideias iniciais (todas em estado `ideia`, nenhuma está implementada):
- **Atualização da base de conhecimento pelo bot.** A cada rodada de estudo ou decisão, o bot atualiza os arquivos da branch `planejamento` por commit. Hoje isso é feito sob demanda; falta agendar.
- **Calendário do Notion para o repositório.** Exportar o calendário de tarefas e regenerar `docs/calendario_tarefas.md` e o `.ics`.
- **Checagem de links.** Rotina que testa os links das fontes primárias e marca os que quebraram como "não verificado".
- **Validação do pipeline.** Ao subir código na `data-etl-elt`, rodar os testes de duplicidade, cobertura e totais.

Qualquer automação que publique, envie mensagem ou altere o repositório precisa de aprovação do usuário antes de ficar ativa.
