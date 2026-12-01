# -*- coding: utf-8 -*-
"""
Etapa 1 — Ingestão.

Fluxo:
  1. Arquivos novos chegam em dados/entrada/.
  2. Cada um é classificado pelo nome (sede_id) e pelo conteúdo (hash):
       - sem ano no nome            -> dados/quarentena/            (DECISOES.md 7.2.14)
       - idêntico ao vigente        -> ignorado                     (DECISOES.md 7.2.13)
       - unidade já existente       -> versão antiga vai para backup, nova substitui
       - unidade nova               -> entra em dados/brutos/
  3. A tabela única é sempre reconstruída a partir de dados/brutos/
     (um arquivo vigente por unidade), o que garante a regra de "substituir".
"""
import hashlib
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import config as C

# ---------------------------------------------------------------------------
# Utilidades de texto
# ---------------------------------------------------------------------------
def corrigir_nome_zip(nome: str) -> str:
    """'Cons#U00f3rcio' -> 'Consórcio' (acentos codificados por alguns zips)."""
    nome = re.sub(r"#U([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), nome)
    return unicodedata.normalize("NFC", nome)


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def normalizar_cabecalho(nome) -> str:
    if nome is None or (isinstance(nome, float) and pd.isna(nome)):
        return ""
    s = sem_acento(str(nome)).upper()
    s = re.sub(r"[^A-Z0-9]+", " ", s)
    return s.strip()


def slug(texto: str) -> str:
    s = sem_acento(texto).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def identificar_sede(nome_arquivo: str):
    """'Banrisul 2025.xlsx' -> ('banrisul-2025_id', 'Banrisul', 2025).
    Devolve None quando não há ano no nome (vai para quarentena)."""
    base = corrigir_nome_zip(Path(nome_arquivo).stem)
    base = re.sub(r"\s+", " ", base).strip()
    m = re.search(r"\b(20\d{2})\b", base)
    if not m:
        return None
    sede = base[: m.start()].strip(" -")
    return f"{slug(base)}_id", sede, int(m.group(1))


def hash_arquivo(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()[:16]


def limpar_texto(v):
    """Espaços extras fora, texto vazio vira vazio de verdade, datas em AAAA-MM-DD."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return pd.NA
    if hasattr(v, "strftime"):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    v = re.sub(r"\s+", " ", str(v)).replace("&amp;", "&").strip()
    return v if v else pd.NA


# Índices do modelo
ORIGEM_PARA_DESTINO = {normalizar_cabecalho(o): d for d, origens in C.MODELO for o in origens}
DESCARTAR_NORM = {normalizar_cabecalho(c) for c in C.DESCARTAR}
RE_GENERICA = re.compile(C.PADRAO_COLUNA_GENERICA)
COLUNAS_MODELO = [d for d, _ in C.MODELO]
COLUNAS_ID = ["sede_id", "sede", "ano", "arquivo_origem", "linha_origem"]


# ---------------------------------------------------------------------------
# Leitura de um arquivo
# ---------------------------------------------------------------------------
def ler_planilha(caminho: Path):
    """Primeira aba com dados; cabeçalho = linha que contém 'Codigo do Candidato'."""
    abas = pd.read_excel(caminho, sheet_name=None, header=None, dtype=object)
    for nome_aba, bruto in abas.items():
        if bruto.dropna(how="all").empty:
            continue
        for i in range(min(10, len(bruto))):
            if C.CABECALHO_ANCORA in [normalizar_cabecalho(x) for x in bruto.iloc[i]]:
                return nome_aba, i, bruto
    raise ValueError("nenhuma aba com a coluna 'Codigo do Candidato'")


def processar_arquivo(caminho: Path, log: list) -> pd.DataFrame:
    sede_id, sede, ano = identificar_sede(caminho.name)
    nome_limpo = corrigir_nome_zip(caminho.name)
    _, lin_cab, bruto = ler_planilha(caminho)

    cabecalho = [normalizar_cabecalho(c) for c in bruto.iloc[lin_cab]]
    dados = bruto.iloc[lin_cab + 1:]
    dados = dados[dados.notna().any(axis=1)]

    usadas, genericas = {}, []
    for i, nome in enumerate(cabecalho):
        if not nome:
            if dados.iloc[:, i].notna().any():
                log.append((nome_limpo, "coluna sem cabeçalho com dados", f"coluna {i + 1}", ""))
                genericas.append(i)   # dado sem título também indica deslocamento
            continue
        if nome in ORIGEM_PARA_DESTINO:
            usadas.setdefault(ORIGEM_PARA_DESTINO[nome], []).append(i)
        elif RE_GENERICA.match(nome):
            genericas.append(i)
        elif nome not in DESCARTAR_NORM:
            log.append((nome_limpo, "coluna fora do modelo (ignorada)", str(bruto.iloc[lin_cab, i]).strip(), ""))

    saida = pd.DataFrame(index=dados.index)
    for destino in COLUNAS_MODELO:
        if destino not in usadas:
            saida[destino] = C.SEM_COLUNA
            continue
        col = dados.iloc[:, usadas[destino][0]].map(limpar_texto)
        for i in usadas[destino][1:]:                 # mescla das colunas azuis
            col = col.fillna(dados.iloc[:, i].map(limpar_texto))
        saida[destino] = col

    # Detector: ColunaX (ou coluna sem título) preenchida = linha deslocada (DECISOES.md 7.2.15)
    if genericas:
        transbordo = dados.iloc[:, genericas].map(limpar_texto).notna().any(axis=1)
    else:
        transbordo = pd.Series(False, index=dados.index)
    saida["linha_deslocada"] = transbordo.map({True: "Sim", False: "Não"})
    for idx in saida.index[transbordo]:
        log.append((nome_limpo, "linha deslocada (ColunaX preenchida)", f"linha {idx + 1}",
                    str(saida.at[idx, "codigo_candidato"])))

    saida.insert(0, "linha_origem", saida.index + 1)       # nº da linha no Excel
    saida.insert(0, "arquivo_origem", nome_limpo)
    saida.insert(0, "ano", ano)
    saida.insert(0, "sede", sede)
    saida.insert(0, "sede_id", sede_id)
    return saida.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Manifesto e triagem da pasta de entrada
# ---------------------------------------------------------------------------
COLS_MANIFESTO = ["data_hora", "arquivo", "sede_id", "hash", "linhas", "acao", "detalhe"]


def carregar_manifesto() -> pd.DataFrame:
    if C.ARQ_MANIFESTO.exists():
        return pd.read_csv(C.ARQ_MANIFESTO, dtype=str, encoding=C.CSV_ENCODING)
    return pd.DataFrame(columns=COLS_MANIFESTO)


def vigentes() -> dict:
    """sede_id -> caminho do arquivo vigente em dados/brutos/."""
    out = {}
    for p in sorted(C.PASTA_BRUTOS.glob("*.xls*")):
        info = identificar_sede(p.name)
        if info:
            out[info[0]] = p
    return out


def triar_entrada(registro: list) -> None:
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    atuais = vigentes()
    for p in sorted(C.PASTA_ENTRADA.glob("*.xls*")):
        if p.name.startswith("~$"):
            continue
        nome = corrigir_nome_zip(p.name)
        info = identificar_sede(nome)
        h = hash_arquivo(p)
        if info is None:
            shutil.move(str(p), C.PASTA_QUARENTENA / nome)
            registro.append([agora, nome, "", h, "", "quarentena", "nome sem ano (padrão: 'Unidade AAAA.xlsx')"])
            continue
        sede_id = info[0]
        if sede_id in atuais:
            antigo = atuais[sede_id]
            if hash_arquivo(antigo) == h:
                p.unlink()
                registro.append([agora, nome, sede_id, h, "", "ignorado", "idêntico ao arquivo vigente"])
                continue
            carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
            shutil.move(str(antigo), C.PASTA_BACKUP / f"{carimbo}__{antigo.name}")
            acao, detalhe = "substituido", f"versão anterior em backup/{carimbo}__{antigo.name}"
        else:
            acao, detalhe = "novo", ""
        shutil.move(str(p), C.PASTA_BRUTOS / nome)
        registro.append([agora, nome, sede_id, h, "", acao, detalhe])


def preparar_pastas() -> None:
    for d in [C.PASTA_ENTRADA, C.PASTA_BRUTOS, C.PASTA_BACKUP, C.PASTA_QUARENTENA, C.PASTA_PROCESSADO]:
        d.mkdir(parents=True, exist_ok=True)


def ingerir():
    """Tria a entrada e reconstrói a tabela bruta a partir dos arquivos vigentes.
    Devolve (tabela, log_qualidade, registros_do_manifesto)."""
    preparar_pastas()
    registro, log = [], []
    triar_entrada(registro)

    partes = []
    for sede_id, p in vigentes().items():
        try:
            df = processar_arquivo(p, log)
            partes.append(df)
            for r in registro:
                if r[2] == sede_id and r[5] in ("novo", "substituido"):
                    r[4] = str(len(df))
        except Exception as e:  # arquivo ilegível não derruba o pipeline
            log.append((p.name, "erro de leitura (arquivo ignorado)", str(e), ""))

    tabela = pd.concat(partes, ignore_index=True) if partes else pd.DataFrame(columns=COLUNAS_ID + COLUNAS_MODELO)
    return tabela, log, registro


def remover_vigentes(nomes) -> list:
    """Tira planilhas já enviadas da tabela (DECISOES.md 7.2.73): o arquivo sai de dados/brutos/ e vai para
    dados/backup/ (nada é apagado; para voltar, basta enviá-lo de novo) e a remoção entra no manifesto.
    Depois disso é preciso rodar o pipeline, que reconstrói a tabela só com os arquivos que ficaram."""
    preparar_pastas()
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S")
    registro = []
    for nome in nomes:
        p = C.PASTA_BRUTOS / Path(nome).name          # só o nome: nunca sai de dados/brutos/
        if not p.is_file():
            continue
        info = identificar_sede(p.name)
        destino = C.PASTA_BACKUP / f"{carimbo}__removido__{p.name}"
        h = hash_arquivo(p)
        shutil.move(str(p), destino)
        registro.append([agora, p.name, info[0] if info else "", h, "", "removido", f"arquivo em backup/{destino.name}"])
    if registro:
        manifesto = carregar_manifesto()
        manifesto = pd.concat([manifesto, pd.DataFrame(registro, columns=COLS_MANIFESTO)], ignore_index=True)
        manifesto.to_csv(C.ARQ_MANIFESTO, index=False, encoding=C.CSV_ENCODING)
    return [r[1] for r in registro]
