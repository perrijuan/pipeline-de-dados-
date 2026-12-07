# Airflow do ETL diário do PS Impacta (ver dags/etl_diario.py e o README).
FROM apache/airflow:3.4.0-python3.12
USER airflow
# Ambiente separado com as bibliotecas do pipeline, nas versões do requirements.txt.
# O código não é copiado: roda do clone montado pelo compose.yaml, no mesmo caminho.
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/etl-venv \
 && /home/airflow/etl-venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt
