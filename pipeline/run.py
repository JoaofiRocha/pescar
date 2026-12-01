# -*- coding: utf-8 -*-
"""
Executa o pré-processamento completo.

Uso:
    python -m pipeline.run

Coloque arquivos novos (ou versões atualizadas) em dados/entrada/ e rode.
Saídas em dados/processado/: inscritos.csv, manifesto.csv, log_qualidade.csv
"""
from datetime import datetime

import pandas as pd

from . import config as C
from .faltantes import rotular_faltantes
from .ingestao import COLS_MANIFESTO, carregar_manifesto, ingerir
from .padronizacao import padronizar
from .outliers import tratar_outliers, resumo_ajustes
from .consistencia import colunas_quantidade_por_linha, remover_duplicadas
from .ingestao import COLUNAS_MODELO
from .metricas import calcular_metricas
from .territorio import adicionar_bairro_poa


def executar(verbose: bool = True) -> pd.DataFrame:
    tabela, log, registro = ingerir()

    # Etapa 2 — faltantes
    tabela = rotular_faltantes(tabela)

    # Etapa 3 — padronização
    tabela = padronizar(tabela)

    # Etapa 4 — outliers
    tabela = tratar_outliers(tabela)

    # Etapa 5 — duplicadas (linhas deslocadas: mantidas e marcadas, DECISOES.md 7.2.33)
    tabela, n_dup = remover_duplicadas(tabela)
    tabela, classe_colunas = colunas_quantidade_por_linha(tabela, COLUNAS_MODELO)
    classe_colunas.rename("colunasQuantidade").rename_axis("coluna").to_csv(
        C.PASTA_PROCESSADO / "colunas_quantidade.csv", encoding=C.CSV_ENCODING)

    # Etapa 6 — novas métricas
    tabela = calcular_metricas(tabela, log)
    tabela = adicionar_bairro_poa(tabela, log)   # DECISOES.md 7.2.54

    # Persistência
    tabela.to_csv(C.ARQ_INSCRITOS, index=False, encoding=C.CSV_ENCODING)

    manifesto = carregar_manifesto()
    if registro:
        manifesto = pd.concat([manifesto, pd.DataFrame(registro, columns=COLS_MANIFESTO)], ignore_index=True)
    manifesto.to_csv(C.ARQ_MANIFESTO, index=False, encoding=C.CSV_ENCODING)

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    pd.DataFrame([(agora, *l) for l in log],
                 columns=["data_hora", "arquivo", "ocorrencia", "detalhe", "codigo_candidato"]
                 ).to_csv(C.ARQ_LOG_QUALIDADE, index=False, encoding=C.CSV_ENCODING)

    if verbose:
        print(f"Tabela: {len(tabela)} linhas, {tabela['sede_id'].nunique()} unidades -> {C.ARQ_INSCRITOS}")
        if registro:
            print("\nArquivos triados nesta execução:")
            for r in registro:
                print(f"  [{r[5]}] {r[1]} {('— ' + r[6]) if r[6] else ''}")
        print(f"Duplicadas excluídas: {n_dup}")
        print("colunasQuantidade:", tabela.drop_duplicates('sede_id')['colunasQuantidade'].value_counts().to_dict(), "unidades")
        aj = resumo_ajustes(tabela)
        if len(aj):
            print(f"\nAjustes de outliers (linhas afetadas):")
            for txt, n in aj.items():
                print(f"  - {txt}: {n}")
        if log:
            print(f"\nOcorrências de qualidade: {len(log)} (detalhes em {C.ARQ_LOG_QUALIDADE.name})")
            for oc, n in pd.Series([l[1] for l in log]).value_counts().items():
                print(f"  - {oc}: {n}")
    return tabela


if __name__ == "__main__":
    executar()
