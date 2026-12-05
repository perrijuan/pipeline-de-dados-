# ADR 001 · pandas para a demonstração local

**Estado** · Adotado para o modo de demonstração.

A demonstração trabalha com um lote pequeno, com regras explícitas de chave, junções e agregações. Pandas permite inspecionar as tabelas intermediárias no próprio Python e iniciar com um ambiente local que dispensa JVM e cluster.

As junções em memória precisam de folga adicional além do tamanho dos arquivos. Antes de processar o histórico completo, medir linhas, memória e tempo por partição de ano. Se uma partição ultrapassar a memória disponível, avaliar DuckDB para ler Parquet, realizar junções e despejar intermediários em disco. Avaliar Spark quando o volume, o tempo ou a concorrência exigirem execução distribuída.
