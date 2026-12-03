"""Checagens de qualidade da prata (mesma ideia do check.py do curso, em DuckDB)."""
resultados = []  # (tabela, checagem, linhas, falhas)

def _registrar(tabela, nome, linhas, falhas):
    resultados.append((tabela, nome, linhas, falhas))
    print(f"[{'PASS' if falhas == 0 else 'FAIL'}] {tabela} | {nome} | {falhas}/{linhas} falharam")

def checar(con, tabela, nome, condicao):
    """Conta as linhas que violam a condição; NULL na condição conta como falha."""
    linhas, falhas = con.execute(
        f"SELECT count(*), count(*) FILTER (WHERE NOT coalesce({condicao}, false)) FROM '{tabela}'").fetchone()
    _registrar(tabela, nome, linhas, falhas)

def unico(con, tabela, chaves):
    linhas, distintas = con.execute(f"SELECT count(*), count(DISTINCT ({', '.join(chaves)})) FROM '{tabela}'").fetchone()
    _registrar(tabela, f"chave única {chaves}", linhas, linhas - distintas)

# --- grão: tabelas de grãos diferentes não podem ser juntadas sem antes ir ao mesmo grão ---

def um_valor_por_chave(con, rotulo, origem, chaves, coluna):
    """Antes de juntar, a tabela de apoio precisa ter 1 valor de `coluna` por chave (senão a junção duplica ou escolhe às cegas)."""
    chaves_total, conflitos = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE n > 1) FROM
        (SELECT count(DISTINCT {coluna}) n FROM {origem} GROUP BY {', '.join(chaves)})""").fetchone()
    _registrar(rotulo, f"1 {coluna} por {chaves}", chaves_total, conflitos)

def juncao_sem_multiplicar(con, tabela, origem, filtro="true"):
    """Depois de juntar, a tabela tem exatamente as linhas da origem: a junção foi 1 para 1."""
    linhas, esperado = con.execute(
        f"SELECT (SELECT count(*) FROM '{tabela}'), (SELECT count(*) FROM {origem} WHERE {filtro})").fetchone()
    _registrar(tabela, f"mesmo grão da origem ({esperado} linhas)", linhas, abs(linhas - esperado))
