# -*- coding: utf-8 -*-
"""
Relatório do pré-processamento, coluna por coluna.

Roda as etapas do pipeline uma a uma sobre os arquivos vigentes (dados/brutos/),
mede o que cada etapa alterou em cada coluna e gera:
    relatorio/preprocessamento.md          relatório legível (tabelas "tratamento | linhas")
    relatorio/preprocessamento_ajustes.csv  mesma informação em formato longo

Todas as contagens se referem às linhas da tabela final (após a exclusão das duplicadas).

Uso:
    python -m pipeline.relatorio
"""
from collections import OrderedDict
from datetime import datetime

import pandas as pd

from . import config as C
from .consistencia import colunas_quantidade_por_linha, remover_duplicadas
from .faltantes import rotular_faltantes
from .ingestao import COLUNAS_MODELO, ler_planilha, normalizar_cabecalho, vigentes, ingerir
from .metricas import calcular_metricas, salario_minimo_referencia
from .outliers import tratar_outliers
from .padronizacao import OPCOES_CONHECEU, PERGUNTAS_SE_SIM, padronizar

ROTULOS = [C.SEM_COLUNA, C.NAO_RESPONDEU, C.NAO_SE_APLICA, C.NAO_INFORMADO]
PASTA = C.RAIZ / "relatorio"

GRUPOS = OrderedDict([
    ("Identificação", ["codigo_candidato", "respondeu_socioeconomico"]),
    ("Perfil", ["data_nascimento", "idade", "idade_declarada", "sexo", "raca", "tem_deficiencia", "tipo_deficiencia"]),
    ("Território", ["bairro", "cidade", "uf"]),
    ("Como conheceu o Pescar", ["como_conheceu"]),
    ("Composição da casa", ["pessoas_moram", "pessoas_trabalham", "criancas_0_3", "criancas_4_12",
                            "adolescentes_13_18", "idosos_65_mais", "pessoas_deficiencia_casa",
                            "grau_parentesco_responsavel"]),
    ("Renda", ["renda_familiar", "programa_transferencia_renda"]),
    ("Moradia", ["moradia_tipo", "moradia_construcao"]),
    ("Escola", ["estuda_atualmente", "escolaridade", "tipo_escola", "nome_escola", "horario_aulas"]),
    ("Trabalho e formação", ["curso_profissionalizante", "trabalhou_carteira_estagio", "trabalho_informal",
                             "jovem_aprendiz", "participou_outra_unidade", "interesse_cursos_curtos"]),
])

DESCRICAO = {
    "codigo_candidato": "Código do candidato no sistema (numeração reinicia em cada arquivo)",
    "respondeu_socioeconomico": "Se o candidato respondeu o questionário socioeconômico",
    "data_nascimento": "Data de nascimento", "idade": "Idade na data de exportação dos arquivos",
    "idade_declarada": "Idade declarada pelo jovem no questionário, no dia da inscrição",
    "sexo": "Sexo", "raca": "Raça/cor", "tem_deficiencia": "Declara deficiência",
    "tipo_deficiencia": "Tipo de deficiência", "bairro": "Bairro onde mora", "cidade": "Cidade onde mora",
    "uf": "Estado onde mora", "como_conheceu": "Como conheceu a unidade (múltipla escolha)",
    "pessoas_moram": "Quantas pessoas moram com o jovem (sem contar ele)",
    "pessoas_trabalham": "Quantas pessoas da casa trabalham ou têm renda",
    "criancas_0_3": "Crianças de 0 a 3 anos na casa", "criancas_4_12": "Crianças de 4 a 12 anos na casa",
    "adolescentes_13_18": "Adolescentes de 13 a 18 anos na casa", "idosos_65_mais": "Idosos acima de 65 anos na casa",
    "pessoas_deficiencia_casa": "Pessoas com deficiência na casa",
    "grau_parentesco_responsavel": "Parentesco com o representante legal",
    "renda_familiar": "Renda familiar mensal (R$)", "programa_transferencia_renda": "Família em programa de transferência de renda",
    "moradia_tipo": "Situação da moradia (própria, alugada…)", "moradia_construcao": "Tipo de construção",
    "estuda_atualmente": "Estuda atualmente", "escolaridade": "Até que ano estudou / está estudando",
    "tipo_escola": "Rede da escola", "nome_escola": "Nome da escola (texto livre)", "horario_aulas": "Turno das aulas",
    "curso_profissionalizante": "Já fez curso profissionalizante",
    "trabalhou_carteira_estagio": "Já trabalhou com carteira assinada ou estágio",
    "trabalho_informal": "Já teve trabalho informal", "jovem_aprendiz": "Já foi jovem aprendiz",
    "participou_outra_unidade": "Já participou de outra unidade do Pescar",
    "interesse_cursos_curtos": "Interesse em cursos profissionalizantes mais curtos",
}


# ---------------------------------------------------------------------------
def _executar_etapas():
    t0, log, _ = ingerir()
    t1 = rotular_faltantes(t0)
    t2 = padronizar(t1)
    t3 = tratar_outliers(t2)
    t4, n_dup = remover_duplicadas(t3)
    t4, classe = colunas_quantidade_por_linha(t4, COLUNAS_MODELO)
    t5 = calcular_metricas(t4, log)
    manter = ~t3.duplicated(["sede_id", "codigo_candidato"], keep="first")
    return t0, t1, t2, t3, t5, manter, n_dup, classe


def _vazio_coluna_regra(t0, t1, col):
    """Linhas em que a coluna existia mas virou '-' pela regra 'coluna 100% vazia na unidade'."""
    return ((t0[col] != C.SEM_COLUNA) & (t1[col] == C.SEM_COLUNA))


def _descartadas_por_arquivo():
    contagem = {}
    for p in vigentes().values():
        _, i, bruto = ler_planilha(p)
        for h in {normalizar_cabecalho(x) for x in bruto.iloc[i]}:
            contagem[h] = contagem.get(h, 0) + 1
    return {c: contagem.get(normalizar_cabecalho(c), 0) for c in C.DESCARTAR}


def coletar():
    t0, t1, t2, t3, final, manter, n_dup, classe = _executar_etapas()
    k = manter  # só linhas que estão na tabela final
    linhas = []   # (coluna, etapa, tratamento, n)

    def add(col, etapa, trat, n):
        n = int(n)
        if n:
            linhas.append((col, etapa, trat, n))

    for col in COLUNAS_MODELO:
        regra_vazia = _vazio_coluna_regra(t0, t1, col) & k
        add(col, "2. Faltantes", "Coluna não existe no arquivo da unidade → \"-\"",
            ((t0[col] == C.SEM_COLUNA) & k).sum())
        add(col, "2. Faltantes", "Pergunta não feita na unidade (coluna 100% vazia) → \"-\"", regra_vazia.sum())
        if col not in C.COLUNAS_NUMERICAS and col not in C.COLUNAS_DATA:
            for rot in (C.NAO_RESPONDEU, C.NAO_SE_APLICA, C.NAO_INFORMADO):
                add(col, "2. Faltantes", f"Vazio → \"{rot}\"", ((t1[col] == rot) & t0[col].isna() & k).sum())
        else:
            add(col, "2. Faltantes", "Vazio mantido vazio (coluna numérica)", (t0[col].isna() & ~regra_vazia & k).sum())

        # Etapa 3 — padronização
        antes, depois = t1[col], t2[col]
        valido = ~antes.isin(ROTULOS) & antes.notna() & k
        if col in PERGUNTAS_SE_SIM:
            prefixo = PERGUNTAS_SE_SIM[col]
            add(col, "3. Padronização", f"\"{prefixo}…\" separado em Sim + texto em {col}_detalhe",
                (valido & antes.astype(str).str.startswith(prefixo)).sum())
            ambos = valido & (depois == C.NAO_INFORMADO)
            add(col, "3. Padronização", "Marcou Sim e Não ao mesmo tempo → \"Não informado\"", ambos.sum())
            add(col, "3. Padronização", "Outras respostas padronizadas (grafias de Sim/Não ou texto sem o prefixo)",
                (valido & ~ambos & ~antes.astype(str).str.startswith(prefixo) & (antes != depois)).sum())
        elif col == "interesse_cursos_curtos":
            for classe_i in ["Sim", "Não", "Talvez", "Outro"]:
                add(col, "3. Padronização", f"Texto livre classificado como \"{classe_i}\" (original em _texto)",
                    (valido & (depois == classe_i)).sum())
        elif col == "como_conheceu":
            add(col, "3. Padronização", "Múltipla escolha separada em 11 colunas Sim/Não (conheceu_*)",
                valido.sum())
        else:
            mudou = valido & (antes != depois)
            if mudou.any():
                n_antes, n_depois = antes[valido].nunique(), depois[valido].nunique()
                add(col, "3. Padronização", f"Grafias unificadas ({n_antes} → {n_depois} valores distintos)", mudou.sum())

        # Etapa 4 — outliers (lidos da coluna `ajustes`)
        aj = t3.loc[k, "ajustes"].dropna().str.split("; ").explode()
        for texto, n in aj[aj.str.startswith(col + ":")].value_counts().items():
            add(col, "4. Outliers", texto.split(": ", 1)[1], n)
        if col in ("pessoas_trabalham", "renda_familiar"):
            add(col, "4. Outliers", "Valores trocados entre pessoas_trabalham e renda_familiar → ambos vazios",
                aj.str.startswith("pessoas_trabalham/renda_familiar").sum())

    tab = pd.DataFrame(linhas, columns=["coluna", "etapa", "tratamento", "linhas"])
    return tab, t0, final, manter, n_dup, classe


# ---------------------------------------------------------------------------
def _n(v) -> str:
    """12782 -> '12.782'"""
    return f"{int(v):,}".replace(",", ".")


def _md_tabela(df: pd.DataFrame) -> str:
    contagens = {"Linhas", "Quantidade", "Arquivos em que aparecia"}
    cab = "| " + " | ".join(df.columns) + " |\n|" + "|".join("---" for _ in df.columns) + "|\n"
    corpo = "\n".join("| " + " | ".join(_n(v) if (c in contagens and str(v).isdigit()) else str(v)
                                         for c, v in zip(df.columns, r)) + " |" for r in df.itertuples(index=False))
    return cab + corpo + "\n"


def _contagem(serie: pd.Series, ordem=None) -> pd.DataFrame:
    vc = serie.value_counts()
    if ordem:
        vc = vc.reindex([o for o in ordem if o in vc.index] + [i for i in vc.index if i not in ordem])
    return pd.DataFrame({"Valor": vc.index, "Linhas": vc.values.astype(int)})


def gerar_markdown(tab, t0, final, manter, n_dup, classe) -> str:
    n_final, n_bruto = len(final), len(t0)
    arquivos = final["sede_id"].nunique()
    validos = lambda c: (~final[c].isin(ROTULOS) & final[c].notna()).sum()
    out = [f"# Relatório do pré-processamento — inscritos do Projeto Pescar\n",
           f"Gerado em {datetime.now():%d/%m/%Y %H:%M} a partir de {arquivos} arquivos.\n"]

    # Visão geral
    out.append("## Visão geral\n")
    geral = pd.DataFrame([
        ("Arquivos lidos (um por unidade e ano)", arquivos),
        ("Linhas lidas dos arquivos", n_bruto),
        ("Linhas duplicadas excluídas (uma linha por tipo de deficiência)", n_dup),
        ("Inscritos na tabela final", n_final),
        ("Linhas deslocadas mantidas e marcadas (fora das análises do questionário)",
         int(final["linha_deslocada"].eq("Sim").sum())),
        ("Linhas com algum ajuste registrado na coluna `ajustes`", int(final["ajustes"].notna().sum())),
        ("Colunas do modelo (vindas dos arquivos)", len(COLUNAS_MODELO)),
        ("Colunas na tabela final", final.shape[1]),
    ], columns=["Item", "Quantidade"])
    out.append(_md_tabela(geral))

    out.append("\n**Convenção para dados faltantes (colunas de texto):** `-` = a unidade não tem a pergunta · "
               "`Não respondeu socioeconômico` · `Não se aplica` (ex.: tipo de deficiência de quem não tem) · "
               "`Não informado`. Nas colunas numéricas o faltante fica vazio (NaN).\n")

    # Etapa 1
    out.append("## Etapa 1 — Ingestão\n")
    desc = pd.DataFrame(list(_descartadas_por_arquivo().items()), columns=["Coluna descartada", "Arquivos em que aparecia"])
    desc = pd.concat([desc, pd.DataFrame([("Coluna1 … Coluna7 / Column 27 (transbordo de linhas deslocadas)",
                                           int((t0['linha_deslocada'] == 'Sim').groupby(t0['sede_id']).any().sum()))],
                                         columns=desc.columns)])
    out.append(_md_tabela(desc))
    cq = final.drop_duplicates("sede_id")["colunasQuantidade"].value_counts()
    out.append(f"\n`colunasQuantidade`: **Maioria** = {cq.get('Maioria', 0)} unidades "
               f"({_n((final['colunasQuantidade'] == 'Maioria').sum())} linhas); **Minoria** = {cq.get('Minoria', 0)} unidades "
               f"({_n((final['colunasQuantidade'] == 'Minoria').sum())} linhas), que têm também as "
               f"{(classe == 'Minoria').sum()} perguntas extras do formulário longo.\n")

    # Por coluna
    out.append("## Tratamento por coluna\n")
    for grupo, cols in GRUPOS.items():
        out.append(f"### {grupo}\n")
        for col in cols:
            sub = tab[tab["coluna"] == col][["etapa", "tratamento", "linhas"]]
            out.append(f"**`{col}`** — {DESCRICAO.get(col, '')} · {classe.get(col, '')} · "
                       f"valores válidos na tabela final: **{_n(validos(col))}**\n")
            if sub.empty:
                out.append("_Sem alterações._\n")
            else:
                sub = sub.rename(columns={"etapa": "Etapa", "tratamento": "Tratamento", "linhas": "Linhas"})
                sub["Tratamento"] = sub["Tratamento"].str.replace("->", "→").str.replace(">=", "≥")
                out.append(_md_tabela(sub))
            out.append("")

    # Etapa 5
    out.append("## Etapa 5 — Linhas deslocadas e duplicadas\n")
    desl = final[final["linha_deslocada"] == "Sim"][["sede", "ano", "codigo_candidato"]]
    out.append(f"{len(desl)} linhas com respostas fora do lugar (detectadas por ColunaX preenchida). "
               "Mantidas na tabela com `linha_deslocada = Sim`: contam nos totais de inscritos, mas ficam fora "
               "das análises do questionário socioeconômico.\n")
    desl = desl.assign(ano=desl["ano"].astype(str))
    out.append(_md_tabela(desl.groupby(["sede", "ano"]).size().reset_index(name="Linhas")
                          .rename(columns={"sede": "Unidade", "ano": "Ano"})))
    out.append(f"\n{n_dup} linhas duplicadas excluídas: o sistema de origem gera uma linha por tipo de deficiência; "
               "ficou a primeira linha de cada candidato (registro em `ajustes`).\n")

    # Etapa 6
    sm = salario_minimo_referencia()
    out.append("## Etapa 6 — Novas colunas\n")
    novas = pd.DataFrame([
        ("idade_inscricao", "idade declarada (quando existe e é coerente); senão, ano da inscrição − ano de nascimento"),
        ("idade_inscricao_origem", "Declarada / Calculada — de onde veio a idade_inscricao"),
        ("faixa_etaria", "Até 15 · 16–17 · 18–19 · 20–24 · 25 ou mais"),
        ("faixa_renda", f"renda familiar em salários mínimos (SM de referência: R$ {sm:,.2f})".replace(",", "X").replace(".", ",").replace("X", ".")),
        ("renda_per_capita", "renda_familiar ÷ (pessoas_moram + 1) — o jovem não está em pessoas_moram"),
        ("faixa_renda_per_capita", "Até R$ 218 (extrema pobreza — Lei 14.601/2023, art. 5º, II) · Até ½ SM (baixa renda — "
                                   "Decreto 11.016/2022, art. 5º, II) · ½ a 1 SM · Acima de 1 SM"),
        ("*_detalhe", "texto que vinha depois de \"Se sim, …\" nas 5 perguntas Sim/Não"),
        ("interesse_cursos_curtos_texto", "resposta original, antes da classificação"),
        ("conheceu_* (11 colunas)", "uma coluna Sim/Não por opção de \"como conheceu\""),
        ("colunasQuantidade", "Maioria / Minoria (unidade tem as perguntas do formulário longo?)"),
        ("linha_deslocada", "Sim / Não"), ("ajustes", "o que foi alterado na linha pelos outliers/duplicadas"),
        ("sede_id, sede, ano, arquivo_origem, linha_origem", "identificação e rastreio até o Excel original"),
    ], columns=["Coluna", "Como é calculada"])
    out.append(_md_tabela(novas))
    for col, ordem in [("faixa_etaria", [r for _, _, r in C.FAIXAS_ETARIAS]),
                       ("faixa_renda", ["Até 1 SM", "1 a 2 SM", "2 a 3 SM", "3 a 5 SM", "Acima de 5 SM"]),
                       ("faixa_renda_per_capita", ["Até R$ 218 (extrema pobreza)", "Até ½ SM (baixa renda)", "½ a 1 SM", "Acima de 1 SM"])]:
        out.append(f"\n**`{col}`**\n")
        out.append(_md_tabela(_contagem(final[col], ordem)))
    return "\n".join(out)


def main():
    tab, t0, final, manter, n_dup, classe = coletar()
    PASTA.mkdir(parents=True, exist_ok=True)
    tab.to_csv(PASTA / "preprocessamento_ajustes.csv", index=False, encoding=C.CSV_ENCODING)
    md = gerar_markdown(tab, t0, final, manter, n_dup, classe)
    (PASTA / "preprocessamento.md").write_text(md, encoding="utf-8")
    print(f"Relatório: {PASTA / 'preprocessamento.md'}")
    print(f"Tabela longa: {PASTA / 'preprocessamento_ajustes.csv'}")


if __name__ == "__main__":
    main()
