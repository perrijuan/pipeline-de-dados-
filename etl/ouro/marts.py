"""Ouro: data marts em estrela (dim + exposicao, cobertura, referencia).
Cria as views de etl/ouro/marts.sql num banco DuckDB (data/ouro/marts.duckdb) e grava cada view
em Parquet (data/ouro/marts/<schema>/<view>.parquet) para Power BI e outras ferramentas.
Uso: python etl/ouro/marts.py   (depois de etl/ouro/ouro.py e etl/ouro/conciliar.py)"""
import os, pathlib, duckdb
from tqdm import tqdm  # regra do pipeline: barra de progresso com tempo

os.chdir(pathlib.Path(__file__).resolve().parents[2])  # caminhos relativos à raiz do repositório
OURO = pathlib.Path(os.getenv("PS_IMPACTA_OURO", "data/ouro"))
SQL = pathlib.Path("etl/ouro/marts.sql").read_text(encoding="utf-8").replace("{OURO}", OURO.as_posix())
AREAS = ("dim", "exposicao", "cobertura", "referencia")


def main():
    banco = OURO / "marts.duckdb"
    banco.unlink(missing_ok=True)  # as views são recriadas a cada rodada
    with duckdb.connect(str(banco)) as con:
        con.execute(SQL)
        views = con.execute("SELECT schema_name, view_name FROM duckdb_views() WHERE list_contains(?, schema_name) ORDER BY 1, 2",
                            [list(AREAS)]).fetchall()
        for area, view in tqdm(views, desc="Marts", unit="view"):
            pasta = OURO / "marts" / area
            pasta.mkdir(parents=True, exist_ok=True)
            con.table(f"{area}.{view}").write_parquet(str(pasta / f"{view}.parquet"), compression="zstd")
            linhas = con.execute(f"SELECT count(*) FROM {area}.{view}").fetchall()[0][0]
            tqdm.write(f"{area}.{view}: {linhas} linhas")
    tqdm.write(f"{len(views)} views em {banco} e Parquet em {OURO / 'marts'}")


if __name__ == "__main__":
    main()
