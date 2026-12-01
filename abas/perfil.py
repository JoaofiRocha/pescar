# -*- coding: utf-8 -*-
"""Aba Perfil do jovem."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pipeline import dashboard_dados as D
from . import frases
from .comum import AZUL, SEQ, barras_h, grafico, resposta


def mostrar(df, q):
    st.subheader("Qual é o perfil típico de quem se inscreve?")
    resposta(frases.perfil_tipico, df, q)
    c = st.columns(3)
    paineis = [("Sexo", df["sexo"], None), ("Raça/cor", df["raca"], None),
               ("Faixa etária na inscrição", df["faixa_etaria"], D.ORDEM_FAIXA_ETARIA),
               ("Estuda atualmente", q["estuda_atualmente"], None), ("Turno das aulas", q["horario_aulas"], None)]
    for i, (titulo, serie, ordem) in enumerate(paineis):
        with c[i % 3]:
            fig = barras_h(D.contagem(serie, ordem), titulo=titulo)
            if ordem:
                fig.update_layout(yaxis=dict(categoryorder="array", categoryarray=ordem[::-1]))
            grafico(fig, 260)

    st.subheader("O perfil muda de uma unidade para outra?")
    pct, diff = D.heatmap_perfil(df)
    resposta(frases.perfil_unidades, pct)
    ordenar_por = st.selectbox("Ordenar unidades por", list(pct.columns), index=3)
    ordem = pct.sort_values(ordenar_por, ascending=False).index
    pct, diff = pct.loc[ordem], diff.loc[ordem]
    fig = go.Figure(go.Heatmap(z=diff.values, x=list(diff.columns), y=list(diff.index), text=pct.values,
                               texttemplate="%{text:.0f}%", colorscale="RdBu", zmid=0,
                               colorbar=dict(title="p.p. vs média"),
                               hovertemplate="%{y}<br>%{x}: %{text:.1f}%<br>diferença da média: %{z:+.1f} p.p.<extra></extra>"))
    grafico(fig, max(350, 24 * len(pct) + 120))
    st.caption("Cor = diferença em pontos percentuais para a média de todas as unidades; o número é o % da unidade.")

    st.subheader("Quantos inscritos têm deficiência, e de que tipo?")
    td = df["tem_deficiencia"]
    pct_def = (td == "Sim").sum() / max(td.isin(["Sim", "Não"]).sum(), 1) * 100
    resposta(frases.deficiencia, df)
    c1, c2 = st.columns([1, 2])
    c1.metric("Com deficiência", f"{pct_def:.1f}%".replace(".", ","), f"{(td == 'Sim').sum()} inscritos", delta_color="off")
    with c2:
        grafico(barras_h(D.contagem(df["tipo_deficiencia"]), x="inscritos", sufixo=""), 260)
