"""Execução local da entrada normalizada até as tabelas de consumo."""
import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import aggregate, ingest, transform


def _gravar(path: Path, conteudo: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporario:
        arquivo = Path(temporario.name)
        try:
            temporario.write(conteudo)
            temporario.close()
            arquivo.replace(path)
        finally:
            arquivo.unlink(missing_ok=True)


def executar(entrada: Path, saida: Path) -> None:
    bruto = entrada.read_bytes()
    dados = ingest.validar(bruto)
    limpa = transform.limpar(dados)
    municipio = aggregate.municipio_ano(limpa)
    exposicao = aggregate.exposicao(limpa)
    for nome, tabela in (
        ("silver/operacoes.csv", limpa),
        ("gold/municipio_ano.csv", municipio),
        ("gold/exposicao.csv", exposicao),
    ):
        _gravar(saida / nome, tabela.to_csv(index=False).encode("utf-8"))
    _gravar(saida / "bronze/entrada.json", bruto)
    print(f"{len(dados['sicor'])} registros Sicor na entrada, {len(limpa)} operações elegíveis.")
    print(f"{len(municipio)} linhas município-ano por recorte em {saida / 'gold'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, default=Path("data/input/sample.json"))
    parser.add_argument("--saida", type=Path, default=Path("data/output"))
    args = parser.parse_args()
    try:
        executar(args.entrada, args.saida)
    except (OSError, ValueError) as erro:
        parser.exit(1, f"Erro: {erro}\n")


if __name__ == "__main__":
    main()
