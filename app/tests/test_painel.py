import base64
import io
import json
import unittest
import zipfile
from decimal import Decimal

import pandas as pd
import plotly.graph_objects as go

import app
import dados as d
import powerbi_export as p
import tema


def ler_tabela(pacote, nome):
    return pd.read_csv(pacote.open(f"{nome}.csv"), converters={coluna: Decimal for coluna in p.VALORES})


class ExportacaoPowerBITest(unittest.TestCase):
    def test_download_com_anos_definicao_e_recortes(self):
        anos, regra = [2020, 2022], "amz" if not d.USANDO_MOCK else "area"
        filtros = (["Custeio"], ["pequeno"], ["publico"])
        cliente = app.server.test_client()
        r = cliente.post(
            "/_dash-update-component",
            json={
                "output": "dl-pbi.data",
                "outputs": {"id": "dl-pbi", "property": "data"},
                "inputs": [{"id": "btn-pbi", "property": "n_clicks", "value": 1}],
                "state": [
                    {"id": id_, "property": "value", "value": valor}
                    for id_, valor in zip(["f-anos", "f-fin", "f-porte", "f-inst", "f-def"], [anos, *filtros, regra])
                ],
                "changedPropIds": ["btn-pbi.n_clicks"],
            },
        )
        self.assertEqual(r.status_code, 200)
        dados = r.json["response"]["dl-pbi"]["data"]
        self.assertEqual(dados["type"], "application/zip")
        self.assertEqual(dados["filename"], "ps_impacta_powerbi_2020_2022.zip")

        with zipfile.ZipFile(io.BytesIO(base64.b64decode(dados["content"]))) as pacote:
            self.assertIsNone(pacote.testzip())
            if not d.USANDO_MOCK:
                self.conferir_projeto(pacote)
            fato = ler_tabela(pacote, "fato_credito_municipio_ano")
            self.assertEqual(fato.columns.tolist(), p.FATO)
            self.assertEqual(set(fato["definicao"]), {regra})
            self.assertEqual(set(fato["ano"]), set(range(2020, 2023)))
            self.assertFalse(fato.duplicated(p.CHAVE).any())
            soma_componentes = fato[p.VALORES[1:]].sum(axis=1)
            self.assertLessEqual((soma_componentes - fato["valor_nominal"]).abs().max(), Decimal("0.01"))

            municipio = ler_tabela(pacote, "dim_municipio")
            self.assertTrue(municipio["id_municipio"].is_unique)
            self.assertEqual(set(municipio["id_municipio"]), set(fato["id_municipio"]))
            self.assertEqual(set(ler_tabela(pacote, "dim_tempo")["ano"]), set(fato["ano"]))
            self.assertEqual(ler_tabela(pacote, "dim_definicao")["definicao"].tolist(), [regra])

            base = d.filtrar(anos, *filtros)
            self.assertAlmostEqual(float(fato["valor_nominal"].sum()), base["valor_nominal"].sum(), places=2)
            self.assertAlmostEqual(float(fato["valor_exposto"].sum()), d.vexp(base, regra).sum(), places=2)

            for nome in ("vw_municipio", "vw_ano", "vw_uf"):
                resumo = ler_tabela(pacote, nome)
                self.assertEqual(resumo["valor_nominal"].sum(), fato["valor_nominal"].sum())
                self.assertEqual(resumo["valor_exposto"].sum(), fato["valor_exposto"].sum())
                tem_valor = resumo["valor_nominal"] > 0
                taxas = resumo.loc[tem_valor, "taxa_exp_pct"]
                esperadas = (
                    resumo.loc[tem_valor, "valor_exposto"].astype(float)
                    / resumo.loc[tem_valor, "valor_nominal"].astype(float) * 100
                )
                pd.testing.assert_series_equal(taxas, esperadas, check_names=False)

            recortes = ler_tabela(pacote, "vw_recortes")
            self.assertEqual(
                recortes.groupby("dimensao")["categoria"].agg(set).to_dict(),
                {"finalidade": {"Custeio"}, "instituição": {"publico"}, "porte": {"pequeno"}},
            )
            if not d.USANDO_MOCK:
                self.assertGreater(fato["valor_fora_do_bioma"].sum(), 0)

    def conferir_projeto(self, pacote):
        raiz = "powerbi/"
        projeto = json.loads(pacote.read(raiz + "PS Impacta.pbip"))
        relatorio = raiz + projeto["artifacts"][0]["report"]["path"]
        vinculo = json.loads(pacote.read(relatorio + "/definition.pbir"))
        modelo = raiz + vinculo["datasetReference"]["byPath"]["path"].removeprefix("../")
        self.assertIn(modelo + "/definition.pbism", pacote.namelist())
        self.assertIn(modelo + "/definition/tables/Medidas.tmdl", pacote.namelist())
        fontes = [n for n in pacote.namelist() if n.startswith(raiz + "dados/") and n.endswith(".parquet")]
        self.assertEqual(len(fontes), len(list((p.PROJETO / "dados").glob("*.parquet"))))
        self.assertIn(raiz + "dados/vw_municipio_ano.parquet", fontes)
        self.assertNotIn(".pbi", {parte for nome in pacote.namelist() for parte in nome.split("/")})
        self.assertNotIn(raiz + "scripts/gerar_pbip.py", pacote.namelist())

        def objetos(pagina, seletor):
            local = f"{relatorio}/definition/pages/{pagina}/visuals/{seletor}/visual.json"
            return json.loads(pacote.read(local))["visual"]["objects"]

        def filtro(pagina, seletor):
            return objetos(pagina, seletor)["general"][0]["properties"]["filter"]["filter"]

        paginas = json.loads(pacote.read(relatorio + "/definition/pages/pages.json"))["pageOrder"]
        for pagina in paginas:
            limites = objetos(pagina, "f_ano")["data"][0]["properties"]
            self.assertEqual(limites["numericStart"]["expr"]["Literal"]["Value"], "2020D")
            self.assertEqual(limites["numericEnd"]["expr"]["Literal"]["Value"], "2022D")
            intervalo = filtro(pagina, "f_ano")["Where"][0]["Condition"]["And"]
            self.assertEqual(intervalo["Left"]["Comparison"]["Right"]["Literal"]["Value"], "2020D")
            self.assertEqual(intervalo["Right"]["Comparison"]["Right"]["Literal"]["Value"], "2022D")
            definicao = filtro(pagina, "f_def")["Where"][0]["Condition"]["In"]["Values"][0][0]
            self.assertTrue(definicao["Literal"]["Value"].startswith("'A-Amz"))
        for seletor, categoria in (("f_fin", "Custeio"), ("f_porte", "pequeno"), ("f_inst", "publico")):
            escolha = filtro("p3_recortes", seletor)["Where"][0]["Condition"]["In"]["Values"][0][0]
            self.assertEqual(escolha["Literal"]["Value"], f"'{categoria}'")

    @unittest.skipUnless(d.USANDO_MOCK, "filtros combinados disponíveis na demonstração")
    def test_exportacao_mock_sem_linhas_mantem_o_esquema(self):
        payload = p.gerar_zip([2023, 2023], ["inexistente"], [], [], "area")
        with zipfile.ZipFile(io.BytesIO(payload)) as pacote:
            fato = ler_tabela(pacote, "fato_credito_municipio_ano")
            self.assertTrue(fato.empty)
            self.assertEqual(fato.columns.tolist(), p.FATO)
            self.assertTrue(ler_tabela(pacote, "vw_uf").empty)


class TemaTest(unittest.TestCase):
    def test_grafico_escuro_preserva_escala_e_dados(self):
        fig = go.Figure(go.Scatter(x=[2020, 2021], y=[75, 80], line_color="#0E3058"))
        fig.update_layout(yaxis_range=[0, 100], paper_bgcolor="white")
        escura = tema.figura_escura(fig)
        self.assertEqual(escura.layout.paper_bgcolor, tema.FUNDO)
        self.assertEqual(escura.layout.yaxis.range, (0, 100))
        self.assertEqual(list(escura.data[0].y), [75, 80])
        self.assertEqual(fig.layout.paper_bgcolor, "white")

    def test_mapa_escuro_preserva_escala_e_troca_mapa_base(self):
        fig = go.Figure(go.Scattermap(lat=[-6], lon=[-57], marker={"cmin": 0, "cmax": 100}))
        fig.update_layout(map_style="carto-positron")
        escura = tema.figura_escura(fig)
        self.assertEqual(escura.layout.map.style, "carto-darkmatter")
        self.assertEqual((escura.data[0].marker.cmin, escura.data[0].marker.cmax), (0, 100))
        self.assertEqual(fig.layout.map.style, "carto-positron")
