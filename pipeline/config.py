# -*- coding: utf-8 -*-
"""
Configuração do pré-processamento dos inscritos do Projeto Pescar.

Tudo o que é "decisão" (quais colunas entram, quais saem, rótulos de faltantes,
pastas) fica aqui, separado do código, para poder ser revisado e alterado sem
mexer na lógica. Cada bloco cita o item do DECISOES.md (documento de decisões) que o originou.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Pastas (relativas à raiz do projeto)
# ---------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "dados"
PASTA_ENTRADA = PASTA_DADOS / "entrada"        # onde chegam arquivos novos
PASTA_BRUTOS = PASTA_DADOS / "brutos"          # versão vigente de cada unidade
PASTA_BACKUP = PASTA_DADOS / "backup"          # versões substituídas (DECISOES.md 7.2.13)
PASTA_QUARENTENA = PASTA_DADOS / "quarentena"  # arquivos sem ano no nome (DECISOES.md 7.2.14)
PASTA_PROCESSADO = PASTA_DADOS / "processado"

ARQ_INSCRITOS = PASTA_PROCESSADO / "inscritos.csv"       # tabela única persistida (DECISOES.md 7.2.12)
ARQ_MANIFESTO = PASTA_PROCESSADO / "manifesto.csv"       # histórico de arquivos processados
ARQ_LOG_QUALIDADE = PASTA_PROCESSADO / "log_qualidade.csv"

CSV_ENCODING = "utf-8-sig"   # acentos corretos no Excel (DECISOES.md 3.4)

# ---------------------------------------------------------------------------
# Modelo de colunas (DECISOES.md 5.1, 5.3, 5.4) — ordem final e cabeçalhos de origem.
# Cabeçalhos são comparados normalizados (sem acento/pontuação, maiúsculas).
# Mais de um cabeçalho na lista = colunas azuis, mescladas numa só.
# ---------------------------------------------------------------------------
MODELO = [
    ("codigo_candidato",             ["Codigo do Candidato"]),
    ("respondeu_socioeconomico",     ["Respondeu socioeconômico"]),
    ("data_nascimento",              ["Data Nascimento"]),
    ("idade",                        ["Idade"]),
    ("idade_declarada",              ["QUAL SUA IDADE (INFORMAR APENAS NÚMEROS)"]),   # DECISOES.md 7.2.49
    ("sexo",                         ["Sexo"]),
    ("tem_deficiencia",              ["Tem Deficiencia"]),
    ("tipo_deficiencia",             ["Tipo Deficiencia"]),
    ("raca",                         ["Raça"]),
    ("como_conheceu",                ["Como você conheceu a Unidade Projeto Pescar para a qual está se inscrevendo?"]),
    ("bairro",                       ["Bairro"]),
    ("cidade",                       ["Cidade"]),
    ("uf",                           ["Unidade Federativa"]),
    ("pessoas_moram",                ["QUANTAS PESSOAS MORAM COM VOCÊ? (INFORMAR APENAS NÚMEROS)"]),
    ("criancas_0_3",                 ["QUANTAS SÃO CRIANÇAS DE 0 A 3 ANOS? (INFORMAR APENAS NÚMEROS)"]),
    ("criancas_4_12",                ["QUANTAS CRIANÇAS DE 4 A 12 ANOS? (INFORMAR APENAS NÚMEROS)"]),
    ("adolescentes_13_18",           ["QUANTOS ADOLESCENTES DE 13 A 18 ANOS? (INFORMAR APENAS NÚMEROS)"]),
    ("idosos_65_mais",               ["QUANTOS IDOSOS ACIMA DE 65 ANOS (INFORMAR APENAS NÚMEROS)"]),
    ("pessoas_deficiencia_casa",     ["QUANTIDADE DE PESSOAS DEFICIENTES QUE MORAM COM VOCÊ? (INFORMAR APENAS NÚMEROS)"]),
    ("pessoas_trabalham",            ["QUANTAS PESSOAS TRABALHAM NA SUA CASA OU POSSUEM RENDA? (INFORMAR APENAS NÚMEROS)",
                                      "QUANTAS PESSOAS TRABALHAM? (INFORMAR APENAS NÚMEROS)"]),
    ("grau_parentesco_responsavel",  ["GRAU DE PARENTESCO COM SEU REPRESENTANTE LEGAL (PAI, MÃE, TIA, AVÔ...)"]),
    ("renda_familiar",               ["RENDA FAMILIAR MENSAL: É A SOMA DO SALÁRIO DE TODOS OS MORADORES DA CASA, POR MÊS (INFORMAR APENAS O"]),
    ("programa_transferencia_renda", ["SUA FAMÍLIA FAZ PARTE DE ALGUM PROGRAMA DE TRANSFERÊNCIA DE RENDA? EX.: BOLSA FAMÍLIA"]),
    ("moradia_construcao",           ["SITUAÇÃO DA MORADIA: TIPO DE CONSTRUÇÃO"]),
    ("moradia_tipo",                 ["QUAL O TIPO DE SUA MORADIA?", "A MORADIA É?"]),
    ("estuda_atualmente",            ["VIDA ESCOLAR: VOCÊ ESTUDA ATUALMENTE?"]),
    ("escolaridade",                 ["ATÉ QUE ANO VOCÊ ESTUDOU OU ESTÁ ESTUDANDO?"]),
    ("tipo_escola",                  ["SUA ESCOLA É?"]),
    ("nome_escola",                  ["QUAL O NOME DA SUA ESCOLA?"]),          # DECISOES.md 7.2.46 (verde)
    ("horario_aulas",                ["HORÁRIO DAS AULAS:"]),
    ("curso_profissionalizante",     ["JÁ FEZ ALGUM CURSO PROFISSIONALIZANTE?"]),
    ("trabalhou_carteira_estagio",   ["JÁ TRABALHOU COM CARTEIRA ASSINADA OU ESTÁGIO?"]),
    ("trabalho_informal",            ["JÁ TEVE ALGUM TRABALHO INFORMAL? (SEM REGISTRO NA CARTEIRA DE TRABALHO)"]),
    ("jovem_aprendiz",               ["JÁ FOI JOVEM APRENDIZ?"]),
    ("interesse_cursos_curtos",      ["VOCÊ GOSTARIA DE FAZER OUTROS CURSOS VOLTADOS À PROFISSIONALIZAÇÃO, PORÉM COM MENOR CARGA HORÁRIA E"]),
    ("participou_outra_unidade",     ["VOCÊ JÁ PARTICIPOU EM OUTRA UNIDADE DO PROJETO PESCAR?"]),
]

# Vermelhas + decididas na conversa (DECISOES.md 5.2, 5.4)
DESCARTAR = [
    "Descricao Deficiencia",
    "Deixe um telefone para recados",
    "Telefone",
    "POSSUI CADASTRO ÚNICO/CADÚNICO PARA PROGRAMAS SOCIAIS",
    "POSSUI CARTEIRA PROFISSIONAL - CTPS?",
]
# ColunaX / Column NN: descartadas, mas usadas como detector de linha deslocada (DECISOES.md 7.2.15)
PADRAO_COLUNA_GENERICA = r"^(COLUNA|COLUMN)\s*\d+$"

# Cabeçalho que identifica a linha de títulos dentro do arquivo
CABECALHO_ANCORA = "CODIGO DO CANDIDATO"

# ---------------------------------------------------------------------------
# Faltantes (DECISOES.md 7.2.3, 7.2.4 e Etapa 2)
# ---------------------------------------------------------------------------
SEM_COLUNA = "-"                                   # a unidade não tem a coluna
NAO_RESPONDEU = "Não respondeu socioeconômico"     # vazio de quem não respondeu o questionário
NAO_SE_APLICA = "Não se aplica"                    # pergunta não vale para a pessoa
NAO_INFORMADO = "Não informado"                    # deveria ter respondido e deixou em branco

# Colunas numéricas: faltante fica com a célula vazia (lida como NaN pelo pandas)
COLUNAS_NUMERICAS = [
    "idade", "idade_declarada", "pessoas_moram", "criancas_0_3", "criancas_4_12", "adolescentes_13_18",
    "idosos_65_mais", "pessoas_deficiencia_casa", "pessoas_trabalham", "renda_familiar",
]
COLUNAS_DATA = ["data_nascimento"]

# Perguntas do questionário socioeconômico (vazias para 100% de quem respondeu "Não")
COLUNAS_SOCIOECONOMICAS = [
    "idade_declarada", "como_conheceu", "pessoas_moram", "criancas_0_3", "criancas_4_12", "adolescentes_13_18",
    "idosos_65_mais", "pessoas_deficiencia_casa", "pessoas_trabalham", "grau_parentesco_responsavel",
    "renda_familiar", "programa_transferencia_renda", "moradia_construcao", "moradia_tipo",
    "estuda_atualmente", "escolaridade", "tipo_escola", "nome_escola", "horario_aulas", "curso_profissionalizante",
    "trabalhou_carteira_estagio", "trabalho_informal", "jovem_aprendiz", "interesse_cursos_curtos",
    "participou_outra_unidade",
]

# Pergunta dependente -> (pergunta-mãe, resposta da mãe que torna a dependente "Não se aplica")
DEPENDENTES = {
    "tipo_deficiencia": ("tem_deficiencia", "Não"),
}

# ---------------------------------------------------------------------------
# Etapa 6 — novas métricas (DECISOES.md 7.2.38 a 7.2.41)
# ---------------------------------------------------------------------------
# Salário mínimo nacional por ano (Decreto 12.342/2024 -> 2025; Decreto 12.797/2025 -> 2026).
# Para um ano novo, acrescente aqui; se faltar, usa o último ano conhecido (com aviso no log).
SALARIO_MINIMO = {2025: 1518.00, 2026: 1621.00}

# Linha de extrema pobreza do Bolsa Família (Lei 14.601/2023, art. 5º, II)
LINHA_EXTREMA_POBREZA = 218.00

FAIXAS_ETARIAS = [(None, 15, "Até 15"), (16, 17, "16–17"), (18, 19, "18–19"), (20, 24, "20–24"), (25, None, "25 ou mais")]

# ---------------------------------------------------------------------------
# Maioria / Minoria — divisão FIXA definida por Ricardo (DECISOES.md 7.2.26, 7.2.45)
# Corte na coluna criancas_0_3 da matriz de presença: dela em diante = Minoria.
# Coluna do MODELO que não estiver nesta lista = Maioria.
# ---------------------------------------------------------------------------
COLUNAS_MINORIA = [
    "criancas_0_3", "criancas_4_12", "adolescentes_13_18", "idosos_65_mais", "pessoas_deficiencia_casa",
    "grau_parentesco_responsavel", "programa_transferencia_renda", "moradia_construcao", "tipo_escola",
    "trabalho_informal", "participou_outra_unidade",
]


def classe_coluna(col: str) -> str:
    return "Minoria" if col in COLUNAS_MINORIA else "Maioria"

# Idade declarada aceita se estiver a até 2 anos do cálculo pela data de nascimento (DECISOES.md 7.2.49)
IDADE_DECLARADA_TOLERANCIA = 2
