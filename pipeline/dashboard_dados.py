# -*- coding: utf-8 -*-
"""
Preparação dos dados de cada visualização do dashboard (DECISOES.md 7.2.50, 7.2.51).

Funções puras sobre a tabela final (dados/processado/inscritos.csv): recebem o DataFrame
já filtrado e devolvem tabelas prontas para o gráfico. Ficam separadas do app para poderem
ser testadas sem Streamlit/Plotly.
"""
import re
import unicodedata

import numpy as np
import pandas as pd

from . import config as C

ROTULOS = {C.SEM_COLUNA, C.NAO_RESPONDEU, C.NAO_SE_APLICA, C.NAO_INFORMADO}
BAIXA_RENDA = ["Até R$ 218 (extrema pobreza)", "Até ½ SM (baixa renda)"]
ORDEM_RENDA_PC = ["Até R$ 218 (extrema pobreza)", "Até ½ SM (baixa renda)", "½ a 1 SM", "Acima de 1 SM"]
ORDEM_FAIXA_ETARIA = [r for _, _, r in C.FAIXAS_ETARIAS]
ORDEM_FAIXA_RENDA = ["Até 1 SM", "1 a 2 SM", "2 a 3 SM", "3 a 5 SM", "Acima de 5 SM"]

CANAIS = {
    "conheceu_amigos": "Amigos", "conheceu_parentes": "Parentes", "conheceu_ex_participante": "Ex-participante",
    "conheceu_escola": "Escola", "conheceu_site": "Site", "conheceu_facebook": "Facebook",
    "conheceu_cras": "CRAS", "conheceu_creas": "CREAS", "conheceu_jornal": "Jornal",
    "conheceu_filho_funcionario": "Filho de funcionário", "conheceu_outros": "Outros",
}

ETAPAS = {
    "5º Ano do Ensino Fundamental": "Fundamental até 8º", "6º Ano do Ensino Fundamental": "Fundamental até 8º",
    "7º Ano do Ensino Fundamental": "Fundamental até 8º", "8º Ano do Ensino Fundamental": "Fundamental até 8º",
    "9º Ano do Ensino Fundamental": "9º ano", "1º Ano do Ensino Médio": "EM 1º ano",
    "2º Ano do Ensino Médio": "EM 2º ano", "3º Ano do Ensino Médio": "EM 3º ano",
    "Ensino Médio Concluído": "EM concluído", "EJA Ensino Fundamental": "EJA", "EJA Ensino Médio": "EJA",
}
ORDEM_ETAPAS = ["Fundamental até 8º", "9º ano", "EM 1º ano", "EM 2º ano", "EM 3º ano", "EM concluído", "EJA"]

# Áreas dos cursos já feitos: palavra-chave (sem acento, minúscula) -> área
AREAS_CURSO = [
    ("Informática e TI", r"informat|computa|programa|excel|word|office|power ?point|digita|robotica|\bti\b|tecnologia|web|design|canva|internet|hardware|redes"),
    ("Administração e escritório", r"administra|admnistr|\badm\b|auxiliar admin|assistente admin|secretari|recepc|contab|financ|logistic|rh\b|recursos humanos|gestao|escritorio"),
    ("Idiomas", r"ingles|espanhol|idioma|lingua|frances|alemao"),
    ("Vendas e atendimento", r"venda|atendimento|comercio|marketing|caixa|varejo"),
    ("Saúde e cuidado", r"saude|enferm|primeiros socorros|cuidador|farmac|socorr|estetica|massag"),
    ("Indústria e manutenção", r"mecanic|eletric|eletron|solda|industri|manutenc|torn|automotiv|refrigera|construc|nr ?\d"),
    ("Beleza", r"cabelei|manicure|maquia|barbe|sobrancelha|unha"),
    ("Alimentação", r"cozinh|confeit|padar|gastronom|culinari|aliment|garcom|barista"),
    ("Jovem aprendiz / qualificação geral", r"jovem aprendiz|aprendiz|primeiro emprego|senac|senai|qualifica|profissionaliz"),
]


# ---------------------------------------------------------------------------
def carregar(caminho=None) -> pd.DataFrame:
    caminho = caminho or C.ARQ_INSCRITOS
    df = pd.read_csv(caminho, dtype=str, keep_default_na=False, encoding=C.CSV_ENCODING)
    for col in ["idade_inscricao", "pessoas_moram", "renda_familiar", "renda_per_capita"] + \
               ["criancas_0_3", "criancas_4_12", "adolescentes_13_18", "idosos_65_mais", "pessoas_deficiencia_casa"]:
        df[col + "_num"] = pd.to_numeric(df[col].where(~df[col].isin(ROTULOS | {""})), errors="coerce")
    return df


# Filtro "Perfil do jovem" (DECISOES.md 7.2.58): nome -> (grupo, regra). Mesmo grupo = OU; grupos diferentes = E.
PERFIS = {
    "Mulher": ("sexo", lambda d: d["sexo"].eq("F")),
    "Homem": ("sexo", lambda d: d["sexo"].eq("M")),
    "Pretos e pardos": ("raca", lambda d: d["raca"].isin(["Preta", "Parda"])),
    "Brancos": ("raca", lambda d: d["raca"].eq("Branca")),
    "Indígenas": ("raca", lambda d: d["raca"].eq("Indígena")),
    "Baixa renda (até ½ SM per capita)": ("renda", lambda d: d["faixa_renda_per_capita"].isin(BAIXA_RENDA)),
    "Recebe programa social (ex.: Bolsa Família)*": ("programa", lambda d: d["programa_transferencia_renda"].eq("Sim")),
    "Pessoa com deficiência": ("deficiencia", lambda d: d["tem_deficiencia"].eq("Sim")),
    "Estuda atualmente": ("estuda", lambda d: d["estuda_atualmente"].eq("Sim")),
    "Não estuda": ("estuda", lambda d: d["estuda_atualmente"].eq("Não")),
    "Estuda de manhã": ("turno", lambda d: d["horario_aulas"].eq("Manhã")),
    "Estuda à tarde": ("turno", lambda d: d["horario_aulas"].eq("Tarde")),
    "Estuda à noite": ("turno", lambda d: d["horario_aulas"].eq("Noite")),
    "Escola pública (estadual, municipal ou federal)*": (
        "escola", lambda d: d["tipo_escola"].isin(["Estadual", "Municipal", "Federal"])),
    "Já trabalhou (carteira, estágio, informal ou aprendiz)": (
        "trabalho", lambda d: d["trabalhou_carteira_estagio"].eq("Sim") | d["trabalho_informal"].eq("Sim")
        | d["jovem_aprendiz"].eq("Sim")),
    "Nunca trabalhou": ("trabalho", lambda d: d["trabalhou_carteira_estagio"].eq("Não")
                        & ~d["trabalho_informal"].eq("Sim") & ~d["jovem_aprendiz"].eq("Sim")),
    "Já foi jovem aprendiz": ("aprendiz", lambda d: d["jovem_aprendiz"].eq("Sim")),
    "Já fez curso profissionalizante": ("curso", lambda d: d["curso_profissionalizante"].eq("Sim")),
    "Quer fazer cursos curtos": ("interesse", lambda d: d["interesse_cursos_curtos"].eq("Sim")),
    "Mora em casa própria": ("moradia", lambda d: d["moradia_tipo"].eq("Própria")),
    "Mora de aluguel": ("moradia", lambda d: d["moradia_tipo"].eq("Alugada")),
    "Mora em ocupação ou abrigo": ("moradia", lambda d: d["moradia_tipo"].isin(["Ocupação/Invasão", "Instituição/Abrigo"])),
    "Casa com 5 pessoas ou mais": (   # pessoas_moram não conta o jovem
        "casa", lambda d: pd.to_numeric(d["pessoas_moram"], errors="coerce").ge(4)),
    "Já participou de outra unidade*": ("outra_unidade", lambda d: d["participou_outra_unidade"].eq("Sim")),
    "Até 17 anos": ("idade", lambda d: d["faixa_etaria"].isin(["Até 15", "16–17"])),
    "18 anos ou mais": ("idade", lambda d: d["faixa_etaria"].isin(["18–19", "20–24", "25 ou mais"])),
}


def filtro_perfil(df, perfis) -> pd.Series:
    m = pd.Series(True, index=df.index)
    grupos = {}
    for p in perfis or []:
        grupo, regra = PERFIS[p]
        grupos[grupo] = grupos.get(grupo, pd.Series(False, index=df.index)) | regra(df)
    for g in grupos.values():
        m &= g
    return m


def filtrar(df, anos=None, unidades=None, cidades=None, colunas_qtd=None, perfis=None) -> pd.DataFrame:
    m = pd.Series(True, index=df.index)
    if anos:
        m &= df["ano"].isin([str(a) for a in anos])
    if unidades:
        m &= df["sede"].isin(unidades)
    if cidades:
        m &= df["cidade"].isin(cidades)
    if colunas_qtd:
        m &= df["colunasQuantidade"].isin(colunas_qtd)
    if perfis:
        m &= filtro_perfil(df, perfis)
    return df[m]


def base_questionario(df) -> pd.DataFrame:
    """Quem respondeu o socioeconômico e não está em linha deslocada (DECISOES.md 7.2.33)."""
    return df[df["respondeu_socioeconomico"].eq("Sim") & df["linha_deslocada"].eq("Não")]


def validos(s: pd.Series) -> pd.Series:
    return s[~s.isin(ROTULOS) & s.ne("")]


def contagem(s: pd.Series, ordem=None) -> pd.DataFrame:
    vc = validos(s).value_counts()
    if ordem:
        vc = vc.reindex([o for o in ordem if o in vc.index])
    out = vc.rename_axis("categoria").reset_index(name="inscritos")
    out["pct"] = (out["inscritos"] / out["inscritos"].sum() * 100).round(1)
    return out


# ---------------------------------------------------------------------------
# Aba 0 — Visão geral / Unidades
# ---------------------------------------------------------------------------
def kpis(df) -> dict:
    q = base_questionario(df)
    rpc = validos(q["faixa_renda_per_capita"])
    return {
        "inscritos": len(df),
        "unidades": df["sede"].nunique(),
        "idade_mediana": float(df["idade_inscricao_num"].median()) if len(df) else np.nan,
        "pct_mulheres": round((df["sexo"] == "F").mean() * 100, 1) if len(df) else np.nan,
        "pct_baixa_renda": round(rpc.isin(BAIXA_RENDA).mean() * 100, 1) if len(rpc) else np.nan,
    }


def pct_baixa_renda_por_unidade(df) -> pd.DataFrame:
    q = base_questionario(df)
    r = q[q["faixa_renda_per_capita"].isin(ORDEM_RENDA_PC)]
    g = r.groupby("sede")["faixa_renda_per_capita"].agg(
        pct_baixa_renda=lambda s: s.isin(BAIXA_RENDA).mean() * 100, respondentes="size").reset_index()
    g["pct_baixa_renda"] = g["pct_baixa_renda"].round(1)
    return g


def treemap(df) -> pd.DataFrame:
    t = df.groupby(["sede", "faixa_etaria"]).size().reset_index(name="inscritos")
    return t.merge(pct_baixa_renda_por_unidade(df)[["sede", "pct_baixa_renda"]], on="sede", how="left")


def canais(df) -> pd.DataFrame:
    """Matriz unidade × canal com o % de inscritos (que responderam como conheceu) que citou o canal."""
    q = df[df["conheceu_amigos"].isin(["Sim", "Não"])]
    mat = q.groupby("sede")[list(CANAIS)].agg(lambda s: (s == "Sim").mean() * 100).round(1)
    mat = mat.rename(columns=CANAIS)
    geral = mat.mean().sort_values(ascending=False)
    return mat[geral.index].sort_values(geral.index[0], ascending=False)


def canais_total(df) -> pd.DataFrame:
    q = df[df["conheceu_amigos"].isin(["Sim", "Não"])]
    s = pd.Series({nome: (q[c] == "Sim").mean() * 100 for c, nome in CANAIS.items()}).round(1)
    return s.sort_values().rename_axis("canal").reset_index(name="pct")


def comparacao_anos(df) -> pd.DataFrame:
    """Unidades presentes nos dois anos mais recentes: inscritos em cada ano e variação."""
    anos = sorted(df["ano"].unique())[-2:]
    if len(anos) < 2:
        return pd.DataFrame(columns=["sede", "ano_a", "ano_b", "inscritos_a", "inscritos_b", "variacao"])
    t = df[df["ano"].isin(anos)].groupby(["sede", "ano"]).size().unstack("ano").dropna()
    out = pd.DataFrame({"sede": t.index, "ano_a": anos[0], "ano_b": anos[1],
                        "inscritos_a": t[anos[0]].astype(int).values, "inscritos_b": t[anos[1]].astype(int).values})
    out["variacao"] = out["inscritos_b"] - out["inscritos_a"]
    return out.sort_values("variacao").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Aba 1 — Perfil
# ---------------------------------------------------------------------------
INDICADORES = {
    "% mulheres": lambda d: (d["sexo"] == "F").mean(),
    "% pretos e pardos": lambda d: d["raca"].isin(["Preta", "Parda"]).mean(),
    "% até 17 anos": lambda d: (d["idade_inscricao_num"] <= 17).mean(),
    "% baixa renda": lambda d: (lambda s: s.isin(BAIXA_RENDA).mean() if len(s) else np.nan)(
        d.loc[d["faixa_renda_per_capita"].isin(ORDEM_RENDA_PC), "faixa_renda_per_capita"]),
    "% estuda": lambda d: (lambda s: (s == "Sim").mean() if len(s) else np.nan)(
        d.loc[d["estuda_atualmente"].isin(["Sim", "Não"]), "estuda_atualmente"]),
    "% já trabalhou (carteira/estágio)": lambda d: (lambda s: (s == "Sim").mean() if len(s) else np.nan)(
        d.loc[d["trabalhou_carteira_estagio"].isin(["Sim", "Não"]), "trabalhou_carteira_estagio"]),
}


def heatmap_perfil(df):
    """(percentuais por unidade, diferença para a média geral em pontos percentuais)."""
    pct = pd.DataFrame({nome: df.groupby("sede").apply(f, include_groups=False) for nome, f in INDICADORES.items()}) * 100
    geral = pd.Series({nome: f(df) for nome, f in INDICADORES.items()}) * 100
    return pct.round(1), (pct - geral).round(1)


# ---------------------------------------------------------------------------
# Aba 2 — Renda e moradia
# ---------------------------------------------------------------------------
def bullet(df) -> tuple[pd.DataFrame, float]:
    g = pct_baixa_renda_por_unidade(df).sort_values("pct_baixa_renda")
    media = float(g["pct_baixa_renda"].mean()) if len(g) else np.nan
    return g, media


def renda_pc_100(df) -> pd.DataFrame:
    q = base_questionario(df)
    r = q[q["faixa_renda_per_capita"].isin(ORDEM_RENDA_PC)]
    t = r.groupby(["sede", "faixa_renda_per_capita"]).size().reset_index(name="inscritos")
    t["pct"] = (t["inscritos"] / t.groupby("sede")["inscritos"].transform("sum") * 100).round(1)
    return t


def composicao(df) -> pd.DataFrame:
    """Composição média da casa por faixa de renda per capita — só unidades Minoria (DECISOES.md 7.2.52)."""
    q = base_questionario(df)
    q = q[q["colunasQuantidade"].eq("Minoria") & q["faixa_renda_per_capita"].isin(ORDEM_RENDA_PC)]
    cols = {"criancas_0_3_num": "Crianças 0–3", "criancas_4_12_num": "Crianças 4–12",
            "adolescentes_13_18_num": "Adolescentes 13–18", "idosos_65_mais_num": "Idosos 65+",
            "pessoas_deficiencia_casa_num": "Pessoas com deficiência"}
    comp = q.groupby("faixa_renda_per_capita")[list(cols)].mean().reindex(ORDEM_RENDA_PC).rename(columns=cols)
    n = q.groupby("faixa_renda_per_capita").size().reindex(ORDEM_RENDA_PC)
    comp = comp.round(2).reset_index().melt(id_vars="faixa_renda_per_capita", var_name="membro", value_name="media")
    comp["casas"] = comp["faixa_renda_per_capita"].map(n)
    return comp


# ---------------------------------------------------------------------------
# Aba 3 — Escolaridade
# ---------------------------------------------------------------------------
def sankey(df):
    """(rótulos dos nós, links como DataFrame origem/destino/valor por índice)."""
    q = base_questionario(df)
    q = q[q["estuda_atualmente"].isin(["Sim", "Não"]) & q["escolaridade"].isin(ETAPAS)]
    q = q.assign(etapa=q["escolaridade"].map(ETAPAS), estuda="Estuda: " + q["estuda_atualmente"],
                 faixa="Idade " + q["faixa_etaria"])
    nos = ["Inscritos", "Estuda: Sim", "Estuda: Não"] + ORDEM_ETAPAS + ["Idade " + f for f in ORDEM_FAIXA_ETARIA]
    idx = {n: i for i, n in enumerate(nos)}
    l1 = q.groupby("estuda").size().reset_index(name="valor").assign(origem="Inscritos").rename(columns={"estuda": "destino"})
    l2 = q.groupby(["estuda", "etapa"]).size().reset_index(name="valor").rename(columns={"estuda": "origem", "etapa": "destino"})
    l3 = q.groupby(["etapa", "faixa"]).size().reset_index(name="valor").rename(columns={"etapa": "origem", "faixa": "destino"})
    links = pd.concat([l1, l2, l3], ignore_index=True)
    links["s"] = links["origem"].map(idx)
    links["t"] = links["destino"].map(idx)
    return nos, links[["origem", "destino", "s", "t", "valor"]]


# ---------------------------------------------------------------------------
# Aba 4 — Experiência
# ---------------------------------------------------------------------------
def sunburst(df, com_informal=False) -> pd.DataFrame:
    q = base_questionario(df)
    q = q[q["trabalhou_carteira_estagio"].isin(["Sim", "Não"]) & q["jovem_aprendiz"].isin(["Sim", "Não"])]
    path = ["Carteira/estágio: " + q["trabalhou_carteira_estagio"], "Jovem aprendiz: " + q["jovem_aprendiz"]]
    cols = ["carteira", "jovem_aprendiz"]
    if com_informal:
        q = q[q["trabalho_informal"].isin(["Sim", "Não"])]
        path = [p.loc[q.index] for p in path] + ["Informal: " + q["trabalho_informal"]]
        cols.append("informal")
    t = pd.concat(path, axis=1, keys=cols).value_counts().reset_index(name="inscritos")
    return t


def _chave(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(t)) if not unicodedata.combining(c)).lower()


def area_curso(texto: str) -> str:
    k = _chave(texto)
    for area, padrao in AREAS_CURSO:
        if re.search(padrao, k):
            return area
    return "Outros"


def cursos(df):
    """(contagem por área, exemplos de respostas por área)."""
    q = base_questionario(df)
    t = q.loc[q["curso_profissionalizante"].eq("Sim"), "curso_profissionalizante_detalhe"]
    t = t[~t.isin(ROTULOS) & t.ne("")]
    areas = t.map(area_curso)
    cont = areas.value_counts().rename_axis("area").reset_index(name="inscritos").sort_values("inscritos")
    exemplos = pd.DataFrame({"area": areas, "resposta": t})
    return cont, exemplos


# ---------------------------------------------------------------------------
# Aba 5 — Território: dados prontos para o mapa (Parte 2)
# ---------------------------------------------------------------------------
def pct_baixa_renda_por_local(df, nivel) -> pd.DataFrame:
    q = base_questionario(df)
    r = q[q["faixa_renda_per_capita"].isin(ORDEM_RENDA_PC) & ~q[nivel].isin(ROTULOS) & q[nivel].ne("")]
    return r.groupby(nivel)["faixa_renda_per_capita"].agg(
        lambda s: round(s.isin(BAIXA_RENDA).mean() * 100, 1)).rename("pct_baixa_renda").reset_index()


UF_CODIGO = {"RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15, "AP": 16, "TO": 17, "MA": 21, "PI": 22,
             "CE": 23, "RN": 24, "PB": 25, "PE": 26, "AL": 27, "SE": 28, "BA": 29, "MG": 31, "ES": 32,
             "RJ": 33, "SP": 35, "PR": 41, "SC": 42, "RS": 43, "MS": 50, "MT": 51, "GO": 52, "DF": 53}
MIN_INSCRITOS_BAIRRO = 10   # DECISOES.md 7.2.54: abaixo disso o % de baixa renda fica sem cor


def _coordenadas_municipios() -> pd.DataFrame:
    from .territorio import ARQ_MUNICIPIOS, chave
    m = pd.read_csv(ARQ_MUNICIPIOS, usecols=["nome", "latitude", "longitude", "codigo_uf"])
    m["k"] = m["nome"].map(chave)
    return m


def territorio_municipios(df) -> pd.DataFrame:
    """Uma linha por município: inscritos, % de baixa renda e coordenadas (mapa de símbolos proporcionais).
    Municípios sem coordenada (nome digitado que não existe no IBGE) ficam com latitude vazia."""
    from .territorio import chave
    d = df[~df["cidade"].isin(ROTULOS) & df["cidade"].ne("")]
    g = d.groupby(["cidade", "uf"]).size().reset_index(name="inscritos")
    g = g.merge(pct_baixa_renda_por_local(df, "cidade"), on="cidade", how="left")
    # mesma regra dos bairros (DECISOES.md 7.2.72): com menos de MIN_INSCRITOS_BAIRRO respostas de renda, sem cor
    q = base_questionario(df)
    resp = q[q["faixa_renda_per_capita"].isin(ORDEM_RENDA_PC)].groupby("cidade").size().rename("respondentes")
    g = g.merge(resp, on="cidade", how="left")
    g.loc[g["respondentes"].fillna(0) < MIN_INSCRITOS_BAIRRO, "pct_baixa_renda"] = float("nan")
    g["k"] = g["cidade"].map(chave)
    g["codigo_uf"] = g["uf"].map(UF_CODIGO)
    return g.merge(_coordenadas_municipios(), on=["k", "codigo_uf"], how="left").drop(columns=["k", "nome"])


def territorio_bairros(df) -> tuple[pd.DataFrame, int]:
    """Bairros oficiais de Porto Alegre (coluna bairro_poa): inscritos e % de baixa renda.
    % só para bairros com MIN_INSCRITOS_BAIRRO ou mais respondentes da renda. Devolve também
    quantos inscritos de POA ficaram 'Não identificado'."""
    from .territorio import NAO_IDENTIFICADO
    d = df[df["cidade"].eq("Porto Alegre")]
    nao_ident = int(d["bairro_poa"].eq(NAO_IDENTIFICADO).sum())
    d = d[~d["bairro_poa"].isin(ROTULOS | {NAO_IDENTIFICADO}) & d["bairro_poa"].ne("")]
    g = d.groupby("bairro_poa").size().reset_index(name="inscritos")
    q = base_questionario(d)
    r = q[q["faixa_renda_per_capita"].isin(ORDEM_RENDA_PC)]
    pct = r.groupby("bairro_poa")["faixa_renda_per_capita"].agg(
        respondentes="size", pct_baixa_renda=lambda s: round(s.isin(BAIXA_RENDA).mean() * 100, 1)).reset_index()
    g = g.merge(pct, on="bairro_poa", how="left")
    g.loc[g["respondentes"].fillna(0) < MIN_INSCRITOS_BAIRRO, "pct_baixa_renda"] = float("nan")
    return g, nao_ident
