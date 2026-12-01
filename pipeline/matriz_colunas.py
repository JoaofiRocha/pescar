# -*- coding: utf-8 -*-
"""
Matriz de presença de colunas (DECISOES.md 7.2.24).

Para cada arquivo de inscritos, mostra o estado de cada coluna do modelo:
  Presente        a coluna existe e tem dados
  Existe, vazia   a coluna existe, mas ninguém da unidade respondeu (pergunta não feita)
  Ausente         a coluna não existe no arquivo

Também agrupa os arquivos por "formulário" (conjunto de colunas igual).

Uso (terminal, na raiz do projeto):
    python -m pipeline.matriz_colunas                       # lê dados/brutos/
    python -m pipeline.matriz_colunas --pasta "minha/pasta" # outra pasta com .xlsx
    python -m pipeline.matriz_colunas --sem-graficos        # só o resumo no terminal

No Colab:
    from pipeline.matriz_colunas import gerar_matriz, mostrar
    matriz = gerar_matriz("dados/brutos")
    mostrar(matriz)          # gráfico interativo (Plotly) dentro do notebook

Saídas (pasta relatorio/):
    matriz_presenca_colunas.csv   a matriz completa
    presenca_colunas.png          imagem estática (para o relatório)
    presenca_colunas.html         gráfico interativo com detalhes ao passar o mouse
"""
import argparse
from pathlib import Path

import pandas as pd

from . import config as C
from .ingestao import COLUNAS_MODELO, corrigir_nome_zip, identificar_sede, processar_arquivo

PRESENTE, VAZIA, AUSENTE = "Presente", "Existe, vazia", "Ausente"
NIVEL = {AUSENTE: 0, VAZIA: 1, PRESENTE: 2}
CORES = {AUSENTE: "#e8e7e3", VAZIA: "#86b6ef", PRESENTE: "#2a78d6"}
LEGENDA = {
    PRESENTE: "Coluna presente com dados",
    VAZIA: "Coluna existe, mas vazia (pergunta não feita)",
    AUSENTE: "Coluna ausente no arquivo",
}
PASTA_SAIDA = C.RAIZ / "relatorio"


# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
def estado_coluna(df: pd.DataFrame, col: str) -> str:
    if (df[col] == C.SEM_COLUNA).all():
        return AUSENTE
    respondentes = df[df["respondeu_socioeconomico"].eq("Sim")]
    base = respondentes if (col in C.COLUNAS_SOCIOECONOMICAS and len(respondentes)) else df
    if not base[col].isna().all():
        return PRESENTE
    # Pergunta dependente vazia porque ninguém se enquadrou (ex.: tipo_deficiencia
    # quando ninguém declarou deficiência) não é "pergunta não feita".
    if col in C.DEPENDENTES:
        mae, valor = C.DEPENDENTES[col]
        if (df[mae] == valor).all():
            return PRESENTE
    return VAZIA


def gerar_matriz(pasta=None) -> pd.DataFrame:
    """Uma linha por arquivo, uma coluna por coluna do modelo, mais 'formulario'."""
    pasta = Path(pasta) if pasta else C.PASTA_BRUTOS
    linhas, log = [], []
    for p in sorted(pasta.glob("*.xls*")):
        if p.name.startswith("~$") or identificar_sede(p.name) is None:
            continue
        df = processar_arquivo(p, log)
        reg = {"arquivo": corrigir_nome_zip(p.stem), "sede_id": df["sede_id"].iat[0],
               "ano": int(df["ano"].iat[0]), "linhas": len(df)}
        reg.update({c: estado_coluna(df, c) for c in COLUNAS_MODELO})
        linhas.append(reg)
    if not linhas:
        raise FileNotFoundError(f"nenhum arquivo .xlsx com ano no nome em {pasta}")

    m = pd.DataFrame(linhas)
    # Formulário: grupos de arquivos com o mesmo conjunto de colunas
    assinatura = m[COLUNAS_MODELO].apply(tuple, axis=1)
    ordem = assinatura.value_counts().index
    m.insert(4, "formulario", assinatura.map({s: f"F{i}" for i, s in enumerate(ordem, 1)}))
    return m




def classificar_colunas(m: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por coluna do modelo, com colunasQuantidade = Maioria / Minoria."""
    n = len(m)
    presente = (m[COLUNAS_MODELO] == PRESENTE).sum()
    tab = pd.DataFrame({
        "coluna": COLUNAS_MODELO,
        "arquivos_com_dados": presente.values,
        "arquivos_existe_vazia": (m[COLUNAS_MODELO] == VAZIA).sum().values,
        "arquivos_ausente": (m[COLUNAS_MODELO] == AUSENTE).sum().values,
    })
    tab["pct_arquivos_com_dados"] = (tab["arquivos_com_dados"] / n * 100).round(1)
    tab["colunasQuantidade"] = tab["coluna"].map(C.classe_coluna)   # divisão fixa (DECISOES.md 7.2.45)
    return tab.sort_values(["colunasQuantidade", "arquivos_com_dados"], ascending=[True, False],
                           kind="stable").reset_index(drop=True)


def ordenar(m: pd.DataFrame):
    """Colunas da mais para a menos presente; arquivos agrupados por formulário."""
    niveis = m[COLUNAS_MODELO].replace(NIVEL).astype(int)
    # Maioria primeiro, Minoria depois (divisão fixa); dentro de cada grupo, da mais à menos presente
    ordem = pd.DataFrame({"classe": [C.classe_coluna(c) for c in COLUNAS_MODELO], "soma": niveis.sum().values},
                         index=COLUNAS_MODELO)
    colunas = ordem.sort_values(["classe", "soma"], ascending=[True, False], kind="stable").index.tolist()
    chave = niveis[colunas].astype(str).agg("".join, axis=1)
    m = m.assign(_k=chave).sort_values(["_k", "ano", "arquivo"], ascending=[False, True, True]).drop(columns="_k")
    return m, colunas


def resumo(m: pd.DataFrame) -> str:
    estados = [PRESENTE, VAZIA, AUSENTE]
    tab = pd.DataFrame({e: (m[COLUNAS_MODELO] == e).sum() for e in estados})
    tab["% arquivos com dados"] = (tab[PRESENTE] / len(m) * 100).round().astype(int)
    tab = tab.sort_values(PRESENTE, ascending=False)

    linhas = [f"{len(m)} arquivos, {m['linhas'].sum()} linhas\n", tab.to_string(), ""]
    for f, g in m.groupby("formulario"):
        aus = [c for c in COLUNAS_MODELO if g[c].iat[0] == AUSENTE]
        vaz = [c for c in COLUNAS_MODELO if g[c].iat[0] == VAZIA]
        linhas.append(f"{f}: {len(g)} arquivos ({g['linhas'].sum()} linhas), anos {sorted(int(x) for x in g['ano'].unique())}")
        linhas.append(f"    ausentes: {', '.join(aus) or '—'}")
        linhas.append(f"    existem vazias: {', '.join(vaz) or '—'}")
        linhas.append(f"    arquivos: {', '.join(g['arquivo'])}")
    return "\n".join(linhas)


# ---------------------------------------------------------------------------
# Gráficos
# ---------------------------------------------------------------------------
def grafico_png(m: pd.DataFrame, caminho: Path) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    m, colunas = ordenar(m)
    z = m[colunas].replace(NIVEL).astype(int).values
    altura = max(6, 0.27 * len(m) + 4)
    fig, ax = plt.subplots(figsize=(13, altura), facecolor="#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    ax.imshow(z, cmap=ListedColormap([CORES[AUSENTE], CORES[VAZIA], CORES[PRESENTE]]),
              vmin=0, vmax=2, aspect="auto", interpolation="none")
    ax.set_xticks(range(len(colunas)))
    ax.set_xticklabels(colunas, fontsize=8.5, color="#52514e")
    ax.set_yticks(range(len(m)))
    ax.set_yticklabels([f"{a}  [{f}]" for a, f in zip(m["arquivo"], m["formulario"])], fontsize=8, color="#52514e")
    ax.set_xticks(np.arange(-.5, len(colunas)), minor=True)
    ax.set_yticks(np.arange(-.5, len(m)), minor=True)
    ax.grid(which="minor", color="#fcfcfb", linewidth=1.5)
    ax.tick_params(which="both", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.xaxis.tick_top()
    plt.setp(ax.get_xticklabels(), rotation=60, ha="left")
    # Corte Maioria | Minoria
    classe = classificar_colunas(m).set_index("coluna")["colunasQuantidade"]
    n_maioria = int((classe.reindex(colunas) == "Maioria").sum())
    if 0 < n_maioria < len(colunas):
        ax.axvline(n_maioria - 0.5, color="#0b0b0b", linewidth=2)
        ax.text(n_maioria - 0.7, len(m) - 0.5 + 0.9, "◀ Maioria", ha="right", va="top", fontsize=10, color="#0b0b0b")
        ax.text(n_maioria - 0.3, len(m) - 0.5 + 0.9, "Minoria ▶", ha="left", va="top", fontsize=10, color="#0b0b0b")
    ax.legend(handles=[Patch(color=CORES[e], label=LEGENDA[e]) for e in (PRESENTE, VAZIA, AUSENTE)],
              loc="upper center", bbox_to_anchor=(0.5, -0.035), ncol=3, frameon=False, fontsize=9.5)
    fig.text(0.02, 0.99, f"Presença das colunas do modelo nos {len(m)} arquivos de inscritos",
             fontsize=14, color="#0b0b0b", ha="left", va="top")
    fig.text(0.02, 0.99 - 0.35 / altura, "Linhas = arquivos (unidade + ano) [formulário]; "
             "colunas ordenadas da mais à menos presente", fontsize=10, color="#52514e", ha="left", va="top")
    plt.tight_layout(rect=(0, 0, 1, 1 - 1.0 / altura))
    caminho.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(caminho, dpi=150, facecolor="#fcfcfb")
    plt.close(fig)
    return caminho


def figura_plotly(m: pd.DataFrame):
    """Heatmap interativo: passe o mouse para ver arquivo, coluna, estado, formulário e nº de linhas."""
    import plotly.graph_objects as go

    m, colunas = ordenar(m)
    z = m[colunas].replace(NIVEL).astype(int).values
    texto = [[f"<b>{arq}</b><br>coluna: {col}<br>estado: {m.iloc[i][col]}"
              f"<br>formulário: {m.iloc[i]['formulario']} · {m.iloc[i]['linhas']} linhas"
              for col in colunas] for i, arq in enumerate(m["arquivo"])]
    escala = [[0.0, CORES[AUSENTE]], [0.333, CORES[AUSENTE]],
              [0.333, CORES[VAZIA]], [0.666, CORES[VAZIA]],
              [0.666, CORES[PRESENTE]], [1.0, CORES[PRESENTE]]]
    fig = go.Figure(go.Heatmap(
        z=z, x=colunas, y=[f"{a} [{f}]" for a, f in zip(m["arquivo"], m["formulario"])],
        zmin=0, zmax=2, colorscale=escala, xgap=2, ygap=2,
        hovertext=texto, hoverinfo="text",
        colorbar=dict(tickvals=[0.33, 1, 1.67], ticktext=[LEGENDA[AUSENTE], LEGENDA[VAZIA], LEGENDA[PRESENTE]],
                      thickness=12, len=0.4, y=0.98, yanchor="top"),
    ))
    fig.update_layout(
        title=dict(text=f"Presença das colunas do modelo nos {len(m)} arquivos de inscritos", x=0.01),
        height=max(500, 22 * len(m) + 250), width=1300,
        plot_bgcolor="#fcfcfb", paper_bgcolor="#fcfcfb", font=dict(size=11, color="#52514e"),
        xaxis=dict(side="top", tickangle=-60), yaxis=dict(autorange="reversed"),
        margin=dict(l=10, r=10, t=200, b=40),
    )
    classe = classificar_colunas(m).set_index("coluna")["colunasQuantidade"]
    n_maioria = int((classe.reindex(colunas) == "Maioria").sum())
    if 0 < n_maioria < len(colunas):
        fig.add_vline(x=n_maioria - 0.5, line_width=2, line_color="#0b0b0b")
        fig.add_annotation(x=n_maioria - 0.5, y=-0.02, yref="paper", text="◀ Maioria   |   Minoria ▶",
                           showarrow=False, yanchor="top", font=dict(size=12, color="#0b0b0b"))
    return fig


def mostrar(m: pd.DataFrame):
    """Exibe o gráfico interativo (Colab/Jupyter)."""
    figura_plotly(m).show()


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Matriz de presença de colunas por arquivo")
    ap.add_argument("--pasta", help="pasta com os .xlsx (padrão: dados/brutos)")
    ap.add_argument("--saida", default=str(PASTA_SAIDA), help="pasta de saída (padrão: relatorio/)")
    ap.add_argument("--sem-graficos", action="store_true", help="só imprime o resumo")
    a = ap.parse_args()

    m = gerar_matriz(a.pasta)
    print(resumo(m))
    saida = Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    m.to_csv(saida / "matriz_presenca_colunas.csv", index=False, encoding=C.CSV_ENCODING)
    print(f"\nCSV: {saida / 'matriz_presenca_colunas.csv'}")
    classes = classificar_colunas(m)
    classes.to_csv(saida / "colunas_quantidade.csv", index=False, encoding=C.CSV_ENCODING)
    print(f"CSV: {saida / 'colunas_quantidade.csv'}")
    for q, g in classes.groupby("colunasQuantidade"):
        print(f"  {q} ({len(g)}): {', '.join(g['coluna'])}")
    if a.sem_graficos:
        return
    print(f"PNG: {grafico_png(m, saida / 'presenca_colunas.png')}")
    try:
        figura_plotly(m).write_html(saida / "presenca_colunas.html", include_plotlyjs="cdn")
        print(f"HTML interativo: {saida / 'presenca_colunas.html'}")
    except ImportError:
        print("HTML interativo não gerado: instale o plotly (pip install plotly)")


if __name__ == "__main__":
    main()
