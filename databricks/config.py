"""Onde o modo Databricks lê e grava. Se o seu catálogo tiver outro nome, troque só aqui."""
CATALOGO = "workspace"  # catálogo padrão do Databricks Free Edition
SCHEMA = "ps_impacta"
INSERCAO = f"/Volumes/{CATALOGO}/{SCHEMA}/insercao"  # o Colab envia os arquivos baixados para cá


def preparar(spark):
    """Todas as tabelas (bronze_*, prata_*, quarentena_*, ouro_*) ficam em CATALOGO.SCHEMA."""
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOGO}.{SCHEMA}")
    spark.sql(f"CREATE VOLUME IF NOT EXISTS {CATALOGO}.{SCHEMA}.insercao")
    spark.sql(f"USE {CATALOGO}.{SCHEMA}")


def rodar_sql(spark, texto):
    """Roda um texto SQL comando a comando (o Spark executa um comando por vez).
    Corta só no ";" que fecha a linha, então ";" dentro de comentário ou texto não quebra o comando."""
    import re
    for comando in re.split(r";[ \t]*(?:--[^\n]*)?$", texto, flags=re.M):
        if any(l.strip() and not l.strip().startswith("--") for l in comando.splitlines()):
            spark.sql(comando)
