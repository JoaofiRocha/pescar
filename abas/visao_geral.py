# -*- coding: utf-8 -*-
"""Aba Visão geral / Unidades."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pipeline import dashboard_dados as D
from . import frases
from .comum import AZUL, SEQ, barras_h, grafico, resposta


def mostrar(df, q):
    k = D.kpis(df)
    c = st.columns(4)
    c[0].metric("Inscritos", f"{k['inscritos']:,}".replace(",", "."))
    c[1].metric("Unidades", k["unidades"])
    c[2].metric("Idade mediana na inscrição", f"{k['idade_mediana']:.0f} anos")
    c[3].metric("Baixa renda (até ½ SM per capita)", f"{k['pct_baixa_renda']:.1f}%".replace(".", ","))

    st.subheader("Quais unidades atraem mais inscritos, e com que faixa etária?")
    t = D.treemap(df)
    resposta(frases.unidades, t)
    fig = px.treemap(t, path=[px.Constant("Todas as unidades"), "sede", "faixa_etaria"], values="inscritos",
                     color="pct_baixa_renda", color_continuous_scale=SEQ, range_color=[50, 100],
                     labels={"pct_baixa_renda": "% baixa renda"})
    fig.update_traces(hovertemplate="<b>%{label}</b><br>%{value} inscritos<br>% baixa renda: %{color:.1f}<extra></extra>")
    grafico(fig, 520)

    st.subheader("Por quais canais os jovens chegam ao Pescar?")
    col1, col2 = st.columns([2, 1])
    mat = D.canais(df)
    resposta(frases.canais, D.canais_total(df))
    with col1:
        fig = px.imshow(mat, text_auto=".0f", aspect="auto", color_continuous_scale=SEQ,
                        labels=dict(x="Canal", y="Unidade", color="% citou"))
        grafico(fig, max(350, 22 * len(mat) + 120))
    with col2:
        grafico(barras_h(D.canais_total(df), x="pct", y="canal", titulo="Todas as unidades"), max(350, 22 * len(mat) + 120))

    st.subheader("O que mudou entre os anos?")
    comp = D.comparacao_anos(df)
    if comp.empty:
        st.info("Selecione dois anos para comparar.")
    else:
        a, b = comp["ano_a"].iat[0], comp["ano_b"].iat[0]
        resposta(frases.anos, comp)
        xs, ys = [], []
        for _, r in comp.iterrows():
            xs += [r["inscritos_a"], r["inscritos_b"], None]
            ys += [r["sede"], r["sede"], None]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#c3c2b7", width=3), showlegend=False,
                                 hoverinfo="skip"))
        # mesma dica nos dois pontos e no meio da linha (DECISOES.md 7.2.69): a, b, variação absoluta e %
        pct = (comp["variacao"] / comp["inscritos_a"] * 100).where(comp["inscritos_a"] > 0)
        pct_txt = [("+" if v > 0 else "") + f"{v:.0f}%".replace(".", ",") if pd.notna(v) else "—" for v in pct]
        dados = list(zip(comp["inscritos_a"], comp["inscritos_b"], comp["variacao"], pct_txt))
        dica = ("<b>%{y}</b><br>" + str(a) + ": %{customdata[0]} inscritos<br>" + str(b) + ": %{customdata[1]} inscritos"
                "<br>variação: %{customdata[2]:+} (%{customdata[3]})<extra></extra>")
        fig.add_trace(go.Scatter(x=(comp["inscritos_a"] + comp["inscritos_b"]) / 2, y=comp["sede"], mode="markers",
                                 marker=dict(size=18, opacity=0), customdata=dados, hovertemplate=dica,
                                 showlegend=False))   # ponto invisível no meio: passar o mouse na linha mostra a dica
        fig.add_trace(go.Scatter(x=comp["inscritos_a"], y=comp["sede"], mode="markers", name=str(a),
                                 marker=dict(size=11, color="#86b6ef"), customdata=dados, hovertemplate=dica))
        fig.add_trace(go.Scatter(x=comp["inscritos_b"], y=comp["sede"], mode="markers", name=str(b),
                                 marker=dict(size=11, color=AZUL), customdata=dados, hovertemplate=dica))
        fig.update_layout(xaxis_title="Inscritos", yaxis=dict(categoryorder="array", categoryarray=list(comp["sede"])),
                          legend=dict(orientation="h", y=1.05))
        grafico(fig, max(350, 26 * len(comp) + 100))
