# 04 · Roteiro de estudo e execução (8 dias) + arguição

O case dá **8 dias corridos** a partir do e-mail com a trilha. Trilha, envio e publicação são decisões suas. Abaixo, um roteiro que alterna estudar e fazer. Ajuste ao seu ritmo (planejamento do canal: concluir em 08/12, reservar 09/12 para envio, sujeito ao prazo oficial).

| Dia | Estudar | Fazer no projeto | Entrega do dia |
|-----|---------|------------------|----------------|
| D1 | `01_mapa_do_case.md`, módulo 1–2 | Ler enunciado, listar fontes, conferir `_manifesto.csv` | Lista de fontes e cobertura |
| D2 | Módulo 3–4 (camadas, chaves) | Montar silver: tipos, chaves, zero à esquerda | Tabelas silver + testes de chave (ex 2, 3) |
| D3 | Módulo 5 (qualidade) | Medir cobertura de município e perdas; reconciliar com original (ex 4, 8) | Tabela de perdas (linhas e R$) |
| D4 | Módulo 6 (janelas) | Prodes: incremento, janelas 1 e 3 anos (ex 5, 6) | Base gold município–ano |
| D5 | `03_cuidados.md` C e E | Duas definições de exposição + sensibilidade (ex 7) | Tabelas de resultado |
| D6 | Módulo 7 (testes, automação) | `make run` ponta a ponta; testes; (eng.) painel com mapa | Pipeline reprodutível |
| D7 | Literatura do case | Comparação com CPI, nota de leitura, limitações (**você escreve**) | Texto de limitações |
| D8 | Módulo 9 | README, dicionário, `USO_DE_IA.md`, `apresentacao.pdf` (≤15 slides) | Pacote final conferido |

## Checklist de entrega (do enunciado)
- [ ] Repositório auditável (README com instalação, execução, testes, decisões)
- [ ] Dicionário de dados (`05_dicionario_chaves.md` é ponto de partida)
- [ ] Ambiente declarado (`pyproject.toml` / `renv`)
- [ ] `USO_DE_IA.md`
- [ ] `apresentacao.pdf` com até 15 slides
- [ ] Trilha engenharia: painel publicado com mapa + nota analítica de até 2 páginas
- [ ] Seção de limitações escrita por você

## Perguntas de arguição para treinar (responda em voz alta)
1. Por que escolheu esse universo de crédito? O que ficou de fora e quanto vale?
2. Quantos reais do crédito têm município? E por que isso cai de 2013 a 2023?
3. Como você sabe que o JOIN não duplicou valores?
4. O Prodes que usou é acumulado ou incremento? Como conferiu?
5. Por que o limiar de 1 km²? O que muda com 5 km² ou com limiar relativo?
6. Por que a janela de 3 anos começa em 2014?
7. Seu 90% pode ser comparado aos 36% da CPI? Por quê / por que não?
8. O que a exposição municipal **não** permite concluir?
9. Como rodar tudo do zero? Quanto tempo leva? É idempotente?
10. Quais números ainda não foram conferidos (MDCR)?
11. Que decisões você tomou com IA e o que você validou manualmente?

## Mini-projetos de treino (30–60 min cada)
- **Python:** `LIMIAR_KM2=10 python consultas.py 6` (Apêndice F) e explique a mudança.
- **SQL:** acrescente o recorte por porte ao ex 6 (JOIN com `CategoriaEmitente.csv`, latin-1).
- **R:** instale os pacotes (topo do Apêndice B), rode o `consultas.R` (Apêndice G) e compare com o Python.
- **Qualidade:** escreva um teste pytest que falha se o valor total mudar depois do JOIN.
- **BigQuery:** rode `dry_run` da consulta 2 do `bigquery.sql` (Apêndice H) e leia os bytes.
