"""Checagens de qualidade da prata (mesma ideia do check.py do curso, em DuckDB)."""
from tqdm import tqdm  # tqdm.write não quebra a barra da prata
resultados = []  # (tabela, checagem, linhas, falhas)

def _registrar(tabela, nome, linhas, falhas):
    resultados.append((tabela, nome, linhas, falhas))
    tqdm.write(f"[{'PASS' if falhas == 0 else 'FAIL'}] {tabela} | {nome} | {falhas}/{linhas} falharam")

def parar_se_falhou():
    """Para a carga quando a última checagem falhou: grão quebrado não pode seguir para a ouro."""
    tabela, nome, _, falhas = resultados[-1]
    if falhas: raise SystemExit(f"carga parada: {tabela} | {nome}")

def checar(con, tabela, nome, condicao):
    """Conta as linhas que violam a condição; NULL na condição conta como falha."""
    linhas, falhas = con.execute(
        f"SELECT count(*), count(*) FILTER (WHERE NOT coalesce({condicao}, false)) FROM '{tabela}'").fetchone()
    _registrar(tabela, nome, linhas, falhas)

def unico(con, tabela, chaves):
    linhas, distintas = con.execute(f"SELECT count(*), count(DISTINCT ({', '.join(chaves)})) FROM '{tabela}'").fetchone()
    _registrar(tabela, f"chave única {chaves}", linhas, linhas - distintas)

def checar_nulos(con, tabela, colunas):
    """Política de nulos do contrato: "nunca", teto em fração (0.4 = até 40%) ou "esperado" (só informa)."""
    for col, (_, nulos, _) in colunas.items():
        linhas, n = con.execute(f"SELECT count(*), count(*) FILTER (WHERE {col} IS NULL) FROM '{tabela}'").fetchone()
        if nulos == "nunca": _registrar(tabela, f"{col} sem nulo", linhas, n)
        elif isinstance(nulos, float): _registrar(tabela, f"{col} nulo até {nulos:.0%}", linhas, max(0, n - int(nulos * linhas)))
        elif n: tqdm.write(f"[INFO] {tabela} | {col} | {n}/{linhas} nulos (esperado)")

def checar_tipos(con, tabela, colunas):
    """As colunas gravadas são exatamente as do contrato, com o tipo do contrato."""
    gravado = dict(con.execute(f"SELECT column_name, column_type FROM (DESCRIBE SELECT * FROM '{tabela}')").fetchall())
    erradas = sorted(c for c in gravado.keys() | colunas.keys() if gravado.get(c) != colunas.get(c, ("?",))[0])
    _registrar(tabela, f"colunas e tipos do contrato {erradas or ''}", len(gravado), len(erradas))

# --- grão: tabelas de grãos diferentes não podem ser juntadas sem antes ir ao mesmo grão ---

def um_valor_por_chave(con, rotulo, origem, chaves, coluna):
    """Antes de juntar, a tabela de apoio precisa ter 1 valor de `coluna` por chave (senão a junção duplica ou escolhe às cegas)."""
    chaves_total, conflitos = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE n > 1) FROM
        (SELECT count(DISTINCT {coluna}) n FROM {origem} GROUP BY {', '.join(chaves)})""").fetchone()
    _registrar(rotulo, f"1 {coluna} por {chaves}", chaves_total, conflitos)

def reconciliar(con, rotulo, origem, partes, medida="count(*)"):
    """Nada some: a medida na origem (linhas ou soma do valor) = a soma da medida nas partes (prata + quarentena)."""
    esperado, obtido = con.execute(f"SELECT (SELECT coalesce({medida}, 0) FROM {origem}), "
                                   + " + ".join(f"(SELECT coalesce({m}, 0) FROM {p})" for p, m in partes)).fetchone()
    _registrar(rotulo, f"reconciliação {medida}: origem {esperado} = partes {obtido}", 1, int(esperado != obtido))
