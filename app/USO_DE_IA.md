# Uso de IA no Painel (Módulo Experimental)

Este painel separa estritamente a **leitura analítica auditável** do **mini-relatório experimental gerado por IA**.

## Princípios adotados

1. **Leitura auditável por padrão**: o bloco principal de leitura na Aba 1 é 100% determinístico e calculado por regras em Python diretamente sobre a tabela filtrada (`app/app.py` e `app/dados.py`), sem chamadas a modelos de linguagem.
2. **IA desligada por padrão e isolada visualmente**: o bloco `Mini-relatório experimental com IA` inicia recolhido (`open=False`) e traz o selo explícito `TEXTO GERADO POR IA · NÃO AUDITADO`.
3. **Escopo restrito ao recorte (RAG sobre JSON filtrado)**: quando acionado pelo usuário, `app/rag_gemini.py` envia ao modelo apenas um JSON estruturado com os números agregados do recorte ativo (período, filtros, definição de exposição, cobertura, taxas, participações e deslocamento espacial).
4. **Provedores suportados e segurança de chaves**:
   - **Gemini** (`GEMINI_API_KEY`, modelo padrão `gemini-2.5-flash`), quando a variável de ambiente estiver definida;
   - **Hermes/OpenCode** (`HERMES_MODEL_API_KEY` via proxy local, modelo gratuito `hermes-zen-nemotron-3.5-lightning-free`), para testes locais;
   - **Fallback determinístico** sem IA quando nenhuma chave estiver configurada.
   - Nenhuma chave de API é armazenada ou versionada neste repositório.
5. **Natureza da saída**: qualquer texto gerado por IA é experimental, não auditado e não substitui a leitura por regra nem a nota metodológica do case.

## Notícias externas (barra do dia e contexto do município)

- **Fonte**: RSS público do Google Notícias (`app/noticias.py`), sem chave de API, com cache de 30 minutos. Sem rede, a barra mostra aviso e o painel segue funcionando.
- **Barra do dia**: manchetes das últimas 24 horas sobre "crédito rural" e "Plano Safra". Cada item mostra título, veículo, data e link.
- **Contexto do município**: ao gerar o mini-relatório, o painel busca notícias recentes do município selecionado (ou da UF, enquanto os nomes forem sintéticos do mock) e as envia ao modelo no campo `noticias_externas_nao_auditadas`, só com título, veículo e data.
- **Limites**: notícias são informação externa não auditada. Não entram em nenhum número, KPI, gráfico ou na leitura auditável por regra. O modelo é instruído a citá-las em parágrafo separado, com veículo e data, sem tirar números delas e sem tratá-las como causa. A lista de notícias usadas aparece com link abaixo do texto gerado.

## Gráficos em plotnine

Os gráficos de série anual, UF e comparação com o baseline do case são gerados em `plotnine` (`app/graficos_gg.py`) como imagens estáticas, cada um com fonte e definição no rodapé. Os mapas continuam em Plotly por exigirem interação.
