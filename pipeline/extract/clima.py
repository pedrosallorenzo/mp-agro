"""
Extração de clima (Open-Meteo) para a camada RAW.
  --modo historico: carga única com todo o passado (backfill), via API de arquivo
  --modo diario:    últimos 7 dias + previsão dos próximos 16, via API de previsão
A resposta da API é salva como veio (JSON), um arquivo por município.
"""
import argparse
import json
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import requests

FUSO = ZoneInfo("America/Sao_Paulo")
RAW_FAZENDAS = Path("data/raw/cooperativa/fazendas")
RAW_CLIMA = Path("data/raw/clima")

URL_HISTORICO = "https://archive-api.open-meteo.com/v1/archive"
URL_PREVISAO = "https://api.open-meteo.com/v1/forecast"
INICIO_HISTORICO = "2021-09-01"
VARIAVEIS = "temperature_2m_max,temperature_2m_min,precipitation_sum,et0_fao_evapotranspiration"


def slug(texto):
    """'Jataí' -> 'jatai', 'Ponta Grossa' -> 'ponta_grossa'. Nome de arquivo sem acento nem espaço."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower().replace(" ", "_")


def localidades():
    """Municípios das fazendas, lidos da última extração da cooperativa."""
    df = pd.read_parquet(RAW_FAZENDAS)
    df["data_extracao"] = df["data_extracao"].astype(str)
    df = df[df["data_extracao"] == df["data_extracao"].max()]
    return df[["municipio", "uf", "latitude", "longitude"]].drop_duplicates()


def chamar_api(url, params, tentativas=3):
    """Chama a API e, se falhar, tenta de novo esperando cada vez mais (2s, 4s...)."""
    for tentativa in range(1, tentativas + 1):
        try:
            resp = requests.get(url, params=params, timeout=60)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as erro:
            if tentativa == tentativas:
                raise
            espera = 2 ** tentativa
            print(f"    falhou ({erro}); nova tentativa em {espera}s...")
            time.sleep(espera)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--modo", choices=["historico", "diario"], required=True)
    modo = parser.parse_args().modo

    hoje = datetime.now(FUSO).date()
    destino = RAW_CLIMA / modo / f"data_extracao={hoje.isoformat()}"
    destino.mkdir(parents=True, exist_ok=True)
    print(f"Extraindo clima (modo {modo}) para {destino}...")

    for loc in localidades().itertuples():
        params = {
            "latitude": float(loc.latitude),
            "longitude": float(loc.longitude),
            "daily": VARIAVEIS,
            "timezone": "America/Sao_Paulo",
        }
        if modo == "historico":
            url = URL_HISTORICO
            # a API de arquivo tem alguns dias de atraso; o modo diário cobre esse buraco
            params |= {"start_date": INICIO_HISTORICO,
                       "end_date": (hoje - timedelta(days=7)).isoformat()}
        else:
            url = URL_PREVISAO
            params |= {"past_days": 7, "forecast_days": 16}

        resposta = chamar_api(url, params)
        resposta["_municipio"] = loc.municipio      # metadados nossos, com "_" na frente
        resposta["_uf"] = loc.uf
        resposta["_extraido_em"] = datetime.now(FUSO).isoformat()

        arquivo = destino / f"{loc.uf.lower()}_{slug(loc.municipio)}.json"
        arquivo.write_text(json.dumps(resposta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  {loc.municipio}/{loc.uf}: {len(resposta['daily']['time'])} dias -> {arquivo.name}")

        time.sleep(1)  # boa educação com API pública: não disparar tudo de uma vez


if __name__ == "__main__":
    main()