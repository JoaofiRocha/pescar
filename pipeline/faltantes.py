# -*- coding: utf-8 -*-
"""
Etapa 2 — Rótulos de dados faltantes (DECISOES.md 7.2.3, 7.2.4 e Etapa 2).

Colunas de texto:
  "-"                              a unidade não tem a coluna (já vem da ingestão)
  "Não respondeu socioeconômico"   vazio numa pergunta do socioeconômico de quem respondeu "Não"
  "Não se aplica"                  pergunta dependente cuja pergunta-mãe torna a resposta irrelevante
  "Não informado"                  qualquer outro vazio
Colunas numéricas e de data: o vazio permanece vazio (NaN ao ler o CSV).
"""
import pandas as pd

from . import config as C


def colunas_vazias_por_unidade(df: pd.DataFrame) -> pd.DataFrame:
    """DECISOES.md 7.2.22: coluna que existe no arquivo mas está vazia para TODOS os
    respondentes de uma unidade = pergunta não feita -> '-'."""
    df = df.copy()
    respondentes = df["respondeu_socioeconomico"].eq("Sim")
    alvo = [c for c in C.COLUNAS_SOCIOECONOMICAS if c in df.columns]
    for sede_id, idx in df[respondentes].groupby("sede_id").groups.items():
        for col in alvo:
            vals = df.loc[idx, col]
            if vals.isna().all():
                df.loc[df["sede_id"].eq(sede_id), col] = C.SEM_COLUNA
    return df


def rotular_faltantes(df: pd.DataFrame) -> pd.DataFrame:
    df = colunas_vazias_por_unidade(df)
    nao_respondeu = df["respondeu_socioeconomico"].eq("Não")
    nao_texto = set(C.COLUNAS_NUMERICAS) | set(C.COLUNAS_DATA)
    colunas_texto = [c for c in df.columns
                     if c not in nao_texto and c not in ("sede_id", "sede", "ano", "arquivo_origem", "linha_origem")]

    for col in colunas_texto:
        vazio = df[col].isna()

        if col in C.DEPENDENTES:
            mae, valor = C.DEPENDENTES[col]
            m = vazio & df[mae].eq(valor)
            df.loc[m, col] = C.NAO_SE_APLICA
            vazio &= ~m

        if col in C.COLUNAS_SOCIOECONOMICAS:
            m = vazio & nao_respondeu
            df.loc[m, col] = C.NAO_RESPONDEU
            vazio &= ~m

        df.loc[vazio, col] = C.NAO_INFORMADO
    return df
