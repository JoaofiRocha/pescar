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


def pc(v, casas=0):
    """Percentual no formato brasileiro: 82,3%."""
    return f"{v:.{casas}f}%".replace(".", ",")


def n_br(v):
    return f"{int(v):,}".replace(",", ".")


def resposta(gerar, *args):
    """Frase de resposta logo abaixo da pergunta (DECISOES.md 7.2.66–67). `gerar` (de abas/frases.py) monta o
    texto com os dados filtrados; se devolver None ou falhar (planilha sem alguma coluna, filtro vazio),
    a frase simplesmente não aparece. Aceita **negrito** em markdown."""
    import re
    try:
        texto = gerar(*args)
    except Exception:
        return
    if not texto:
        return
    html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    st.markdown(f"<div style='border-left:4px solid {AZUL};padding:.35rem .8rem;margin:-.2rem 0 .8rem;"
                f"background:rgba(42,120,214,.08);border-radius:0 6px 6px 0'>{html}</div>",
                unsafe_allow_html=True)


def lista(itens):
    """['A', 'B', 'C'] -> 'A, B e C'."""
    itens = [str(i) for i in itens]
    return itens[0] if len(itens) == 1 else ", ".join(itens[:-1]) + " e " + itens[-1]
