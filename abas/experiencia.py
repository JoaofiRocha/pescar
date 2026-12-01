# -*- coding: utf-8 -*-
"""Aba Experiência."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pipeline import dashboard_dados as D
from . import frases
from .comum import AZUL, SEQ, barras_h, grafico, resposta


def mostrar(df, q):
    st.subheader("Que experiência de trabalho os jovens já trazem?")
    tem_informal = not D.validos(q["trabalho_informal"]).empty
    com_inf = st.checkbox("Incluir trabalho informal (só unidades Minoria)", value=False, disabled=not tem_informal)
    s = D.sunburst(df, com_informal=com_inf)
    if s.empty:
        st.info("Sem dados de experiência com esses filtros.")
    else:
        resposta(frases.experiencia, s, com_inf)
        fig = px.sunburst(s, path=[c for c in s.columns if c != "inscritos"], values="inscritos",
                          color_discrete_sequence=[AZUL, "#86b6ef", "#184f95", "#c3c2b7"])
        fig.update_traces(insidetextorientation="radial",
                          hovertemplate="%{label}<br>%{value} inscritos<br>%{percentParent:.1%} do anel anterior<extra></extra>")
        grafico(fig, 520)

    st.subheader("Quais cursos os jovens já fizeram?")
    cont, _ = D.cursos(df)
    resposta(frases.cursos, cont)
    grafico(barras_h(cont, x="inscritos", y="area", sufixo="", titulo="Cursos já feitos, por área"), 420)
    st.info("Planejado: **nuvem de palavras** com os nomes dos cursos escritos pelos jovens, ao lado das barras, "
            "como ilustração (o tamanho da palavra é difícil de comparar; a análise fica nas barras).")
