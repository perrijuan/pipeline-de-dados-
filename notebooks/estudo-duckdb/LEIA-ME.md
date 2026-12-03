# Estudo rápido com DuckDB

Abra os notebooks na ordem 01 e 02 no Jupyter. Já há saídas gravadas para 2023. Em cada notebook, leia o enunciado da célula e execute a consulta antes de mudar os parâmetros.

No Fedora, o kernel Python (PS Impacta) está em `~/Desktop/datalake/notebooks-analise/.venv`. Se usar outro ambiente, instale os pacotes de `requirements.txt` e selecione o kernel correspondente.

O caminho padrão aponta para a pasta vizinha `Coleta bronze`. Se extrair o ZIP em outro local, defina `PS_IMPACTA_BRONZE` com o caminho absoluto da pasta bronze antes de abrir o Jupyter. As consultas usam os dados locais, com SQL DuckDB e tabelas exibidas no notebook.
