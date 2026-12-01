# -*- coding: utf-8 -*-
"""Aba Renda e moradia."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pipeline import dashboard_dados as D
from . import frases
from .comum import AZUL, SEQ, barras_h, grafico, resposta


def mostrar(df, q):
    st.subheader("As unidades estão alcançando o público prioritário (baixa renda)?")
    t = D.renda_pc_100(df)
    b, media = D.bullet(df)   # ordem crescente de % baixa renda: a maior fica no topo
    resposta(frases.renda, b, media, t)
    fig = px.bar(t, x="pct", y="sede", color="faixa_renda_per_capita", orientation="h",
                 category_orders={"faixa_renda_per_capita": D.ORDEM_RENDA_PC},
                 color_discrete_sequence=["#184f95", AZUL, "#86b6ef", "#e8e7e3"],
                 labels={"pct": "%", "sede": "", "faixa_renda_per_capita": ""})
    fig.add_vline(x=media, line_dash="dash", line_color="#ff7f0e", line_width=2,
                  annotation_text=f"média {media:.1f}%".replace(".", ","), annotation_position="top")
    fig.update_layout(barmode="stack", legend=dict(orientation="h", yanchor="bottom", y=1.06, x=0),
                      yaxis=dict(categoryorder="array", categoryarray=list(b["sede"])))
    grafico(fig, max(350, 24 * t["sede"].nunique() + 120))
    st.caption("Baixa renda = as duas primeiras faixas (até ½ SM per capita), critério do CadÚnico "
               "(Decreto 11.016/2022, art. 5º, II). Unidades ordenadas por % de baixa renda; a linha tracejada é "
               "a média das unidades: se o 2º azul passa dela, a unidade está acima da média. ")

    c1, c2 = st.columns(2)
    with c1:
        fig = barras_h(D.contagem(q["faixa_renda"], D.ORDEM_FAIXA_RENDA), titulo="Renda familiar (salários mínimos)")
        fig.update_layout(yaxis=dict(categoryorder="array", categoryarray=D.ORDEM_FAIXA_RENDA[::-1]))
        grafico(fig, 320)
    with c2:
        grafico(barras_h(D.contagem(q["moradia_tipo"]), titulo="Situação da moradia"), 320)

    st.subheader("Como é a composição familiar, por faixa de renda?")
    comp = D.composicao(df)
    if comp["media"].notna().any():
        fig = px.bar(comp, x="media", y="faixa_renda_per_capita", color="membro", orientation="h",
                     category_orders={"faixa_renda_per_capita": D.ORDEM_RENDA_PC},
                     labels={"media": "Média de pessoas por casa", "faixa_renda_per_capita": "", "membro": ""},
                     hover_data={"casas": True})
        fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.1))
        grafico(fig, 360)
        st.caption("Só as 9 unidades Minoria de 2025 (formulário longo) têm essas perguntas.")
    else:
        st.info("Composição familiar só existe nas unidades Minoria; ajuste os filtros.")
