"""
Extração (o E do ELT): copia as tabelas do sistema da cooperativa para a camada RAW
do data lake, sem transformar nada. Uma "foto" por dia de extração.
"""
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine

load_dotenv()

TABELAS = ["fazendas", "talhoes", "plantios", "colheitas"]
RAW_DIR = Path("data/raw/cooperativa")


def criar_engine():
    url = URL.create(
        "postgresql+psycopg",
        username=os.environ["COOP_DB_USER"],
        password=os.environ["COOP_DB_PASSWORD"],
        host=os.getenv("COOP_DB_HOST", "localhost"),
        port=int(os.getenv("COOP_DB_PORT", "5433")),
        database="cooperativa",
    )
    return create_engine(url)


def extrair_tabela(engine, tabela, data_extracao, extraido_em):
    df = pd.read_sql(f"SELECT * FROM {tabela}", engine)
    df["_extraido_em"] = extraido_em  # metadado: quando esse dado foi capturado

    destino = RAW_DIR / tabela / f"data_extracao={data_extracao}"
    destino.mkdir(parents=True, exist_ok=True)
    df.to_parquet(destino / f"{tabela}.parquet", index=False)
    print(f"  {tabela}: {len(df)} linhas -> {destino}")


def main():
    agora = datetime.now(ZoneInfo("America/Sao_Paulo"))
    data_extracao = agora.date().isoformat()
    engine = criar_engine()

    print(f"Extraindo sistema da cooperativa ({data_extracao})...")
    for tabela in TABELAS:
        extrair_tabela(engine, tabela, data_extracao, agora)


if __name__ == "__main__":
    main()