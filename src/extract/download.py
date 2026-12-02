"""Baixa os dados brutos para data/raw. Arquivos que já existem não são baixados de novo."""
import shutil
import sys
import urllib.request

from src.config import (AMAZONIA_LEGAL_XLSX, ANOS, PRODES_MUNICIPAL, RAW,
                    SICOR_CATEG_EMITENTE, SICOR_COMPLEMENTO, SICOR_EMPREENDIMENTO,
                    SICOR_OPERACAO, SICOR_PROGRAMA)


def baixar(url: str, destino, obrigatorio: bool = True) -> bool:
    if destino.exists() and destino.stat().st_size > 0:
        print(f"ok (já existe) {destino.name}")
        return True
    print(f"baixando {url}")
    tmp = destino.with_suffix(destino.suffix + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ps-impacta-etl"})
        with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f, length=1 << 20)
        tmp.replace(destino)
        return True
    except Exception as e:  # noqa: BLE001
        tmp.unlink(missing_ok=True)
        print(f"FALHOU {destino.name}: {e}", file=sys.stderr)
        if obrigatorio:
            raise
        return False


def main(anos=ANOS):
    RAW.mkdir(parents=True, exist_ok=True)
    for ano in anos:
        baixar(SICOR_OPERACAO.format(ano=ano), RAW / f"sicor_operacao_{ano}.gz")
    baixar(SICOR_COMPLEMENTO, RAW / "sicor_complemento.gz")
    baixar(SICOR_EMPREENDIMENTO, RAW / "sicor_empreendimento.csv")
    baixar(SICOR_CATEG_EMITENTE, RAW / "sicor_categoria_emitente.csv")
    baixar(SICOR_PROGRAMA, RAW / "sicor_programa.csv")
    baixar(PRODES_MUNICIPAL, RAW / "prodes_municipal.csv")
    if not baixar(AMAZONIA_LEGAL_XLSX, RAW / "amazonia_legal_2022.xlsx", obrigatorio=False):
        print("Lista da Amazônia Legal não baixou: salve-a à mão em "
              "data/raw/amazonia_legal_municipios.csv (coluna cod_ibge).", file=sys.stderr)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or ANOS)
