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
    cidades_sel = st.multiselect("Cidade do inscrito", sorted(D.validos(df_total["cidade"]).unique()), placeholder="Todas",
                                 key="f_cidades", help="Também muda ao clicar numa cidade no mapa da aba Território")
    perfis = st.multiselect("Perfil do jovem", list(D.PERFIS), placeholder="Todos",
                            help="Itens do mesmo tema somam (Mulher ou Homem); temas diferentes se cruzam "
                                 "(Mulher e Pretos e pardos = mulheres pretas ou pardas). Renda, estudo e trabalho "
                                 "vêm do questionário: quem não respondeu o socioeconômico sai desses recortes. "
                                 "* = pergunta só do formulário longo (unidades Minoria, 2025): "
                                 "os outros inscritos ficam fora desse recorte.")
    colq = st.multiselect("colunasQuantidade", ["Maioria", "Minoria"], placeholder="Todas",
                          help="Minoria = unidades com as perguntas extras do formulário longo (2025)")

df = D.filtrar(df_total, anos, unidades, cidades_sel, colq, perfis)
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
# Mapas em folium (Leaflet): o Leaflet não usa WebGL, então funciona no Safari — os mapas WebGL do
# Plotly (scatter_map/choropleth_map) ficam em branco nele (DECISOES.md 7.2.56).
ESCALA_BAIXA_RENDA = (70, 100)   # % de baixa renda; abaixo de 70 fica na cor do 70 (DECISOES.md 7.2.62)
# Fundo cinza-claro sem chave de API (os fundos raster do CARTO passaram a exigir chave)
FUNDO = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"
FUNDO_ATRIB = "Fundo &copy; Esri, HERE, Garmin, &copy; OpenStreetMap"


def _cor_baixa_renda():
    """Escala contínua Viridis de 70% a 100% (DECISOES.md 7.2.62, substitui a divergente de 7.2.60/61):
    roxo = menor % de baixa renda, amarelo = maior. Viridis varia em claridade e em matiz, então tons
    próximos ficam mais distinguíveis que no azul único, e nenhum tom se confunde com o fundo cinza."""
    import branca.colormap as cm
    cores = ["#440154", "#414487", "#2a788e", "#22a884", "#7ad151", "#fde725"]   # Viridis
    return cm.LinearColormap(cores, vmin=ESCALA_BAIXA_RENDA[0], vmax=ESCALA_BAIXA_RENDA[1],
                             caption="% baixa renda (até ½ SM per capita)")


def _cor_de(cor, v, sem_dado="#bdbdbd"):  # cinza: menos de 10 respostas de renda
    return sem_dado if pd.isna(v) else cor(min(max(v, cor.vmin), cor.vmax))[:7]


def _pct(v):
    return "—" if pd.isna(v) else f"{v:.1f}%".replace(".", ",")


def barras_territorio(t, nome, cor, titulo, n=15):
    """Barras ao lado do mapa (DECISOES.md 7.2.57): os n locais com mais inscritos, com a mesma cor do mapa
    (% de baixa renda; cinza = sem %), para dar a noção exata de quantidade que o tamanho do círculo não dá."""
    top = t.nlargest(n, "inscritos").iloc[::-1]
    cores = [_cor_de(cor, v)
             for v in top["pct_baixa_renda"]]
    pct = [_pct(v) for v in top["pct_baixa_renda"]]
    fig = go.Figure(go.Bar(x=top["inscritos"], y=top[nome], orientation="h", marker_color=cores,
                           marker_line_color="#737373", marker_line_width=1,  # contorno: barras brancas (= média) aparecem
                           text=top["inscritos"], textposition="outside", customdata=pct,
                           hovertemplate="<b>%{y}</b><br>%{x} inscritos<br>% baixa renda: %{customdata}<extra></extra>"))
    fig.update_layout(title=titulo, xaxis_title="Inscritos", yaxis_title=None, showlegend=False,
                      xaxis_range=[0, top["inscritos"].max() * 1.18])
    return fig


def clique_cidade():
    """Clique num círculo -> liga/desliga a cidade no filtro da barra lateral (DECISOES.md 7.2.55).
    Roda como callback, antes do script redesenhar, por isso pode mudar o estado do multiselect.
    O folium devolve a coordenada clicada; a cidade é a do círculo nessa coordenada."""
    ponto = (st.session_state.get("mapa_municipios") or {}).get("last_object_clicked")
    cidades = st.session_state.get("_coord_cidades", [])
    if not ponto or not cidades:
        return
    cidade = min(cidades, key=lambda c: (c[1] - ponto["lat"]) ** 2 + (c[2] - ponto["lng"]) ** 2)[0]
    atual = list(st.session_state.get("f_cidades", []))
    st.session_state["f_cidades"] = [c for c in atual if c != cidade] if cidade in atual else atual + [cidade]


def mapa_territorio(df):
    """Aba Território (DECISOES.md 7.2.51, 7.2.54–56): mapa de símbolos por município e coroplético dos
    bairros oficiais de Porto Alegre. Cor = % de baixa renda (até ½ SM per capita), mesma escala nos dois.
    Clique numa cidade = filtro global de cidade (7.2.55)."""
    import folium
    from streamlit_folium import st_folium

    mun = D.territorio_municipios(df)
    if mun.empty:
        st.info("Nenhum inscrito com cidade informada nos filtros atuais.")
        return
    total = mun["inscritos"].sum()
    poa = mun.loc[mun["cidade"].eq("Porto Alegre"), "inscritos"].sum()
    fora_rs = mun.loc[mun["uf"].ne("RS"), "inscritos"].sum()
    c = st.columns(3)
    c[0].metric("Municípios", len(mun))
    c[1].metric("Moram em Porto Alegre", f"{poa / total * 100:.1f}%".replace(".", ","))
    c[2].metric("Moram fora do RS", f"{fora_rs / total * 100:.1f}%".replace(".", ","))
    cor = _cor_baixa_renda()

    st.markdown("**Por município** — área do círculo = inscritos · cor = % de baixa renda")
    m = mun.dropna(subset=["latitude"]).sort_values("inscritos", ascending=False)  # grandes embaixo
    st.session_state["_coord_cidades"] = list(zip(m["cidade"], m["latitude"], m["longitude"]))
    mapa = folium.Map(location=[-30.0, -52.5], zoom_start=6, tiles=FUNDO, attr=FUNDO_ATRIB)
    maior = m["inscritos"].max()
    for r in m.itertuples():
        pct = r.pct_baixa_renda
        folium.CircleMarker(
            location=[r.latitude, r.longitude], radius=3 + 32 * (r.inscritos / maior) ** 0.5,  # área ∝ inscritos
            color="#525252", weight=1, fill=True, fill_opacity=0.85,
            fill_color=_cor_de(cor, pct),
            tooltip=f"<b>{r.cidade}</b> ({r.uf})<br>{r.inscritos} inscritos<br>% baixa renda: {_pct(pct)}",
        ).add_to(mapa)
    cor.add_to(mapa)
    col_mapa, col_barras = st.columns([3, 2])
    with col_mapa:
        st_folium(mapa, key="mapa_municipios", height=560, use_container_width=True,
                  returned_objects=["last_object_clicked"], on_change=clique_cidade)
    with col_barras:
        grafico(barras_territorio(mun, "cidade", cor, "Municípios com mais inscritos"), 560)
    st.caption("Clique numa cidade para filtrar todas as abas (o filtro \"Cidade do inscrito\" na barra lateral "
               "é atualizado); clique de novo para tirar.")
    sem_coord = mun["latitude"].isna().sum()
    if sem_coord:
        st.caption(f"{sem_coord} município(s) digitado(s) sem correspondência no IBGE ficaram fora do mapa.")

    st.markdown("**Bairros de Porto Alegre** — cor = % de baixa renda")
    bai, nao_ident = D.territorio_bairros(df)
    if bai.empty:
        st.info("Nenhum inscrito de Porto Alegre nos filtros atuais.")
        return
    dados_b = bai.set_index("bairro_poa")
    geo = geo_bairros_poa()
    feats = []
    for f in geo["features"]:
        if f["id"] not in dados_b.index:
            continue
        r = dados_b.loc[f["id"]]
        pct = r["pct_baixa_renda"]
        feats.append({**f, "properties": {
            "nome": f["id"], "inscritos": int(r["inscritos"]),
            "pct": _pct(pct) if not pd.isna(pct) else f"menos de {D.MIN_INSCRITOS_BAIRRO} respostas de renda",
            "cor": _cor_de(cor, pct)}})
    mapa = folium.Map(location=[-30.09, -51.18], zoom_start=11, tiles=FUNDO, attr=FUNDO_ATRIB)
    folium.GeoJson(
        {"type": "FeatureCollection", "features": feats},
        style_function=lambda f: {"fillColor": f["properties"]["cor"], "color": "white", "weight": 1,
                                  "fillOpacity": 0.8},
        highlight_function=lambda f: {"weight": 3, "color": "#333"},
        tooltip=folium.GeoJsonTooltip(["nome", "inscritos", "pct"], aliases=["", "Inscritos", "% baixa renda"]),
    ).add_to(mapa)
    cor.add_to(mapa)
    col_mapa, col_barras = st.columns([3, 2])
    with col_mapa:
        st_folium(mapa, key="mapa_bairros", height=620, use_container_width=True, returned_objects=[])
    with col_barras:
        grafico(barras_territorio(bai, "bairro_poa", cor, "Bairros com mais inscritos"), 620)
    total_poa = int(bai["inscritos"].sum()) + nao_ident
    pct_nao = f"{nao_ident / total_poa * 100:.1f}%".replace(".", ",")
    st.caption(f"Cinza: bairro com menos de {D.MIN_INSCRITOS_BAIRRO} respostas de renda. "
               f"{nao_ident} de {total_poa} inscritos de Porto Alegre ({pct_nao}) escreveram "
               "um bairro que não casa com a malha oficial (Lei Complementar 12.112/2016) e ficaram como "
               "\"Não identificado\". Malhas: IBGE (municípios) e Prefeitura de Porto Alegre (bairros).")


@st.cache_data
def geo_bairros_poa():
    import json
    from pipeline.territorio import ARQ_BAIRROS_POA
    return json.loads(ARQ_BAIRROS_POA.read_text(encoding="utf-8"))


with abas[5]:
    st.subheader("De onde vêm os inscritos, e onde se concentra a baixa renda?")
    mapa_territorio(df)
