# -*- coding: utf-8 -*-
"""Aba Território (DECISOES.md 7.2.51, 7.2.54–7.2.62)."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from pipeline import dashboard_dados as D
from . import frases
from .comum import grafico, pc, resposta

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
            tooltip=f"<b>{r.cidade}</b> ({r.uf})<br>{r.inscritos} inscritos<br>% baixa renda: "
                    + (_pct(pct) if not pd.isna(pct) else f"menos de {D.MIN_INSCRITOS_BAIRRO} respostas de renda"),
        ).add_to(mapa)
    cor.add_to(mapa)
    col_mapa, col_barras = st.columns([3, 2])
    with col_mapa:
        st_folium(mapa, key="mapa_municipios", height=560, use_container_width=True,
                  returned_objects=["last_object_clicked"], on_change=clique_cidade)
    with col_barras:
        grafico(barras_territorio(mun, "cidade", cor, "Municípios com mais inscritos"), 560)
    st.caption(f"Cinza: cidade com menos de {D.MIN_INSCRITOS_BAIRRO} respostas de renda. "
               "Clique numa cidade para filtrar todas as abas (o filtro \"Cidade do inscrito\" na barra lateral "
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



def mostrar(df, q):
    st.subheader("De onde vêm os inscritos, e onde se concentra a baixa renda?")
    mun = D.territorio_municipios(df)
    resposta(frases.territorio, mun, D.territorio_bairros(df)[0])
    mapa_territorio(df)
