# -*- coding: utf-8 -*-
"""
Etapa 5 — Linhas deslocadas e duplicadas (DECISOES.md 7.2.33, 7.2.36)
e classificação Maioria/Minoria por linha (DECISOES.md 7.2.26, 7.2.35).
"""
import pandas as pd

from . import config as C

ROTULOS = {C.SEM_COLUNA, C.NAO_RESPONDEU, C.NAO_SE_APLICA, C.NAO_INFORMADO}


# ---------------------------------------------------------------------------
# Duplicadas: o sistema de origem gera uma linha por tipo de deficiência.
# Mantém a primeira linha de cada candidato e exclui as repetidas.
# ---------------------------------------------------------------------------
def remover_duplicadas(df: pd.DataFrame):
    chave = ["sede_id", "codigo_candidato"]
    dup = df.duplicated(chave, keep="first")
    n_por_candidato = df.groupby(chave)["codigo_candidato"].transform("size")
    mantidas = ~dup & (n_por_candidato > 1)
    nota = "duplicata: " + n_por_candidato.astype(str) + " linhas no arquivo (uma por tipo de deficiência); repetidas excluídas"
    df = df.copy()
    df.loc[mantidas, "ajustes"] = df.loc[mantidas, "ajustes"].fillna("").str.cat(
        nota[mantidas], sep="; ").str.strip("; ")
    return df[~dup].reset_index(drop=True), int(dup.sum())


# ---------------------------------------------------------------------------
# Maioria / Minoria
# ---------------------------------------------------------------------------
def tem_dados(serie: pd.Series) -> bool:
    return serie.map(lambda v: not (pd.isna(v) or v in ROTULOS)).any()


def classificar_colunas(df: pd.DataFrame, colunas) -> pd.Series:
    """Coluna -> 'Maioria' / 'Minoria' pela divisão FIXA de config.COLUNAS_MINORIA (DECISOES.md 7.2.45)."""
    return pd.Series({c: C.classe_coluna(c) for c in colunas})


def colunas_quantidade_por_linha(df: pd.DataFrame, colunas) -> tuple[pd.DataFrame, pd.Series]:
    """Unidade com dados em alguma coluna da Minoria -> todas as suas linhas = 'Minoria'."""
    classe = classificar_colunas(df, colunas)
    minoria = list(classe[classe == "Minoria"].index)
    if minoria:
        unid_minoria = df.groupby("sede_id")[minoria].apply(lambda g: any(tem_dados(g[c]) for c in minoria))
    else:
        unid_minoria = pd.Series(False, index=df["sede_id"].unique())
    df = df.copy()
    df.insert(df.columns.get_loc("arquivo_origem"), "colunasQuantidade",
              df["sede_id"].map(unid_minoria).map({True: "Minoria", False: "Maioria"}))
    return df, classe
