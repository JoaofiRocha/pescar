# -*- coding: utf-8 -*-
"""Aba Escolaridade."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pipeline import dashboard_dados as D
from . import frases
from .comum import AZUL, SEQ, barras_h, grafico, resposta


def mostrar(df, q):
    st.subheader("Em que etapa escolar estão os inscritos, e há distorção idade-série?")
    nos, links = D.sankey(df)
    resposta(frases.escolaridade, links, q)
    fig = go.Figure(go.Sankey(
        node=dict(label=nos, pad=18, thickness=16, color=AZUL),
        link=dict(source=links["s"], target=links["t"], value=links["valor"], color="rgba(42,120,214,0.25)"),
    ))
    grafico(fig, 560)
    c1, c2 = st.columns(2)
    with c1:
        grafico(barras_h(D.contagem(q["horario_aulas"]), titulo="Turno das aulas"), 260)
    with c2:
        if D.validos(q["tipo_escola"]).empty:
            st.info("Rede da escola só existe nas unidades Minoria.")
        else:
            grafico(barras_h(D.contagem(q["tipo_escola"]), titulo="Rede da escola (unidades Minoria)"), 260)
