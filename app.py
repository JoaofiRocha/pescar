# -*- coding: utf-8 -*-
"""
Protótipo do dashboard — Projeto Pescar (DECISOES.md 7.2.50 a 7.2.52).

Lê a tabela gerada pelo pipeline (dados/processado/inscritos.csv). Arquivos novos podem ser
enviados pela barra lateral: o pipeline roda e o dashboard se atualiza.

    streamlit run app.py
"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pipeline import config as C
from pipeline import dashboard_dados as D

st.set_page_config(page_title="Projeto Pescar — Inscritos", layout="wide")

AZUL = "#2a78d6"
SEQ = "Blues"


@st.cache_data(show_spinner="Carregando a tabela de inscritos…")
def dados():
    return D.carregar()


_n_grafico = 0


def grafico(fig, altura=None):
    """Desenha um gráfico Plotly com uma chave única: o mesmo gráfico em duas abas (ex.: turno das aulas)
    não pode ter o mesmo ID no Streamlit (StreamlitDuplicateElementId)."""
    global _n_grafico
    _n_grafico += 1
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), font=dict(size=12))
    if altura:
        fig.update_layout(height=altura)
    st.plotly_chart(fig, use_container_width=True, key=f"grafico_{_n_grafico}")


def barras_h(tabela, x="pct", y="categoria", titulo="", sufixo="%"):
    fig = px.bar(tabela, x=x, y=y, orientation="h", text=x, title=titulo,
                 color_discrete_sequence=[AZUL])
    fig.update_traces(texttemplate="%{text}" + sufixo, textposition="outside", cliponaxis=False)
    fig.update_layout(yaxis=dict(categoryorder="total ascending", title=None), xaxis=dict(title=None, showgrid=False))
    return fig


# ---------------------------------------------------------------------------
# Barra lateral: novos arquivos + filtros globais
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Dados")
    novos = st.file_uploader("Enviar planilhas de inscritos (.xlsx)", type=["xlsx"], accept_multiple_files=True,
                             help="Nome no padrão 'Unidade AAAA.xlsx'. Unidade já existente é substituída.")
    if novos and st.button("Processar arquivos"):
        C.PASTA_ENTRADA.mkdir(parents=True, exist_ok=True)
        for arq in novos:
            (C.PASTA_ENTRADA / arq.name).write_bytes(arq.getbuffer())
        from pipeline.run import executar
        with st.spinner("Rodando o pré-processamento…"):
            executar(verbose=False)
        st.cache_data.clear()
        st.success(f"{len(novos)} arquivo(s) processado(s).")
        st.rerun()

    if not C.ARQ_INSCRITOS.exists():
        st.warning("Tabela ainda não gerada. Envie os arquivos acima ou rode `python -m pipeline.run`.")
        st.stop()

    df_total = dados()
    st.header("Filtros")
    anos = st.multiselect("Ano", sorted(df_total["ano"].unique()), default=sorted(df_total["ano"].unique()))
    unidades = st.multiselect("Unidade", sorted(df_total["sede"].unique()), placeholder="Todas")
    cidades_sel = st.multiselect("Cidade do inscrito", sorted(D.validos(df_total["cidade"]).unique()), placeholder="Todas")
    colq = st.multiselect("colunasQuantidade", ["Maioria", "Minoria"], placeholder="Todas",
                          help="Minoria = unidades com as perguntas extras do formulário longo (2025)")

df = D.filtrar(df_total, anos, unidades, cidades_sel, colq)
q = D.base_questionario(df)
if df.empty:
    st.warning("Nenhum inscrito com esses filtros.")
    st.stop()

st.title("Projeto Pescar — inscritos")
st.caption(f"{len(df):,} inscritos · {df['sede'].nunique()} unidades · as abas do questionário usam os "
           f"{len(q):,} que responderam o socioeconômico".replace(",", "."))

abas = st.tabs(["Visão geral", "Perfil do jovem", "Renda e moradia", "Escolaridade", "Experiência", "Território"])

# ---------------------------------------------------------------------------
# Aba 0 — Visão geral / Unidades
# ---------------------------------------------------------------------------
with abas[0]:
    k = D.kpis(df)
    c = st.columns(4)
    c[0].metric("Inscritos", f"{k['inscritos']:,}".replace(",", "."))
    c[1].metric("Unidades", k["unidades"])
    c[2].metric("Idade mediana na inscrição", f"{k['idade_mediana']:.0f} anos")
    c[3].metric("Baixa renda (até ½ SM per capita)", f"{k['pct_baixa_renda']:.1f}%".replace(".", ","))

    st.subheader("Quais unidades atraem mais inscritos, e com que faixa etária?")
    t = D.treemap(df)
    fig = px.treemap(t, path=[px.Constant("Todas as unidades"), "sede", "faixa_etaria"], values="inscritos",
                     color="pct_baixa_renda", color_continuous_scale=SEQ, range_color=[50, 100],
                     labels={"pct_baixa_renda": "% baixa renda"})
    fig.update_traces(hovertemplate="<b>%{label}</b><br>%{value} inscritos<br>% baixa renda: %{color:.1f}<extra></extra>")
    grafico(fig, 520)

    st.subheader("Por quais canais os jovens chegam ao Pescar?")
    col1, col2 = st.columns([2, 1])
    mat = D.canais(df)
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
        xs, ys = [], []
        for _, r in comp.iterrows():
            xs += [r["inscritos_a"], r["inscritos_b"], None]
            ys += [r["sede"], r["sede"], None]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#c3c2b7", width=3), showlegend=False,
                                 hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=comp["inscritos_a"], y=comp["sede"], mode="markers", name=a,
                                 marker=dict(size=11, color="#86b6ef")))
        fig.add_trace(go.Scatter(x=comp["inscritos_b"], y=comp["sede"], mode="markers", name=b,
                                 marker=dict(size=11, color=AZUL),
                                 customdata=comp["variacao"],
                                 hovertemplate="%{y}<br>" + b + ": %{x} inscritos<br>variação: %{customdata:+}<extra></extra>"))
        fig.update_layout(xaxis_title="Inscritos", yaxis=dict(categoryorder="array", categoryarray=list(comp["sede"])),
                          legend=dict(orientation="h", y=1.05))
        grafico(fig, max(350, 26 * len(comp) + 100))

# ---------------------------------------------------------------------------
# Aba 1 — Perfil do jovem
# ---------------------------------------------------------------------------
with abas[1]:
    st.subheader("Qual é o perfil típico de quem se inscreve?")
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
    c1, c2 = st.columns([1, 2])
    td = df["tem_deficiencia"]
    pct_def = (td == "Sim").sum() / td.isin(["Sim", "Não"]).sum() * 100
    c1.metric("Com deficiência", f"{pct_def:.1f}%".replace(".", ","), f"{(td == 'Sim').sum()} inscritos", delta_color="off")
    with c2:
        grafico(barras_h(D.contagem(df["tipo_deficiencia"]), x="inscritos", sufixo=""), 260)

# ---------------------------------------------------------------------------
# Aba 2 — Renda e moradia
# ---------------------------------------------------------------------------
with abas[2]:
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

# ---------------------------------------------------------------------------
# Aba 3 — Escolaridade
# ---------------------------------------------------------------------------
with abas[3]:
    st.subheader("Em que etapa escolar estão os inscritos, e há distorção idade-série?")
    nos, links = D.sankey(df)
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

# ---------------------------------------------------------------------------
# Aba 4 — Experiência
# ---------------------------------------------------------------------------
with abas[4]:
    st.subheader("Que experiência de trabalho os jovens já trazem?")
    tem_informal = not D.validos(q["trabalho_informal"]).empty
    com_inf = st.checkbox("Incluir trabalho informal (só unidades Minoria)", value=False, disabled=not tem_informal)
    s = D.sunburst(df, com_informal=com_inf)
    if s.empty:
        st.info("Sem dados de experiência com esses filtros.")
    else:
        fig = px.sunburst(s, path=[c for c in s.columns if c != "inscritos"], values="inscritos",
                          color_discrete_sequence=[AZUL, "#86b6ef", "#184f95", "#c3c2b7"])
        fig.update_traces(insidetextorientation="radial",
                          hovertemplate="%{label}<br>%{value} inscritos<br>%{percentParent:.1%} do anel anterior<extra></extra>")
        grafico(fig, 520)

    st.subheader("Quais cursos os jovens já fizeram?")
    cont, _ = D.cursos(df)
    grafico(barras_h(cont, x="inscritos", y="area", sufixo="", titulo="Cursos já feitos, por área"), 420)
    st.info("Planejado: **nuvem de palavras** com os nomes dos cursos escritos pelos jovens, ao lado das barras, "
            "como ilustração (o tamanho da palavra é difícil de comparar; a análise fica nas barras).")

# ---------------------------------------------------------------------------
# Aba 5 — Território (o mapa entra aqui; ver mapa_territorio)
# ---------------------------------------------------------------------------
def mapa_territorio(df):
    """Ponto de entrada do mapa (Parte 2). Dados prontos em D.territorio_municipios(df) e
    D.territorio_bairros(df, "Porto Alegre"): inscritos e % de baixa renda por local.
    Enquanto o mapa não existe, mostra a visualização aprovada em texto."""
    st.info(
        "**Visualização aprovada (em construção):** mapa de símbolos proporcionais por município — "
        "círculo com área = número de inscritos e cor = % de baixa renda — e, como aprofundamento, "
        "mapa coroplético dos bairros de Porto Alegre com a mesma cor. "
        "Interações: zoom, tooltip com inscritos e % de baixa renda, e clique numa cidade para filtrar as outras abas. "
        "Dados: cidade, uf, bairro, faixa_renda_per_capita + malhas do IBGE (municípios) e da Prefeitura de Porto Alegre (bairros)."
    )


with abas[5]:
    st.subheader("De onde vêm os inscritos, e onde se concentra a baixa renda?")
    mapa_territorio(df)
