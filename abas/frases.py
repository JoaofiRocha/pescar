# -*- coding: utf-8 -*-
"""
Frases de resposta abaixo de cada pergunta (DECISOES.md 7.2.66–67).

Regras para funcionar com qualquer planilha nova:
  - só descrevem (maior, menor, mais comum, quanto); não dão veredito ("sim", "pouca") nem
    citam nomes ou categorias fixos — tudo sai dos dados filtrados;
  - cada função devolve o texto ou None; se faltar dado ou der erro, a frase não aparece
    (comum.resposta captura) e o gráfico segue normal.
"""
from pipeline import dashboard_dados as D
from .comum import lista, n_br, pc

LIMIAR_BAIXA_RENDA = 70   # % — mesma referência da escala de cor (DECISOES.md 7.2.62)


def _mais_comum(serie):
    c = D.contagem(serie)
    if c.empty:
        return None
    r = c.sort_values("pct", ascending=False).iloc[0]
    return r["categoria"], r["pct"]


def abertura(df):
    k = D.kpis(df)
    return (f"Com os filtros atuais: **{n_br(k['inscritos'])} inscritos** em {k['unidades']} {'unidade' if k['unidades'] == 1 else 'unidades'}, "
            f"**{pc(k['pct_mulheres'])} mulheres**, idade mediana de **{k['idade_mediana']:.0f} anos** e "
            f"**{pc(k['pct_baixa_renda'])} de baixa renda** (até ½ SM per capita).")


# --- Visão geral -------------------------------------------------------------
def unidades(t):
    por_un = t.groupby("sede")["inscritos"].sum().sort_values(ascending=False)
    por_fx = t.groupby("faixa_etaria")["inscritos"].sum()
    if len(por_un) < 2:
        return None
    top = por_un.head(3)
    return (f"As {len(top)} unidades com mais inscritos — **{lista(top.index)}** — somam "
            f"{pc(top.sum() / por_un.sum() * 100)}. Faixa etária mais comum: **{por_fx.idxmax()}** "
            f"({pc(por_fx.max() / por_fx.sum() * 100)}).")


def canais(ct):
    ct = ct.sort_values("pct", ascending=False)
    if len(ct) < 2:
        return None
    return (f"Canais mais citados: **{ct['canal'].iat[0]}** ({pc(ct['pct'].iat[0])}) e "
            f"**{ct['canal'].iat[1]}** ({pc(ct['pct'].iat[1])}).")


def anos(comp):
    a, b = comp["ano_a"].iat[0], comp["ano_b"].iat[0]
    ta, tb = comp["inscritos_a"].sum(), comp["inscritos_b"].sum()
    var = (tb - ta) / ta * 100
    txt = f"De {a} para {b}: **{n_br(ta)} → {n_br(tb)} inscritos** ({'+' if var > 0 else ''}{pc(var)})."
    if len(comp) < 2:
        return txt
    txt += f" Das {len(comp)} unidades presentes nos dois anos, {(comp['variacao'] < 0).sum()} tiveram queda"
    pior, melhor = comp.loc[comp["variacao"].idxmin()], comp.loc[comp["variacao"].idxmax()]
    if pior["variacao"] < 0:
        txt += f"; a maior queda foi em **{pior['sede']}** ({int(pior['variacao']):+})"
    if melhor["variacao"] > 0:
        txt += f"; a maior alta, em **{melhor['sede']}** ({int(melhor['variacao']):+})"
    return txt + "."


# --- Perfil ------------------------------------------------------------------
def perfil_tipico(df, q):
    partes = []
    for rotulo, serie in [("sexo", df["sexo"].map({"F": "Feminino", "M": "Masculino"}).fillna(df["sexo"])),
                          ("raça/cor", df["raca"]), ("idade", df["faixa_etaria"]),
                          ("estuda atualmente", q["estuda_atualmente"])]:
        m = _mais_comum(serie)
        if m:
            partes.append(f"{rotulo} **{m[0]}** ({pc(m[1])})")
    return ("Categoria mais comum em cada característica: " + lista(partes) + ".") if partes else None


def perfil_unidades(pct):
    pct = pct.dropna(axis=1, how="all")
    if len(pct) < 2 or pct.empty:
        return None
    col = (pct.max() - pct.min()).idxmax()
    return (f"Maior diferença entre unidades: **{col}**, de {pc(pct[col].min())} em {pct[col].idxmin()} "
            f"a {pc(pct[col].max())} em {pct[col].idxmax()}.")


def deficiencia(df):
    td = df["tem_deficiencia"]
    validos = td.isin(["Sim", "Não"]).sum()
    if not validos:
        return None
    txt = f"**{pc((td == 'Sim').sum() / validos * 100, 1)}** declararam deficiência"
    m = _mais_comum(df["tipo_deficiencia"])
    return txt + (f"; tipo mais citado: **{m[0]}**." if m else ".")


# --- Renda -------------------------------------------------------------------
def renda(b, media, t):
    if b.empty:
        return None
    acima = (b["pct_baixa_renda"] >= LIMIAR_BAIXA_RENDA).sum()
    menor, maior = b.iloc[0], b.iloc[-1]
    ext = t.loc[t["faixa_renda_per_capita"].eq(D.ORDEM_RENDA_PC[0]), "inscritos"].sum() / t["inscritos"].sum() * 100
    faixa = f" Na faixa {D.ORDEM_RENDA_PC[0]}: {pc(ext)} dos respondentes."
    if len(b) == 1:
        return f"**{pc(media, 1)}** de baixa renda em {menor['sede']}." + faixa
    return (f"**{acima} de {len(b)}** unidades com {LIMIAR_BAIXA_RENDA}% ou mais de baixa renda; média das unidades "
            f"**{pc(media, 1)}**, de {pc(menor['pct_baixa_renda'])} ({menor['sede']}) a {pc(maior['pct_baixa_renda'])} "
            f"({maior['sede']})." + faixa)


# --- Escolaridade --------------------------------------------------------------
def escolaridade(links):
    est = links[links["origem"].eq("Inscritos")].set_index("destino")["valor"]
    etapas = links[links["origem"].str.startswith("Estuda")].groupby("destino")["valor"].sum()
    if not est.sum() or etapas.empty:
        return None
    txt = (f"**{pc(est.get('Estuda: Sim', 0) / est.sum() * 100)}** estudam. Etapa mais comum: **{etapas.idxmax()}** "
           f"({pc(etapas.max() / etapas.sum() * 100)}).")
    em = links[links["origem"].str.startswith("EM ") & ~links["origem"].eq("EM concluído")
               & links["destino"].str.startswith("Idade")]
    if em["valor"].sum():
        atras = em[em["destino"].isin(["Idade 18–19", "Idade 20–24", "Idade 25 ou mais"])]["valor"].sum()
        txt += f" Entre quem cursa o Ensino Médio, **{pc(atras / em['valor'].sum() * 100)}** têm 18 anos ou mais."
    return txt


# --- Experiência ---------------------------------------------------------------
def experiencia(s, com_inf):
    cols = [c for c in s.columns if c != "inscritos"]
    nunca = s[s[cols].apply(lambda r: all(str(v).endswith(": Não") for v in r), axis=1)]["inscritos"].sum()
    tipos = "carteira, estágio, jovem aprendiz nem informal" if com_inf else "carteira, estágio nem como jovem aprendiz"
    return f"**{pc(nunca / s['inscritos'].sum() * 100)}** nunca trabalharam ({tipos})."


def cursos(cont):
    if cont.empty:
        return None
    r = cont.sort_values("inscritos", ascending=False).iloc[0]
    n = int(r["inscritos"])
    return f"Área mais citada: **{r['area']}** ({n_br(n)} {'citação' if n == 1 else 'citações'})."


# --- Território ----------------------------------------------------------------
def territorio(mun, bai):
    if mun.empty:
        return None
    top = mun.nlargest(3, "inscritos")
    if len(top) == 1:
        txt = f"Todos os inscritos filtrados moram em **{top['cidade'].iat[0]}**."
    else:
        txt = (f"Municípios com mais inscritos: **{lista(top['cidade'])}** "
               f"({pc(top['inscritos'].sum() / mun['inscritos'].sum() * 100)} juntos).")
    b = bai.dropna(subset=["pct_baixa_renda"])
    if len(b) >= 2:
        hi, lo = b.loc[b["pct_baixa_renda"].idxmax()], b.loc[b["pct_baixa_renda"].idxmin()]
        txt += (f" Nos bairros de Porto Alegre, a baixa renda vai de {pc(lo['pct_baixa_renda'])} ({lo['bairro_poa']}) "
                f"a **{pc(hi['pct_baixa_renda'])} ({hi['bairro_poa']})**.")
    return txt
