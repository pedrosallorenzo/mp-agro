"""
Simula o sistema da cooperativa: gera fazendas, talhões, plantios e colheitas
e grava no banco coop-db. A produtividade depende da chuva REAL de cada
município (Open-Meteo), para que o modelo de ML tenha um padrão real para aprender.
"""
import os
import random
from datetime import date, timedelta

import psycopg
import requests
from dotenv import load_dotenv

load_dotenv()
random.seed(42)  # mesma semente = mesmos dados sempre (reprodutível)

# (município, UF, latitude, longitude) — coordenadas aproximadas do centro do município
MUNICIPIOS = [
    ("Cascavel", "PR", -24.9555, -53.4552),
    ("Toledo", "PR", -24.7246, -53.7412),
    ("Ponta Grossa", "PR", -25.0916, -50.1668),
    ("Guarapuava", "PR", -25.3902, -51.4623),
    ("Londrina", "PR", -23.3045, -51.1696),
    ("Rio Verde", "GO", -17.7923, -50.9192),
    ("Jataí", "GO", -17.8784, -51.7204),
    ("Cristalina", "GO", -16.7676, -47.6131),
    ("Mineiros", "GO", -17.5654, -52.5537),
    ("Montividiu", "GO", -17.4439, -51.1728),
]

SAFRAS = [2021, 2022, 2023, 2024, 2025, 2026]  # ano de início de cada safra
ANO_ATUAL = 2026                                # safra 2026/2027: plantada, ainda sem colheita
N_FAZENDAS = 40

CULTURAS = {
    "soja":  {"prod_base": 62,  "chuva_ideal": 550, "ciclo_dias": (115, 130)},  # sc/ha, mm, dias
    "milho": {"prod_base": 160, "chuva_ideal": 600, "ciclo_dias": (140, 160)},
}

URL_CLIMA = "https://archive-api.open-meteo.com/v1/archive"


def buscar_chuva(lat, lon):
    """Chuva diária real (mm) do município, cobrindo todas as safras já colhidas."""
    params = {
        "latitude": lat, "longitude": lon,
        "start_date": "2021-09-01", "end_date": "2026-06-30",
        "daily": "precipitation_sum", "timezone": "America/Sao_Paulo",
    }
    resp = requests.get(URL_CLIMA, params=params, timeout=60)
    resp.raise_for_status()
    dados = resp.json()["daily"]
    return {date.fromisoformat(d): (mm or 0.0)
            for d, mm in zip(dados["time"], dados["precipitation_sum"])}


def fator_clima(chuva_mm, chuva_ideal):
    """Quanto do potencial a chuva permitiu: seca derruba, excesso também atrapalha."""
    razao = chuva_mm / chuva_ideal
    fator = 0.3 + 0.75 * min(razao, 1.0)
    if razao > 1.6:
        fator -= 0.1
    return fator


def data_plantio(uf, ano):
    """GO espera as chuvas firmarem; o PR planta um pouco antes."""
    inicio = date(ano, 10, 15) if uf == "GO" else date(ano, 9, 25)
    return inicio + timedelta(days=random.randint(0, 45))


def sujar(producao, area_plantada, area_talhao):
    """Sistemas reais têm erros de digitação: ~2% dos registros saem com problema."""
    sorteio = random.random()
    if sorteio < 0.01:
        producao *= 10                       # digitou um zero a mais
    elif sorteio < 0.015:
        producao = -producao                 # sinal invertido
    elif sorteio < 0.02:
        area_plantada = area_talhao * 1.3    # plantou mais do que cabe no talhão?
    return producao, area_plantada


def main():
    conninfo = (
        "host=localhost port=5433 dbname=cooperativa "
        f"user={os.environ['COOP_DB_USER']} password={os.environ['COOP_DB_PASSWORD']}"
    )

    print("Buscando chuva histórica dos municípios na Open-Meteo...")
    chuva = {m[0]: buscar_chuva(m[2], m[3]) for m in MUNICIPIOS}

    with psycopg.connect(conninfo) as conn, conn.cursor() as cur:
        # Limpa antes de inserir: rodar o script 2 vezes dá o mesmo resultado (idempotência)
        cur.execute("TRUNCATE colheitas, plantios, talhoes, fazendas RESTART IDENTITY")

        for i in range(1, N_FAZENDAS + 1):
            fazenda_id = f"FZ{i:03d}"
            municipio, uf, lat, lon = random.choice(MUNICIPIOS)
            areas = [round(random.uniform(30, 250), 2) for _ in range(random.randint(3, 6))]
            cur.execute("INSERT INTO fazendas VALUES (%s, %s, %s, %s, %s, %s)",
                        (fazenda_id, municipio, uf, lat, lon, round(sum(areas) * 1.15, 2)))

            for j, area_talhao in enumerate(areas, start=1):
                talhao_id = f"{fazenda_id}-T{j:02d}"
                qualidade_solo = random.uniform(0.88, 1.12)  # cada talhão tem seu potencial
                cur.execute("INSERT INTO talhoes VALUES (%s, %s, %s)",
                            (talhao_id, fazenda_id, area_talhao))

                for ano in SAFRAS:
                    cultura = "soja" if random.random() < 0.7 else "milho"
                    cfg = CULTURAS[cultura]
                    plantio = data_plantio(uf, ano)
                    area_plantada = round(area_talhao * random.uniform(0.9, 1.0), 2)

                    producao = None
                    if ano < ANO_ATUAL:  # a safra atual ainda não foi colhida
                        ciclo = random.randint(*cfg["ciclo_dias"])
                        chuva_ciclo = sum(chuva[municipio].get(plantio + timedelta(days=d), 0.0)
                                          for d in range(ciclo))
                        produtividade = (cfg["prod_base"]
                                         * fator_clima(chuva_ciclo, cfg["chuva_ideal"])
                                         * qualidade_solo
                                         * random.uniform(0.93, 1.07))
                        producao = round(produtividade * area_plantada, 2)
                        producao, area_plantada = sujar(producao, area_plantada, area_talhao)

                    cur.execute(
                        "INSERT INTO plantios (talhao_id, safra, cultura, area_plantada_ha, data_plantio) "
                        "VALUES (%s, %s, %s, %s, %s) RETURNING plantio_id",
                        (talhao_id, f"{ano}/{ano + 1}", cultura, round(area_plantada, 2), plantio))
                    plantio_id = cur.fetchone()[0]

                    if producao is not None:
                        cur.execute(
                            "INSERT INTO colheitas (plantio_id, data_colheita, producao_sacas) "
                            "VALUES (%s, %s, %s)",
                            (plantio_id, plantio + timedelta(days=ciclo), producao))

    print("Pronto! Banco da cooperativa populado.")


if __name__ == "__main__":
    main()