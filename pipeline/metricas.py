# -*- coding: utf-8 -*-
"""
Etapa 6 — Novas métricas (DECISOES.md 7.2.38 a 7.2.40).

faixa_etaria            a partir de idade_inscricao
renda_per_capita        renda_familiar / (pessoas_moram + 1)   — o jovem não está em pessoas_moram (7.2.39)
faixa_renda_per_capita  Até R$ 218 (extrema pobreza — Lei 14.601/2023, art. 5º, II)
                        Até ½ SM (baixa renda — Decreto 11.016/2022, art. 5º, II)
                        ½ a 1 SM · Acima de 1 SM
faixa_renda             renda familiar em SM: Até 1 · 1 a 2 · 2 a 3 · 3 a 5 · Acima de 5
                        (renda vazia, inclusive a antiga renda 0, = Não informado — DECISOES.md 7.2.53)
SM de referência: um único valor, o mais recente cadastrado em config.SALARIO_MINIMO (DECISOES.md 7.2.43)
Linhas deslocadas (7.2.33) não recebem métricas socioeconômicas.
"""
import numpy as np
import pandas as pd

from . import config as C
from .outliers import numero_br


def salario_minimo_referencia() -> float:
    """DECISOES.md 7.2.43: SM mais recente cadastrado, igual para todas as inscrições."""
    return C.SALARIO_MINIMO[max(C.SALARIO_MINIMO)]


def faixa_etaria(idade):
    if pd.isna(idade):
        return C.NAO_INFORMADO
    for lo, hi, rotulo in C.FAIXAS_ETARIAS:
        if (lo is None or idade >= lo) and (hi is None or idade <= hi):
            return rotulo
    return C.NAO_INFORMADO


def calcular_metricas(df: pd.DataFrame, log: list) -> pd.DataFrame:
    df = df.copy()
    idade = pd.to_numeric(df["idade_inscricao"], errors="coerce")
    df.insert(df.columns.get_loc("idade_inscricao") + 1, "faixa_etaria", idade.map(faixa_etaria))

    renda = df["renda_familiar"].map(lambda v: np.nan if v is pd.NA or v == C.SEM_COLUNA else numero_br(v))
    moram = df["pessoas_moram"].map(lambda v: np.nan if v is pd.NA or v == C.SEM_COLUNA else numero_br(v))
    valido = df["linha_deslocada"].eq("Não")
    per_capita = (renda / (moram + 1)).where(valido)

    sm = salario_minimo_referencia()
    anos_sem_sm = sorted(set(pd.to_numeric(df["ano"], errors="coerce").dropna().astype(int)) - set(C.SALARIO_MINIMO))
    if anos_sem_sm:
        log.append(("(config)", f"anos sem salário mínimo cadastrado: {anos_sem_sm} (referência usada: R$ {sm:.2f})", "", ""))
    faixa = np.select(
        [per_capita.isna(), per_capita <= C.LINHA_EXTREMA_POBREZA, per_capita <= sm / 2, per_capita <= sm],
        [C.NAO_INFORMADO, "Até R$ 218 (extrema pobreza)", "Até ½ SM (baixa renda)", "½ a 1 SM"],
        default="Acima de 1 SM")
    # Quem não respondeu o socioeconômico mantém esse rótulo
    faixa = pd.Series(faixa, index=df.index).mask(df["respondeu_socioeconomico"].eq("Não"), C.NAO_RESPONDEU)

    renda_v = renda.where(valido)
    em_sm = renda_v / sm
    faixa_r = np.select(
        [renda_v.isna(), em_sm <= 1, em_sm <= 2, em_sm <= 3, em_sm <= 5],
        [C.NAO_INFORMADO, "Até 1 SM", "1 a 2 SM", "2 a 3 SM", "3 a 5 SM"],
        default="Acima de 5 SM")
    faixa_r = pd.Series(faixa_r, index=df.index).mask(df["respondeu_socioeconomico"].eq("Não"), C.NAO_RESPONDEU)

    pos = df.columns.get_loc("renda_familiar") + 1
    df.insert(pos, "faixa_renda", faixa_r)
    df.insert(pos + 1, "renda_per_capita", per_capita.round(2))
    df.insert(pos + 2, "faixa_renda_per_capita", faixa)
    return df
