"""Inserção da MDCR: baixa a Matriz de Dados do Crédito Rural (Olinda/BCB, SICOR v2) por UF e ano,
9 UFs da Amazônia Legal, 2013-2023, como chegou (JSON). O que já existe não é baixado de novo.
Uso:   python -m insercao.baixar_mdcr
Saída: PS_IMPACTA_INSERCAO (padrão data/insercao)/original/mdcr/<UF>_<ano>.json"""
import json, os, time, urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]  # raiz do repositório
BASE = ("https://olinda.bcb.gov.br/olinda/servico/SICOR/versao/v2/odata/"
        "CusteioInvestimentoComercialIndustrialSemFiltros")
CAMPOS = ("nomeUF,codMunicIbge,Municipio,AnoEmissao,MesEmissao,cdPrograma,cdSubPrograma,"
          "cdFonteRecurso,Atividade,QtdCusteio,VlCusteio,QtdInvestimento,VlInvestimento,"
          "QtdComercializacao,VlComercializacao,QtdIndustrializacao,VlIndustrializacao")
UFS = ["AC", "AM", "AP", "MA", "MT", "PA", "RO", "RR", "TO"]
ANOS = range(2013, 2024)
PAG = 1000000  # uma página por UF e ano; se vier cheia, falha (dado cortado)

def pagina(uf, ano, mes=None):
    """Uma consulta à API. Tenta de novo se falhar; o ano inteiro pesado demais é pedido mês a mês."""
    filtro_mes = f"%20and%20MesEmissao%20eq%20'{mes:02d}'" if mes else ""
    q = (f"?%24filter=AnoEmissao%20eq%20'{ano}'%20and%20nomeUF%20eq%20'{uf}'{filtro_mes}"
         f"&%24select={CAMPOS}&%24top={PAG}&%24format=json")
    for t in range(3 if mes is None else 5):
        try:
            with urllib.request.urlopen(BASE + q, timeout=300) as r:
                return json.load(r)["value"]
        except Exception as e:
            print("erro", uf, ano, mes, e, flush=True)
            time.sleep(10 * (t + 1))
    raise RuntimeError(f"falhou {uf} {ano} {mes}")

def baixar(saida=None):
    saida = Path(saida or os.environ.get("PS_IMPACTA_INSERCAO", RAIZ / "data/insercao")) / "original/mdcr"
    saida.mkdir(parents=True, exist_ok=True)
    for ano in ANOS:
        for uf in UFS:
            arq = saida / f"{uf}_{ano}.json"
            if arq.exists():
                continue
            try:
                linhas = pagina(uf, ano)
            except RuntimeError:
                linhas = [r for mes in range(1, 13) for r in pagina(uf, ano, mes)]
            assert len(linhas) < PAG, f"{uf} {ano}: página cheia, dado cortado"
            tmp = arq.with_name(arq.name + ".part")  # nunca fica arquivo pela metade
            tmp.write_text(json.dumps(linhas))
            tmp.replace(arq)
            print(uf, ano, len(linhas), flush=True)
    faltam = [f"{uf}_{ano}" for ano in ANOS for uf in UFS if not (saida / f"{uf}_{ano}.json").exists()]
    assert not faltam, f"MDCR incompleta: {faltam}"
    print(f"MDCR: {len(UFS) * len(ANOS)} arquivos em {saida}", flush=True)

if __name__ == "__main__":
    baixar()
