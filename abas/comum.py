# -*- coding: utf-8 -*-
"""Peças usadas por várias abas: cores e gráficos Plotly padronizados."""
import plotly.express as px
import streamlit as st

AZUL = "#2a78d6"
SEQ = "Blues"

_n_grafico = 0


def reiniciar():
    """Zera o contador de chaves a cada execução do app (o módulo importado não é recarregado,
    então sem isso as chaves mudariam a cada clique e os gráficos seriam recriados)."""
    global _n_grafico
    _n_grafico = 0


def grafico(fig, altura=None, **kwargs):
    """Desenha um gráfico Plotly com uma chave única: o mesmo gráfico em duas abas (ex.: turno das aulas)
    não pode ter o mesmo ID no Streamlit (StreamlitDuplicateElementId)."""
    global _n_grafico
    _n_grafico += 1
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), font=dict(size=12))
    if altura:
        fig.update_layout(height=altura)
    kwargs.setdefault("key", f"grafico_{_n_grafico}")
    return st.plotly_chart(fig, use_container_width=True, **kwargs)


def barras_h(tabela, x="pct", y="categoria", titulo="", sufixo="%"):
    fig = px.bar(tabela, x=x, y=y, orientation="h", text=x, title=titulo,
                 color_discrete_sequence=[AZUL])
    fig.update_traces(texttemplate="%{text}" + sufixo, textposition="outside", cliponaxis=False)
    fig.update_layout(yaxis=dict(categoryorder="total ascending", title=None), xaxis=dict(title=None, showgrid=False))
    return fig
