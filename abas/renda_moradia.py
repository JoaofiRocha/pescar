# -*- coding: utf-8 -*-
"""Aba Renda e moradia."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pipeline import dashboard_dados as D
from .comum import AZUL, SEQ, barras_h, grafico


def mostrar(df, q):
    st.subheader("As unidades estão alcançando o público prioritário (baixa renda)?")
    b, media = D.bullet(df)
    fig = go.Figure()
    for x0, x1, cor in [(0, 60, "#e8e7e3"), (60, 80, "#d6d5d0"), (80, 100, "#c3c2b7")]:
        fig.add_vrect(x0=x0, x1=x1, fillcolor=cor, opacity=0.6, layer="below", line_width=0)
    fig.add_trace(go.Bar(x=b["pct_baixa_renda"], y=b["sede"], orientation="h", width=0.45, marker_color=AZUL,
                         customdata=b["respondentes"],
                         hovertemplate="%{y}<br>%{x:.1f}% baixa renda<br>%{customdata} respondentes<extra></extra>"))
    fig.add_vline(x=media, line_dash="dash", line_color="#0b0b0b",
                  annotation_text=f"média {media:.1f}%".replace(".", ","), annotation_position="top")
    fig.update_layout(xaxis=dict(range=[0, 100], title="% de inscritos com renda per capita até ½ SM"), showlegend=False)
    grafico(fig, max(350, 24 * len(b) + 120))
    st.caption("Faixas de fundo: abaixo de 60% · 60–80% · acima de 80%. Baixa renda = critério do CadÚnico "
               "(Decreto 11.016/2022, art. 5º, II).")

    with st.expander("Distribuição completa por unidade (faixas de renda per capita)"):
        t = D.renda_pc_100(df)
        fig = px.bar(t, x="pct", y="sede", color="faixa_renda_per_capita", orientation="h",
                     category_orders={"faixa_renda_per_capita": D.ORDEM_RENDA_PC},
                     color_discrete_sequence=["#184f95", AZUL, "#86b6ef", "#e8e7e3"],
                     labels={"pct": "%", "sede": "", "faixa_renda_per_capita": ""})
        fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.05))
        grafico(fig, max(350, 24 * t["sede"].nunique() + 120))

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
