# Publicação automática do painel

O painel Dash é publicado por um workflow do GitHub Actions. O código fica na `main`; os dados (Parquet) ficam na branch `data-view`, na pasta `dados/`.

```mermaid
flowchart LR
  R["make rodada PUBLICAR=1<br/>(no computador)"] --> D["app/dados<br/>Parquet"]
  D -->|"publicar_dados.py<br/>commit sem force-push"| V["branch data-view<br/>dados/ + MANIFESTO.json"]
  V --> W["GitHub Actions<br/>workflow Painel"]
  M["branch main<br/>código do app"] --> W
  W -->|"confere dados"| P["pacote build/painel"]
  P -->|"PLOTLY_API_KEY"| C["Plotly Cloud"]
  P -->|"RENDER_DEPLOY_HOOK_URL"| N["Render (reserva)"]
  P --> A["artefato do Actions<br/>(sempre)"]
```

## O que é automático

| Gatilho | O que acontece |
|---|---|
| `make rodada PUBLICAR=1` | roda a coleta e o ETL, atualiza `app/dados`, envia os Parquet à `data-view` e aciona o workflow |
| `make publicar-dados` | só o envio dos dados (use `SIMULAR=1` para testar sem enviar) |
| push na `main` mudando `app/` | o workflow publica o código novo com os dados atuais da `data-view` |
| botão **Run workflow** na aba Actions | publica de novo, sem mudar nada |

Antes de montar o pacote, `automacao/montar_painel.py` confere: os 10 Parquet (a estrela, com 4 dimensões e 5 fatos, e a malha H3), os 4 CSV de conciliação e o GeoJSON existem; as colunas que o painel lê estão lá; `fato_municipio_ano` cobre 2013 a 2023; o hash de cada arquivo bate com o `MANIFESTO.json`. Se algo falhar, nada é publicado.

## Configuração (uma vez)

1. **Plano e chave.** A publicação pelo Actions usa `PLOTLY_API_KEY`. Pela documentação do Plotly Cloud, chave de API existe só a partir do plano **Pro**. No plano gratuito (Free/Community) a publicação é manual, passo 3.
2. **Segredo.** Em *Settings › Secrets and variables › Actions*, crie `PLOTLY_API_KEY` (a chave começa com `sk_`). No app, em *Sharing › API keys*, marque **Can edit**.
3. **Primeira publicação, no computador** (vale para qualquer plano):
   ```bash
   pip install "dash[cloud]"
   plotly user login
   make painel-nuvem
   ```
   Isso cria `app/plotly-cloud.toml`. **Versione esse arquivo**: é ele que faz o Actions atualizar o mesmo app, em vez de criar outro. Sem ele, o Actions recusa publicar.
4. **Reserva no Render** (opcional, gratuito): crie o serviço com `render.yaml`, copie o *Deploy Hook* e salve como segredo `RENDER_DEPLOY_HOOK_URL`.

Sem nenhum segredo, o workflow ainda confere os dados e guarda o pacote pronto no artefato `painel`. O pacote pode ser baixado e publicado à mão.

## Limites conhecidos

- **Plano Free do Plotly Cloud:** sem chave de API, então sem publicação automática. Atualizar o painel público exige rodar `make painel-nuvem` no computador. O app dorme após 15 min sem uso e a primeira visita demora de 10 a 30 s.
- **Tamanho:** o pacote tem cerca de 14 MiB; o limite da CLI é 200 MiB.
- **Gatilho da `data-view`:** o workflow vive na `main`, então um push na `data-view` não o dispara sozinho. O `publicar_dados.py` aciona o workflow com o `gh`; sem o `gh`, use o botão **Run workflow**.
- **Python do Plotly Cloud:** o pacote leva `requirements.txt` com faixas de versão (não o `requirements.lock` do Render). A versão de Python do Plotly Cloud não consta na documentação lida e deve ser conferida na primeira publicação.
- **Fontes:** [CI/CD do Plotly Cloud](https://dash.plotly.com/plotly-cloud/ci-cd), [CLI](https://dash.plotly.com/plotly-cloud/cli), [chaves de API](https://dash.plotly.com/plotly-cloud/api-keys).
