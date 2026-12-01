# -*- coding: utf-8 -*-
"""
Etapa 3 — Padronização de categorias (DECISOES.md 7.2.23).

Valores de faltante ("-", "Não respondeu socioeconômico", "Não se aplica",
"Não informado") passam intactos por todas as regras.
"""
import re
import unicodedata

import pandas as pd

from . import config as C

ROTULOS = {C.SEM_COLUNA, C.NAO_RESPONDEU, C.NAO_SE_APLICA, C.NAO_INFORMADO}


def chave(t: str) -> str:
    """Texto sem acento, minúsculo, sem pontuação nas pontas — para comparar."""
    t = "".join(ch for ch in unicodedata.normalize("NFKD", str(t)) if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t.lower()).strip(" .!,;:")


def _aplicar(serie: pd.Series, funcao) -> pd.Series:
    return serie.map(lambda v: v if (pd.isna(v) or v in ROTULOS) else funcao(v))


# ---------------------------------------------------------------------------
# tipo_deficiencia
# ---------------------------------------------------------------------------
def tipo_deficiencia(v):
    k = chave(v)
    if k.startswith(("fisic", "fisico")):
        return "Física"
    if k.startswith(("visu", "vicu", "visao", "cegu", "baixa visao")):
        return "Visual"
    if k.startswith(("audi", "surd")):
        return "Auditiva"
    if k.startswith("intelec"):
        return "Intelectual"
    return "Outra"


# ---------------------------------------------------------------------------
# grau_parentesco_responsavel
# ---------------------------------------------------------------------------
def parentesco(v):
    k = chave(v)
    tem = lambda *p: any(re.search(rf"\b{x}\b", k) for x in p)
    mae, pai = tem("mae", "madrasta"), tem("pai", "padrasto")
    if mae and pai:
        return "Mãe e pai"
    if mae:
        return "Mãe"
    if pai:
        return "Pai"
    if tem("avo", "vo", "avos", "bisavo"):
        return "Avó/Avô"
    if tem("tia", "tio", "tias", "tios"):
        return "Tio(a)"
    if tem("irma", "irmao", "irmaos", "irmas"):
        return "Irmão(ã)"
    if tem("guardia", "guardiao", "tutor", "tutora", "responsavel legal"):
        return "Guardião(ã)/Tutor(a)"
    if re.fullmatch(r"[\d°ºo ]*(grau)?|primeiro grau|segundo grau|\(?mae\)? primeiro grau", k) or not k:
        return "Não identificável"
    if tem("prima", "primo", "sogra", "sogro", "namorado", "namorada", "esposo", "esposa", "marido",
           "filha", "filho", "madrinha", "padrinho", "cunhada", "cunhado"):
        return "Outro"
    return "Não identificável"


# ---------------------------------------------------------------------------
# Perguntas "Sim/Não + Se sim, ..." -> coluna Sim/Não + coluna _detalhe
# ---------------------------------------------------------------------------
PERGUNTAS_SE_SIM = {
    "curso_profissionalizante":   "Se sim, qual?",
    "trabalhou_carteira_estagio": "Se sim. Por quanto tempo?",
    "trabalho_informal":          "Se sim, no que?",
    "jovem_aprendiz":             "Se sim, onde e por quanto tempo?",
    "participou_outra_unidade":   "Se sim, onde e quando?",
}


def separar_se_sim(df: pd.DataFrame, col: str, prefixo: str) -> pd.DataFrame:
    resp, det = [], []
    for v in df[col]:
        if pd.isna(v) or v in ROTULOS:
            resp.append(v); det.append(v); continue
        k = chave(v)
        if k in ("nao", "n"):
            resp.append("Não"); det.append(C.NAO_SE_APLICA)
        elif k == "sim":
            resp.append("Sim"); det.append(C.NAO_INFORMADO)
        elif v.startswith(prefixo):
            texto = v[len(prefixo):].strip()
            resp.append("Sim"); det.append(texto if texto else C.NAO_INFORMADO)
        elif "|" in v:                         # marcou Sim e Não ao mesmo tempo
            resp.append(C.NAO_INFORMADO); det.append(v)
        else:                                  # texto sem prefixo: resposta afirmativa descrita
            resp.append("Sim"); det.append(v)
    df[col] = resp
    df.insert(df.columns.get_loc(col) + 1, f"{col}_detalhe", det)
    return df


# ---------------------------------------------------------------------------
# interesse_cursos_curtos -> Sim / Não / Talvez / Outro (+ texto original)
# ---------------------------------------------------------------------------
RE_TALVEZ = re.compile(r"\b(talvez|depende|dependendo|a depender|nao sei|se possivel|pode ser|quem sabe|"
                       r"possivelmente|tanto faz|acredito que sim|provavelmente|se tiver|se houver|se der)\b")
RE_NAO = re.compile(r"^(nao|n|nope)\b(?! sei)|^no$|^acho que nao|^por enquanto nao|^no momento\b.*\bnao\b|^nao no momento")
RE_SIM = re.compile(r"^(s+i+[mn]+|si|ss|s|yes|claro|com certeza|certeza|gostaria|quero|tenho interesse|"
                    r"adoraria|aceito|com toda certeza|obvio|positivo|ok)\b|\b(gostaria|interesse|interessad[oa]|"
                    r"quero|adoraria|com certeza|sim)\b")


def interesse(v):
    k = chave(v)
    if RE_TALVEZ.search(k):
        return "Talvez"
    if RE_NAO.search(k):
        return "Não"
    if RE_SIM.search(k):
        return "Sim"
    return "Outro"


# ---------------------------------------------------------------------------
# como_conheceu -> uma coluna Sim/Não por opção
# ---------------------------------------------------------------------------
OPCOES_CONHECEU = {
    "Através de amigos": "conheceu_amigos",
    "Através de parentes": "conheceu_parentes",
    "Através de um amigo que já participou do Pescar": "conheceu_ex_participante",
    "No site": "conheceu_site",
    "No Facebook": "conheceu_facebook",
    "Na escola": "conheceu_escola",
    "Outros": "conheceu_outros",
    "CRAS": "conheceu_cras",
    "Você é filho de funcionário ou terceirizado da empresa": "conheceu_filho_funcionario",
    "CREAS": "conheceu_creas",
    "No Jornal": "conheceu_jornal",
}


def separar_como_conheceu(df: pd.DataFrame) -> pd.DataFrame:
    pos = df.columns.get_loc("como_conheceu") + 1
    marcadas = df["como_conheceu"].map(
        lambda v: None if (pd.isna(v) or v in ROTULOS) else {x.strip() for x in str(v).split("|")})
    for i, (opcao, nome) in enumerate(OPCOES_CONHECEU.items()):
        col = [df.at[j, "como_conheceu"] if m is None else ("Sim" if opcao in m else "Não")
               for j, m in marcadas.items()]
        df.insert(pos + i, nome, col)
    return df


# ---------------------------------------------------------------------------
# Localização
# ---------------------------------------------------------------------------
UFS = {"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR",
       "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"}


def corrigir_uf(df: pd.DataFrame) -> pd.DataFrame:
    """UF inválida (ex.: 'Canoas') -> UF mais frequente daquele nome de cidade nos dados."""
    validos = df[df["uf"].isin(UFS)]
    uf_da_cidade = validos.groupby(validos["cidade"].map(chave))["uf"].agg(lambda s: s.mode().iat[0])
    invalida = ~df["uf"].isin(UFS | ROTULOS) & df["uf"].notna()
    for i in df.index[invalida]:
        sugestao = uf_da_cidade.get(chave(df.at[i, "uf"])) or uf_da_cidade.get(chave(df.at[i, "cidade"]))
        df.at[i, "uf"] = sugestao if sugestao else C.NAO_INFORMADO
    return df


def unificar_grafia(df: pd.DataFrame, col: str, grupo=None) -> pd.DataFrame:
    """Grafias que só diferem em maiúsculas/acentos/espaços -> forma mais frequente."""
    m = df[col].notna() & ~df[col].isin(ROTULOS)
    chaves = df.loc[m, col].map(chave)
    if grupo:
        chaves = df.loc[m, grupo].astype(str) + "||" + chaves
    canonica = df.loc[m, col].groupby(chaves).agg(lambda s: s.value_counts().index[0])
    df.loc[m, col] = chaves.map(canonica)
    return df


# ---------------------------------------------------------------------------
def padronizar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["tipo_deficiencia"] = _aplicar(df["tipo_deficiencia"], tipo_deficiencia)
    df["grau_parentesco_responsavel"] = _aplicar(df["grau_parentesco_responsavel"], parentesco)
    df["moradia_construcao"] = _aplicar(df["moradia_construcao"],
                                        lambda v: "Outro" if v.startswith("Outro") else v)
    for col, prefixo in PERGUNTAS_SE_SIM.items():
        df = separar_se_sim(df, col, prefixo)

    texto = df["interesse_cursos_curtos"].copy()
    df["interesse_cursos_curtos"] = _aplicar(texto, interesse)
    df.insert(df.columns.get_loc("interesse_cursos_curtos") + 1, "interesse_cursos_curtos_texto", texto)

    df = separar_como_conheceu(df)
    df = corrigir_uf(df)
    df = unificar_grafia(df, "cidade", grupo="uf")
    df = unificar_grafia(df, "bairro", grupo="cidade")
    return df
