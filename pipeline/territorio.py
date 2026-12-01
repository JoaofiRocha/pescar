# -*- coding: utf-8 -*-
"""
Território — casamento dos bairros de Porto Alegre com a malha oficial (DECISOES.md 7.2.54).

Malha: dados/geo/bairros_poa.geojson — 94 bairros da Lei Complementar 12.112/2016
(dadosabertos.poa.br, convertida para WGS84 e simplificada).

bairro_poa: nome oficial do bairro quando a cidade é Porto Alegre e o texto digitado casa com a malha.
  1. normalização: caixa, acentos, espaços, prefixo "Bairro", abreviações (Cel., Jd., Sta.);
  2. apelidos explícitos (APELIDOS), só para formas inequívocas;
  3. o que não casar = "Não identificado" — sem correção aproximada automática.
Fora de Porto Alegre = "Não se aplica". Rótulos de faltante (-, Não respondeu…) são mantidos.
"""
import json
import re
import unicodedata

import pandas as pd

from . import config as C

ARQ_BAIRROS_POA = C.PASTA_DADOS / "geo" / "bairros_poa.geojson"
ARQ_MUNICIPIOS = C.PASTA_DADOS / "geo" / "municipios.csv"   # IBGE: código, nome, latitude, longitude, codigo_uf
NAO_IDENTIFICADO = "Não identificado"

# Forma normalizada digitada -> forma normalizada do bairro oficial
APELIDOS = {
    "santa teresa": "santa tereza",
    "aparicio borges": "coronel aparicio borges",
    "partenom": "partenon", "partenhon": "partenon", "paternon": "partenon",
    "santa rosa": "santa rosa de lima",
    "restinga nova": "restinga", "restinga velha": "restinga",
    "vila farrapos": "farrapos",
    # as ilhas formam o bairro Arquipélago
    "ilha da pintada": "arquipelago", "ilha das flores": "arquipelago",
    "arquipelago ilha da pintada": "arquipelago", "ilha das flores arquipelago": "arquipelago",
    "passo d areia": "passo da areia", "passos das pedras": "passo das pedras",
    "jardim dona leopoldina": "jardim leopoldina", "leopoldina": "jardim leopoldina",
    "centro": "centro historico",
    "lindoia": "jardim lindoia",
    # "São José" (Morro da Cruz, junto ao Partenon) = bairro oficial Vila São José
    "sao jose": "vila sao jose",
}

_ABREV = [(r"^cel\b\.?\s*", "coronel "), (r"^jd\b\.?\s*", "jardim "), (r"^jdm\b\.?\s*", "jardim "),
          (r"^sta\b\.?\s*", "santa "), (r"^bairro\s+", "")]


def chave(texto) -> str:
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[’'`´]", " ", t)
    t = re.sub(r"[^a-z0-9 ]+", " ", t)
    t = " ".join(t.split())
    for padrao, troca in _ABREV:
        t = re.sub(padrao, troca, t).strip()
    return " ".join(t.split())


def bairros_oficiais() -> dict:
    """chave normalizada -> nome oficial (como está na malha)."""
    geo = json.loads(ARQ_BAIRROS_POA.read_text(encoding="utf-8"))
    return {chave(f["id"]): f["id"] for f in geo["features"]}


def bairro_poa(df: pd.DataFrame) -> pd.Series:
    oficiais = bairros_oficiais()
    rotulos = {C.SEM_COLUNA, C.NAO_RESPONDEU, C.NAO_SE_APLICA, C.NAO_INFORMADO}

    def casar(b):
        if pd.isna(b) or str(b).strip() == "":
            return C.NAO_INFORMADO
        if b in rotulos:
            return b
        k = chave(b)
        return oficiais.get(APELIDOS.get(k, k), NAO_IDENTIFICADO)

    em_poa = df["cidade"].eq("Porto Alegre")
    return df["bairro"].where(em_poa).map(casar).where(em_poa, C.NAO_SE_APLICA)


def adicionar_bairro_poa(df: pd.DataFrame, log: list) -> pd.DataFrame:
    df = df.copy()
    col = bairro_poa(df)
    df.insert(df.columns.get_loc("bairro") + 1, "bairro_poa", col)
    n_poa = df["cidade"].eq("Porto Alegre").sum()
    n_nao = col.eq(NAO_IDENTIFICADO).sum()
    log.append(("(território)", f"bairros de Porto Alegre não identificados na malha oficial: {n_nao} de {n_poa}", "", ""))
    return df
