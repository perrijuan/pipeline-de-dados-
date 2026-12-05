> Guia **visual** do Docker e do Airflow: as telas do painel com marcações numeradas e as execuções reais lidas do próprio Airflow. Complementa [docker.md](docker.md) (como o contêiner é montado) e [airflow.md](airflow.md) (o que a DAG faz e os comandos). Atualizado em 04/12/2026. O `Dockerfile`, o `compose.yaml`, o `.dockerignore` e `dags/etl_diario.py` descritos nesta pasta estavam, na data, **no clone local, ainda sem commit**: entram na `data-etl-elt` com a integração para a `main`.

# Docker e Airflow em imagens

Use este guia com o painel aberto ao lado. Cada imagem tem números vermelhos; a tabela logo abaixo diz o que é cada um.

## 1. O que roda onde (Docker)

![O que roda onde: clone, credencial e navegador no computador; Airflow, DAGs e etl-venv no contêiner](img/docker/arquitetura-docker.png)

- O contêiner **não contém o código do ETL**: ele monta o clone `~/pipeline-de-dados-` dentro de si, no **mesmo caminho**, e roda de lá. O que estiver no clone é o que roda.
- A credencial do Google é montada **só para leitura**; nada disso entra na imagem nem no Git.
- O painel só abre neste computador (`127.0.0.1:8080`).

**Contêiner no ar e tamanho da imagem** (`docker ps`, 04/12/2026):

![docker ps: contêiner pipeline-de-dados--airflow-1 ativo na porta 127.0.0.1:8080; imagem de 4,51 GB](img/docker/d-docker-ps.png)

**Usuário e versão dentro do contêiner:**

![uid=1000 gid=0 dentro do contêiner e Airflow 3.4.0](img/docker/d-usuario-versao.png)

`uid=1000(default) gid=0(root)` mostra que o contêiner roda com o usuário do Fedora (assim lê a credencial e grava em `data/`). `3.4.0` é a versão do Airflow.

**Comando para conferir** (`make airflow-check`):

![make airflow-check: No data found e a DAG impacta_etl_diario com is_paused True](img/airflow/10-make-airflow-check.png)

`No data found` na primeira lista = **nenhum erro de importação** (resultado esperado). `is_paused True` = a DAG está carregada, mas a rotina das 02h está **desligada**.

## 2. O que a job faz

![buscar → bronze → prata → ouro → conferir](img/airflow/00-fluxo-da-dag.png)

Todo dia às 02h (São Paulo): `buscar` → `bronze` → `prata` → `ouro` → `conferir`. Se uma tarefa falha, as seguintes **não rodam** e as camadas anteriores continuam como estavam. Detalhes das tarefas: [airflow.md](airflow.md#o-que-a-dag-faz).

## 3. Entrar no painel e achar a job
1. Abra **http://localhost:8080** no navegador do Windows.
2. Usuário `admin`; a senha vem de `make airflow-senha`.
3. No menu lateral, clique em **Dags**.

![Lista de DAGs, com cinco marcações](img/airflow/01-lista-de-dags.png)

| Nº | O que é |
|---|---|
| 1 | **Interruptor** da DAG. Ligado = a rotina das 02h está ativa. Desligado (como na captura) = pausada |
| 2 | **▷ Rodar agora**: abre a janela Acionar (seção 5) |
| 3 | **Agendamento** `0 2 * * *` = todos os dias às 02h |
| 4 | **Última execução**, com a data e o selo verde de sucesso |
| 5 | **5 tarefas** com sucesso na última execução |

## 4. A tela da job
Clique no nome `impacta_etl_diario`.

![Tela da DAG, com cinco marcações](img/airflow/02-tela-da-job.png)

| Nº | O que é |
|---|---|
| 1 | Botão **Acionar**: roda a job agora |
| 2 | **Interruptor** (liga e desliga a rotina das 02h) |
| 3 | **Grade de tarefas**: uma linha por tarefa (`buscar` → `conferir`). Verde = sucesso, vermelho = falha |
| 4 | Aba **Código**: mostra o arquivo da DAG que o Airflow carregou |
| 5 | **Próxima execução**: fica vazia enquanto a DAG está pausada. Com o interruptor ligado, deve mostrar 02:00 |

O gráfico no pé da tela mostra a duração da última execução: **1 min 31 s** no teste de 04/12.

## 5. Rodar agora pelo botão Acionar
Clique em **Acionar**. A janela tem três partes.

![Janela Acionar: execução única, data lógica e as três opções de pausa](img/airflow/03-acionar-opcoes.png)

| Nº | Opção | Quando usar |
|---|---|---|
| 1 | **Execução Única** | deixe marcado: roda uma vez só |
| 2 | **Data Lógica** | pode deixar como está (agora) |
| 3 | **Unpause** | roda **e liga o agendamento das 02h**. É a opção marcada de fábrica |
| 4 | **Drain** | roda **só esta vez** e a DAG volta a ficar pausada. **Use para testar** |
| 5 | **Keep paused** | a execução fica esperando até você ligar a DAG |

> Atenção: sem mexer em nada, **Unpause** liga a rotina diária. Para rodar uma vez sem ligar a rotina, escolha **Drain**.

Role a janela até o fim:

![Janela Acionar, parte de baixo: campo lote, ID da execução, JSON e botão Acionar](img/airflow/04-acionar-parametros.png)

| Nº | Campo | Para que serve |
|---|---|---|
| 1 | **lote** | **vazio** = nova busca no BigQuery (**gera custo**). Com uma pasta de inserção já aprovada, **recarrega o ETL sem nova busca** (seção 6) |
| 2 | ID da Execução | opcional; o Airflow gera um se ficar vazio |
| 3 | Configuração JSON | o mesmo `lote` em formato JSON, para quem prefere digitar |
| 4 | **Acionar** | dispara a execução |

## 6. Recarregar o ETL sem nova busca (campo `lote`)
Preencha **lote** com uma pasta de inserção já baixada, por exemplo:
```
/home/luar/pipeline-de-dados-/data/insercao
```
ou uma pasta de `data/coletas/`. A `buscar` só **valida** a pasta; bronze, prata, ouro e as checagens rodam normalmente, **sem consultar o BigQuery**. É o mesmo que o comando de terminal:
```bash
make airflow-teste   # roda a DAG inteira agora com data/insercao (~2 min)
```

## 7. Acompanhar uma execução e ler o resultado
Clique no quadrado de uma tarefa na grade.

![Tarefa conferir: estado Sucesso, duração 6,71 s, aba Logs](img/airflow/05-tarefa-conferir.png)

| Nº | O que é |
|---|---|
| 1 | Estado da tarefa: **Sucesso** |
| 2 | Duração: **6,71 s** |
| 3 | Aba **Logs**: saída da tarefa, com a barra tqdm e as linhas `[PASS]`/`[FAIL]` |
| 4 | A tarefa selecionada na grade |

> Nesta captura a aba Logs aparece **recolhida e sem texto**: essa execução foi feita pelo terminal (`make airflow-teste`), e nesse caso o log aparece no terminal, não no painel. Nas execuções feitas pelo agendamento ou pelo botão Acionar, o log deve aparecer na aba Logs. Isso **não foi conferido** em 04/12.

### O registro das execuções, lido do próprio Airflow
Linha de comando equivalente à tela de execuções:

![Duas execuções, ambas success](img/airflow/11-execucoes.png)

E o detalhe da última execução, tarefa por tarefa:

![Cinco tarefas com success e a duração de cada uma](img/airflow/12-tarefas-da-execucao.png)

Leitura (execução manual de 04/12, 23:32 no horário de São Paulo):

| Tarefa | Estado | Duração |
|---|---|---:|
| `buscar` | success | 13,1 s |
| `bronze` | success | 1,7 s |
| `prata` | success | 30,2 s |
| `ouro` | success | 42,0 s |
| `conferir` | success | 6,7 s |
| **Total** | success | **1 min 38 s** |

- As duas execuções de 04/12 terminaram com **success**; a anterior levou 1 min 31 s.
- A `buscar` em 13 s e a `bronze` em 1,7 s são durações compatíveis com **validar um lote já existente** e com "bronze sem mudança", e não com uma busca completa no BigQuery. O valor do campo `lote` dessa execução **não foi conferido**.
- As tabelas e imagens desta seção são de execuções **manuais** (`manual__...`). A rotina das 02h **ainda não rodou**.

## Mudar o horário
Está em [airflow.md](airflow.md#mudar-o-horário). Exemplos de `schedule`: todo dia às 02h30 = `30 2 * * *`; de segunda a sexta às 02h = `0 2 * * 1-5`; todo domingo às 03h = `0 3 * * 0`.

## 8. Ligar a rotina diária
1. **Antes**, rode uma vez pelo **Acionar** com **Drain** e o **lote vazio** (busca real) e veja no console do BigQuery quanto a busca consumiu.
2. Confira o disco: cada dia guarda uma cópia completa em `data/coletas/` e uma versão nova da bronze.
3. Ligue o **interruptor** da DAG.
4. Confira **Próxima execução**: deve mostrar 02:00 (o painel está no fuso −03:00).

Às 02h o computador precisa estar **ligado** e o Docker Desktop **aberto**. Se estiver desligado, a execução daquele dia não acontece (`catchup=False`: o Airflow não recupera dias perdidos). Ao ligar o interruptor, o Airflow pode começar uma execução logo.

> **A DAG está pausada.** Em 04/12 nenhuma busca real no BigQuery foi feita, então o custo e a duração da busca completa ainda **não foram medidos**.

## 9. Quando algo falha
| Sintoma | O que fazer |
|---|---|
| A DAG não aparece na lista | `make airflow-check` mostra o erro de importação do arquivo |
| `buscar` vermelho, log com `Insuficiente para a bronze` | o validador recusou um lote incompleto: nada foi para a bronze. Rode de novo |
| `buscar` vermelho por BigQuery (login ou cobrança) | `gcloud auth application-default login`, confira o projeto, e acione de novo |
| `prata` ou `ouro` vermelho com `[FAIL]` | uma checagem barrou os dados. A camada anterior continua válida; leia a linha `[FAIL]` no log |
| Painel não abre | Docker Desktop aberto? `make airflow-start`, ou `make airflow-up` se o contêiner sumiu |
| Esqueci a senha | `make airflow-senha` |

Só a `buscar` tenta de novo sozinha: 1 vez, 15 minutos depois da falha. Um lote já aprovado não é baixado de novo na repetição.

## Origem das capturas
Capturas de tela: Airflow real do computador do Juan em 04/12/2026, feitas pelo agente Data Analyst; as marcações numeradas foram adicionadas depois. Imagens de terminal: saída real dos comandos citados, redesenhada como imagem (as saídas `list-runs` e `states-for-dag-run` foram resumidas em colunas). Diagramas desenhados para esta documentação.
