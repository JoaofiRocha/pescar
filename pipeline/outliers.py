# -*- coding: utf-8 -*-
"""
Etapa 4 — Outliers das colunas numéricas (DECISOES.md 7.2.27 a 7.2.32, 7.2.53).

Princípio (DECISOES.md 7.2.21): valor inválido vira VAZIO — nenhum valor é inventado
ou movido de coluna. Cada alteração é registrada na coluna `ajustes`.
Linhas deslocadas (linha_deslocada = Sim) ficam para a Etapa 5.
"""
import re

import numpy as np
import pandas as pd

from . import config as C

RENDA_MIN_VALIDA = 100        # 0 a 99 -> vazio (renda 0 também é outlier: DECISOES.md 7.2.53)
RENDA_MAX_VALIDA = 30000      # >= 30 mil -> vazio (telefones, centavos sem vírgula)
PESSOAS_MORAM_MAX = 15        # > 15 -> vazio
COMPOSICAO = ["criancas_0_3", "criancas_4_12", "adolescentes_13_18", "idosos_65_mais", "pessoas_deficiencia_casa"]


def numero_br(v):
    """'3.000' -> 3000 ; '1.518,50' -> 1518.5 ; '1500' -> 1500 ; texto -> NaN."""
    if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NA:
        return np.nan
    t = str(v).replace("R$", "").strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", t):
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d+,\d+", t):
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return np.nan


def _formatar(x):
    if pd.isna(x):
        return pd.NA
    return str(int(x)) if float(x).is_integer() else f"{x:.2f}"


def tratar_outliers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    ajustes = {i: [] for i in df.index}
    alvo = df["linha_deslocada"].eq("Não")

    def anotar(mask, texto):
        for i in df.index[mask]:
            ajustes[i].append(texto)

    def num(col):
        s = df[col].where(df[col] != C.SEM_COLUNA)
        return s.map(numero_br)

    # ---- renda_familiar -----------------------------------------------------
    bruto = df["renda_familiar"]
    renda = num("renda_familiar")
    renda_original = renda.copy()
    formato_br = alvo & bruto.astype(str).str.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?").fillna(False)
    anotar(formato_br, "renda_familiar: formato brasileiro convertido (ex.: 3.000 -> 3000)")
    texto_invalido = alvo & bruto.notna() & (bruto != C.SEM_COLUNA) & renda.isna()
    anotar(texto_invalido, "renda_familiar: texto não numérico -> vazio")
    zero = alvo & (renda == 0)
    anotar(zero, "renda_familiar: 0 -> vazio (renda não informada)")    # DECISOES.md 7.2.53
    baixa = alvo & (renda > 0) & (renda < RENDA_MIN_VALIDA)
    anotar(baixa, "renda_familiar: entre 1 e 99 -> vazio")
    alta = alvo & (renda >= RENDA_MAX_VALIDA)
    anotar(alta, "renda_familiar: >= 30 mil (telefone/centavos sem vírgula) -> vazio")
    renda[zero | baixa | alta] = np.nan

    # ---- pessoas_moram --------------------------------------------------------
    moram = num("pessoas_moram")
    muitas = alvo & (moram > PESSOAS_MORAM_MAX)
    anotar(muitas, "pessoas_moram: mais de 15 -> vazio")
    moram[muitas] = np.nan
    casa = moram + 1                                    # quem mora com o jovem + o jovem
    limite = casa.fillna(PESSOAS_MORAM_MAX + 1)          # sem pessoas_moram válido, usa o teto

    # ---- pessoas_trabalham ------------------------------------------------------
    trab = num("pessoas_trabalham")
    excede = alvo & (trab > limite)
    grupo_b = excede & (trab >= RENDA_MIN_VALIDA) & renda_original.notna() & (renda_original <= limite)   # valores trocados
    igual = excede & (trab == renda)
    anotar(igual, "pessoas_trabalham: renda digitada (igual à renda_familiar) -> vazio")
    anotar(grupo_b, "pessoas_trabalham/renda_familiar: valores trocados -> ambos vazios")
    anotar(excede & ~igual & ~grupo_b, "pessoas_trabalham: maior que a casa -> vazio")
    trab[excede] = np.nan
    renda[grupo_b] = np.nan                              # DECISOES.md 7.2.32, opção B2

    # ---- composição familiar ----------------------------------------------------
    novos = {}
    for col in COMPOSICAO:
        x = num(col)
        maior = alvo & (x > limite)
        anotar(maior, f"{col}: maior que a casa -> vazio")
        x[maior] = np.nan
        novos[col] = x

    # ---- grava de volta, preservando o "-" -------------------------------------
    for col, serie in [("renda_familiar", renda), ("pessoas_moram", moram), ("pessoas_trabalham", trab), *novos.items()]:
        tem_coluna = df[col] != C.SEM_COLUNA
        df.loc[tem_coluna, col] = serie[tem_coluna].map(_formatar)

    # ---- idade na inscrição (DECISOES.md 7.2.30, 7.2.49) ---------------------------
    # Idade declarada pelo jovem no questionário ("QUAL SUA IDADE"), que é a idade no dia da
    # inscrição. Quem não a tem (não respondeu o socioeconômico, linha deslocada ou valor
    # incoerente com a data de nascimento) fica com o cálculo ano da inscrição − ano de nascimento.
    nasc = pd.to_datetime(df["data_nascimento"], errors="coerce")
    calculada = pd.to_numeric(df["ano"], errors="coerce") - nasc.dt.year
    declarada = num("idade_declarada")
    incoerente = alvo & declarada.notna() & ((declarada - calculada).abs() > C.IDADE_DECLARADA_TOLERANCIA)
    anotar(incoerente, "idade_declarada: incoerente com a data de nascimento (diferença > 2 anos) -> vazio")
    declarada[incoerente | ~alvo] = np.nan
    tem_coluna = df["idade_declarada"] != C.SEM_COLUNA
    df.loc[tem_coluna, "idade_declarada"] = declarada[tem_coluna].map(_formatar)

    usa_declarada = declarada.notna()
    idade_insc = declarada.where(usa_declarada, calculada)
    pos = df.columns.get_loc("idade_declarada") + 1
    df.insert(pos, "idade_inscricao", idade_insc.map(_formatar))
    df.insert(pos + 1, "idade_inscricao_origem",
              np.where(usa_declarada, "Declarada", np.where(calculada.notna(), "Calculada", C.NAO_INFORMADO)))

    df["ajustes"] = pd.Series({i: "; ".join(a) if a else pd.NA for i, a in ajustes.items()})
    return df


def resumo_ajustes(df: pd.DataFrame) -> pd.Series:
    return df["ajustes"].dropna().str.split("; ").explode().value_counts()
