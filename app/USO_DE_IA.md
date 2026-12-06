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
