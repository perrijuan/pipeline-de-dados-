"""Checagens de qualidade da prata (mesma ideia do check.py do curso, em DuckDB)."""
resultados = []  # (tabela, checagem, linhas, falhas)

def checar(con, tabela, nome, condicao):
    """Conta as linhas que violam a condição; NULL na condição conta como falha."""
    linhas, falhas = con.execute(
        f"SELECT count(*), count(*) FILTER (WHERE NOT coalesce({condicao}, false)) FROM {tabela}").fetchone()
    resultados.append((tabela, nome, linhas, falhas))
    print(f"[{'PASS' if falhas == 0 else 'FAIL'}] {tabela} | {nome} | {falhas}/{linhas} linhas falharam")

def unico(con, tabela, chaves):
    linhas, distintas = con.execute(f"SELECT count(*), count(DISTINCT ({', '.join(chaves)})) FROM {tabela}").fetchone()
    resultados.append((tabela, "chave única", linhas, linhas - distintas))
    print(f"[{'PASS' if linhas == distintas else 'FAIL'}] {tabela} | chave única {chaves} | {linhas - distintas} duplicadas")
