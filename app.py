# -*- coding: utf-8 -*-
"""
Protótipo do dashboard — Projeto Pescar (DECISOES.md 7.2.50 a 7.2.52).

Lê a tabela gerada pelo pipeline (dados/processado/inscritos.csv). Arquivos novos podem ser
enviados pela barra lateral: o pipeline roda e o dashboard se atualiza.

    streamlit run app.py
"""
import streamlit as st

from abas import comum, frases, escolaridade, experiencia, perfil, renda_moradia, territorio, visao_geral
from pipeline import config as C
from pipeline import dashboard_dados as D

st.set_page_config(page_title="Projeto Pescar — Inscritos", layout="wide")
comum.reiniciar()


@st.cache_data(show_spinner="Carregando a tabela de inscritos…")
def dados():
    return D.carregar()


# ---------------------------------------------------------------------------
# Barra lateral: novos arquivos + filtros globais
# ---------------------------------------------------------------------------
with st.sidebar:
    # logo no topo esquerdo, com fundo claro para ler também no tema escuro (DECISOES.md 7.2.71)
    st.image("assets/logo_pescar_card.png", width="stretch")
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

    # Remover planilhas já enviadas (DECISOES.md 7.2.73): vão para dados/backup/, não são apagadas
    enviados = sorted(p.name for p in C.PASTA_BRUTOS.glob("*.xls*")) if C.PASTA_BRUTOS.exists() else []
    if enviados:
        with st.expander(f"Remover planilhas enviadas ({len(enviados)})"):
            tirar = st.multiselect("Planilhas a remover", enviados, placeholder="Escolha uma ou mais",
                                   help="A unidade e o ano saem de todas as abas. O arquivo vai para "
                                        "dados/backup/ e pode voltar enviando-o de novo.")
            if tirar:
                if len(tirar) == len(enviados):
                    st.warning("Todas as planilhas serão removidas: o painel fica vazio até um novo envio.")
                confirma = st.checkbox(f"Confirmo remover {len(tirar)} planilha(s) e reprocessar")
                if st.button("Remover e reprocessar", type="primary", disabled=not confirma):
                    from pipeline.ingestao import remover_vigentes
                    from pipeline.run import executar
                    removidos = remover_vigentes(tirar)
                    if any(C.PASTA_BRUTOS.glob("*.xls*")):
                        with st.spinner("Rodando o pré-processamento…"):
                            executar(verbose=False)
                    else:   # nada sobrou: sem tabela, o painel volta a pedir o envio de planilhas
                        C.ARQ_INSCRITOS.unlink(missing_ok=True)
                    st.cache_data.clear()
                    st.session_state["_removidos"] = removidos
                    st.rerun()
    if st.session_state.get("_removidos"):
        st.success(f"Removida(s): {', '.join(st.session_state.pop('_removidos'))}. Arquivos guardados em dados/backup/.")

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

comum.resposta(frases.abertura, df)

abas = st.tabs(["Visão geral", "Perfil do jovem", "Renda e moradia", "Escolaridade", "Experiência", "Território"])
for aba, modulo in zip(abas, [visao_geral, perfil, renda_moradia, escolaridade, experiencia, territorio]):
    with aba:
        modulo.mostrar(df, q)
