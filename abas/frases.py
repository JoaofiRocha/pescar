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
    partes = [f"**{pc(k['pct_mulheres'])} mulheres**"]
    if k["idade_mediana"] == k["idade_mediana"]:   # não é NaN
        partes.append(f"idade mediana de **{k['idade_mediana']:.0f} anos**")
    if k["pct_baixa_renda"] == k["pct_baixa_renda"]:
        partes.append(f"**{pc(k['pct_baixa_renda'])} de baixa renda** (até ½ SM per capita, entre quem respondeu)")
    return (f"Com os filtros atuais: **{n_br(k['inscritos'])} inscritos** em {k['unidades']} "
            f"{'unidade' if k['unidades'] == 1 else 'unidades'}: " + lista(partes) + ".")


# --- Visão geral -------------------------------------------------------------
def unidades(t):
    por_un = t.groupby("sede")["inscritos"].sum().sort_values(ascending=False)
    por_fx = t.groupby("faixa_etaria")["inscritos"].sum()
    if len(por_un) < 2:
        return None
    top = por_un.head(3)
    return (f"As {len(top)} unidades com mais inscritos — **{lista(top.index)}** — somam "
            f"{pc(top.sum() / por_un.sum() * 100)} dos inscritos. Faixa etária mais comum: **{por_fx.idxmax()} anos** "
            f"({pc(por_fx.max() / por_fx.sum() * 100)}).")


def canais(ct):
    ct = ct.sort_values("pct", ascending=False)
    if len(ct) < 2:
        return None
    return (f"Canais mais citados: **{ct['canal'].iat[0]}** ({pc(ct['pct'].iat[0])} dos que responderam) e "
            f"**{ct['canal'].iat[1]}** ({pc(ct['pct'].iat[1])}). Cada jovem pode citar mais de um canal.")


def anos(comp):
    a, b = comp["ano_a"].iat[0], comp["ano_b"].iat[0]
    ta, tb = comp["inscritos_a"].sum(), comp["inscritos_b"].sum()
    if not ta:
        return None
    var = (tb - ta) / ta * 100
    if len(comp) == 1:
        return f"Em {comp['sede'].iat[0]}, de {a} para {b}: **{n_br(ta)} → {n_br(tb)} inscritos** ({'+' if var > 0 else ''}{pc(var)})."
    txt = (f"Nas {len(comp)} unidades presentes em {a} e {b}: **{n_br(ta)} → {n_br(tb)} inscritos** "
           f"({'+' if var > 0 else ''}{pc(var)}). {(comp['variacao'] < 0).sum()} delas tiveram queda")
    pior, melhor = comp.loc[comp["variacao"].idxmin()], comp.loc[comp["variacao"].idxmax()]
    if pior["variacao"] < 0:
        txt += f"; a maior queda foi em **{pior['sede']}** ({int(pior['variacao']):+})"
    if melhor["variacao"] > 0:
        txt += f"; a maior alta, em **{melhor['sede']}** ({int(melhor['variacao']):+})"
    return txt + "."


# --- Perfil ------------------------------------------------------------------
def perfil_tipico(df, q):
    partes = []
    for rotulo, serie, sufixo in [("sexo", df["sexo"].map({"F": "Feminino", "M": "Masculino"}).fillna(df["sexo"]), ""),
                                  ("raça/cor", df["raca"], ""), ("idade", df["faixa_etaria"], " anos"),
                                  ("estuda atualmente", q["estuda_atualmente"], "")]:
        m = _mais_comum(serie)
        if m:
            partes.append(f"{rotulo}: **{m[0]}{sufixo}** ({pc(m[1])})")
    return ("Resposta mais comum em cada característica — " + lista(partes) + ".") if partes else None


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
    if not (td == "Sim").any():
        return "Nenhum inscrito declarou deficiência."
    txt = f"**{pc((td == 'Sim').sum() / validos * 100, 1)}** dos inscritos declararam deficiência ({n_br((td == 'Sim').sum())})"
    m = _mais_comum(df["tipo_deficiencia"])
    return txt + (f"; tipo mais citado: **{m[0]}**." if m else ".")


# --- Renda -------------------------------------------------------------------
def renda(b, media, t):
    if b.empty:
        return None
    acima = (b["pct_baixa_renda"] >= LIMIAR_BAIXA_RENDA).sum()
    menor, maior = b.iloc[0], b.iloc[-1]
    ext = t.loc[t["faixa_renda_per_capita"].eq(D.ORDEM_RENDA_PC[0]), "inscritos"].sum() / t["inscritos"].sum() * 100
    faixa = f" {pc(ext)} dos respondentes estão na faixa {D.ORDEM_RENDA_PC[0]}."
    if len(b) == 1:
        return f"**{pc(media, 1)}** de baixa renda em {menor['sede']}." + faixa
    return (f"**{acima} de {len(b)}** unidades com {LIMIAR_BAIXA_RENDA}% ou mais de baixa renda; média das unidades "
            f"**{pc(media, 1)}**, de {pc(menor['pct_baixa_renda'])} ({menor['sede']}) a {pc(maior['pct_baixa_renda'])} "
            f"({maior['sede']})." + faixa)


# --- Escolaridade --------------------------------------------------------------
def escolaridade(links, q):
    est = links[links["origem"].eq("Inscritos")].set_index("destino")["valor"]
    etapas = links[links["origem"].str.startswith("Estuda")].groupby("destino")["valor"].sum()
    if not est.sum() or etapas.empty:
        return None
    txt = (f"**{pc(est.get('Estuda: Sim', 0) / est.sum() * 100)}** estudam. Escolaridade mais comum: "
           f"**{etapas.idxmax()}** ({pc(etapas.max() / etapas.sum() * 100)}).")
    # distorção idade-série: só quem ESTUDA e está do 1º ao 3º ano do EM (o Sankey junta quem parou de estudar)
    cursando = q[q["estuda_atualmente"].eq("Sim") & q["escolaridade"].map(D.ETAPAS).isin(["EM 1º ano", "EM 2º ano", "EM 3º ano"])
                 & q["faixa_etaria"].isin(D.ORDEM_FAIXA_ETARIA)]
    if len(cursando):
        atras = cursando["faixa_etaria"].isin(["18–19", "20–24", "25 ou mais"]).mean() * 100
        txt += f" Entre quem cursa o Ensino Médio, **{pc(atras)}** têm 18 anos ou mais."
    return txt


# --- Experiência ---------------------------------------------------------------
def experiencia(s, com_inf):
    if s.empty or "inscritos" not in s:
        return None
    cols = [c for c in s.columns if c != "inscritos"]
    nunca = s[s[cols].apply(lambda r: all(str(v).endswith(": Não") for v in r), axis=1)]["inscritos"].sum()
    tipos = ("com carteira, estágio, como jovem aprendiz nem informalmente (só formulário longo)" if com_inf
             else "com carteira, estágio nem como jovem aprendiz")
    return f"**{pc(nunca / s['inscritos'].sum() * 100)}** nunca trabalharam {tipos}."


def cursos(cont):
    cont = cont[~cont["area"].isin(["Outros", "Outro"])]   # "Outros" não informa a área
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
