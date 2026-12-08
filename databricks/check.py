"""Checagens de qualidade: as mesmas de etl/prata/check.py, em Spark SQL."""
resultados = []  # (tabela, checagem, linhas, falhas)


def _registrar(tabela, nome, linhas, falhas):
    resultados.append((tabela, nome, linhas, falhas))
    print(f"[{'PASS' if falhas == 0 else 'FAIL'}] {tabela} | {nome} | {falhas}/{linhas} falharam")


def falhou():
    return any(falhas for *_, falhas in resultados)


def parar_se_falhou():
    """Para a carga quando a última checagem falhou: grão quebrado não pode seguir para a ouro."""
    tabela, nome, _, falhas = resultados[-1]
    if falhas:
        raise RuntimeError(f"carga parada: {tabela} | {nome}")


def checar(spark, tabela, nome, condicao):
    """Conta as linhas que violam a condição; NULL na condição conta como falha."""
    linhas, falhas = spark.sql(
        f"SELECT count(*), count_if(NOT coalesce({condicao}, false)) FROM {tabela}").first()
    _registrar(tabela, nome, linhas, falhas)


def unico(spark, tabela, chaves):
    linhas, distintas = spark.sql(f"SELECT count(*), count(DISTINCT struct({', '.join(chaves)})) FROM {tabela}").first()
    _registrar(tabela, f"chave única {chaves}", linhas, linhas - distintas)


def checar_nulos(spark, tabela, colunas):
    """Política de nulos do contrato: "nunca", teto em fração (0.4 = até 40%) ou "esperado" (só informa)."""
    contagem = spark.sql("SELECT count(*), " + ", ".join(f"count_if({c} IS NULL)" for c in colunas) + f" FROM {tabela}").first()
    linhas = contagem[0]
    for (col, (_, nulos, _)), n in zip(colunas.items(), contagem[1:]):
        if nulos == "nunca":
            _registrar(tabela, f"{col} sem nulo", linhas, n)
        elif isinstance(nulos, float):
            _registrar(tabela, f"{col} nulo até {nulos:.0%}", linhas, max(0, n - int(nulos * linhas)))
        elif n:
            print(f"[INFO] {tabela} | {col} | {n}/{linhas} nulos (esperado)")


def checar_tipos(spark, tabela, colunas):
    """As colunas gravadas são exatamente as do contrato, com o tipo do contrato."""
    gravado = {c.name: c.dataType.simpleString() for c in spark.table(tabela).schema}
    erradas = sorted(c for c in gravado.keys() | colunas.keys() if gravado.get(c) != colunas.get(c, ("?",))[0])
    _registrar(tabela, f"colunas e tipos do contrato {erradas or ''}", len(gravado), len(erradas))


def um_valor_por_chave(spark, rotulo, origem, chaves, coluna):
    """Antes de juntar, a tabela de apoio precisa ter 1 valor de `coluna` por chave (senão a junção duplica)."""
    chaves_total, conflitos = spark.sql(f"""SELECT count(*), count_if(n > 1) FROM
        (SELECT count(DISTINCT {coluna}) n FROM {origem} GROUP BY {', '.join(chaves)})""").first()
    _registrar(rotulo, f"1 {coluna} por {chaves}", chaves_total, conflitos)


def reconciliar(spark, rotulo, origem, partes, medida="count(*)"):
    """Nada some: a medida na origem (linhas ou soma do valor) = a soma da medida nas partes (prata + quarentena)."""
    esperado, obtido = spark.sql(f"SELECT (SELECT coalesce({medida}, 0) FROM {origem}), "
                                 + " + ".join(f"(SELECT coalesce({m}, 0) FROM {p})" for p, m in partes)).first()
    _registrar(rotulo, f"reconciliação {medida}: origem {esperado} = partes {obtido}", 1, int(esperado != obtido))
