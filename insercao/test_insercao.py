"""Testes da inserção sem rede nem GCP: pytest insercao/"""
import pytest, insercao, oficial

@pytest.fixture
def sem_rede(monkeypatch):  # download falso: grava a url no arquivo
    baixados = []
    monkeypatch.setattr(oficial, "completo", lambda arq, url: arq.exists())
    def baixar(url, arq):
        arq.parent.mkdir(parents=True, exist_ok=True); arq.write_text(url); baixados.append(arq.name); return "falso"
    monkeypatch.setattr(oficial, "baixar", baixar)
    return baixados

def test_sem_gcp_cai_no_oficial(tmp_path, monkeypatch, sem_rede):
    monkeypatch.setattr(insercao, "conectar_gcp", lambda p: (_ for _ in ()).throw(RuntimeError("sem login")))
    _, log = insercao.coletar(tmp_path, so="prodes")
    assert log["prodes/"] == "GCP falhou -> oficial:prodes"
    assert "prodes_municipal.txt" in sem_rede and "Empreendimento.csv" in sem_rede  # códigos vêm sempre
    assert (tmp_path / "original/_manifesto.csv").exists()

def test_gcp_ok_nao_baixa_do_site(tmp_path, monkeypatch, sem_rede):
    class Gcp:
        CONSULTAS = {"prodes/municipio_bioma.parquet": "SELECT 1"}
        salvar = staticmethod(lambda bq, sql, arq, lim: (arq.parent.mkdir(parents=True), arq.write_text(sql)))
    monkeypatch.setattr(insercao, "conectar_gcp", lambda p: (Gcp, object()))
    _, log = insercao.coletar(tmp_path, so="prodes")
    assert log["prodes/municipio_bioma.parquet"] == "gcp" and "prodes_municipal.txt" not in sem_rede

def test_idempotente(tmp_path, monkeypatch, sem_rede):  # rodar de novo não baixa de novo
    insercao.coletar(tmp_path, modo="oficial", so="prodes")
    sem_rede.clear()
    _, log = insercao.coletar(tmp_path, modo="oficial", so="prodes")
    assert not sem_rede and set(log.values()) == {"já existia"}

def test_fallback_entre_bibliotecas(tmp_path, monkeypatch):
    def quebra(url, d): open(d, "wb").write(b"meio"); raise IOError("caiu")
    monkeypatch.setattr(oficial, "BIBLIOTECAS", {"httpx": quebra, "urllib": lambda url, d: open(d, "wb").write(b"ok")})
    arq = tmp_path / "a.csv"
    assert oficial.baixar(arq.as_uri(), arq, espera=0) == "urllib" and arq.read_bytes() == b"ok"
    assert not list(tmp_path.glob("*.part"))  # nada pela metade
