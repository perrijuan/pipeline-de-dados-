"""Testes da inserção sem rede nem GCP: pytest testes/test_insercao.py"""
import insercao

def falso_site(url, arq):
    arq.parent.mkdir(parents=True, exist_ok=True); arq.write_text(url)

def test_gcp_falha_cai_no_site(tmp_path, monkeypatch):
    monkeypatch.setattr(insercao, "via_gcp", lambda sql, arq: 1 / 0)
    monkeypatch.setattr(insercao, "via_site", falso_site)
    assert insercao.coletar(tmp_path, so="prodes") == {"prodes": "site oficial"}

def test_nao_baixa_de_novo(tmp_path, monkeypatch):
    monkeypatch.setattr(insercao, "via_site", falso_site)
    insercao.coletar(tmp_path, so="codigos")
    assert set(insercao.coletar(tmp_path, so="codigos").values()) == {"já existia"}

def test_sem_arquivo_pela_metade(tmp_path):
    def quebra(tmp): tmp.write_text("meio"); raise IOError("caiu")
    try: insercao.gravar(tmp_path / "a.csv", quebra)
    except IOError: pass
    assert list(tmp_path.iterdir()) == []
