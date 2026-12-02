"""Configuração do pipeline: caminhos, anos e URLs das fontes públicas."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"

ANOS = list(range(2013, 2024))  # 2013–2023

# UFs com municípios na Amazônia Legal. O MA entra só em parte: o filtro
# final usa a lista oficial do IBGE (AMAZONIA_LEGAL_CSV).
UFS_AML = {"AC", "AM", "AP", "PA", "RO", "RR", "TO", "MT", "MA"}

SICOR_BASE = "https://www.bcb.gov.br/htms/sicor"
SICOR_OPERACAO = SICOR_BASE + "/DadosBrutos/SICOR_OPERACAO_BASICA_ESTADO_{ano}.gz"
SICOR_COMPLEMENTO = SICOR_BASE + "/DadosBrutos/SICOR_COMPLEMENTO_OPERACAO_BASICA.gz"
SICOR_EMPREENDIMENTO = SICOR_BASE + "/Empreendimento.csv"
SICOR_CATEG_EMITENTE = SICOR_BASE + "/CategoriaEmitente.csv"
SICOR_PROGRAMA = SICOR_BASE + "/Programa.csv"

PRODES_MUNICIPAL = (
    "http://www.dpi.inpe.br/prodesdigital/tabelatxt.php"
    "?ano=2023&estado=&ordem=MUNICIPIO&type=tabela&output=txt&"
)

AMAZONIA_LEGAL_XLSX = (
    "https://geoftp.ibge.gov.br/organizacao_do_territorio/estrutura_territorial/"
    "amazonia_legal/2022/Mun_Amazonia_Legal_2022.xlsx"
)
# Alternativa manual: CSV com a coluna cod_ibge (7 dígitos), um município por linha.
AMAZONIA_LEGAL_CSV = RAW / "amazonia_legal_municipios.csv"

# Instrumento 99 = "Termo de Adesão ao Proagro": não é financiamento.
INSTRUMENTOS_EXCLUIDOS = {"99"}
