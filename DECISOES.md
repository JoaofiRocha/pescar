# Projeto Pescar — Documento de decisões do pré-processamento

Registro das decisões tomadas por Ricardo, com os motivos que ele mesmo deu. A primeira parte resume **o que foi decidido em cada etapa**; a segunda é o **histórico completo**, na ordem em que as decisões foram tomadas (os números entre colchetes, como [7.2.13], apontam para o item do histórico).

Última atualização: 15/10/2026 · Números de referência: 53 arquivos, 12.782 linhas lidas, **12.773 inscritos** e **67 colunas** na tabela final.

## Contexto

A Fundação Projeto Pescar ajuda jovens, principalmente de periferia, a conseguirem formação técnica num curso mediado por uma empresa: a empresa acolhe a Fundação dentro dela com uma unidade, capacita os jovens e depois os contrata integralmente. Os dados são as planilhas de inscritos de cada unidade, uma por unidade e ano (2025 e 2026), com colunas diferentes entre si.

---

# Parte A — Resumo por etapa

## Etapa 0 — Consolidação inicial (01/10)
- Apps Script dentro do Google Sheets importou os .xls da pasta do Drive, uma aba por arquivo [1.1–1.4], e consolidou os cabeçalhos para comparação [2.1–2.2].
- Classificação das colunas por cor: **verde** = usar, **vermelho** = retirar, **azul** = mesma métrica com nomes diferentes, mesclar [2.3]. Lista completa na seção H5.
- Mesclas: "Quantas pessoas trabalham na sua casa ou possuem renda?" + "Quantas pessoas trabalham?" → `pessoas_trabalham`; "A moradia é?" + "Qual o tipo de sua moradia?" → `moradia_tipo` [5.3].
- "QUAL SUA IDADE" mudou de vermelho para **verde**: entra como `idade_declarada` [7.2.49].
- "QUAL O NOME DA SUA ESCOLA?" mudou de vermelho para **verde**: entra como `nome_escola` [7.2.46].
- Mantidas sem cor: código do candidato, respondeu socioeconômico ("bem importante"), data de nascimento; retiradas: CadÚnico e CTPS [5.4].
- Identificação da unidade em 3 colunas: `sede_id` (ex.: `banrisul-2025_id`), `sede`, `ano` [4.1–4.2].
- O consolidado vai para **CSV** [7.2.12], com acentos corretos (UTF-8 com BOM) e nomes de colunas sem acento [3.4].

## Etapa 1 — Ingestão automática
- O programa Python lê os arquivos originais direto de uma pasta, **sem Apps Script**, aceita arquivos novos e mantém **uma única tabela persistida** [7.2.8, 7.2.11].
- **Unidade reenviada:** a versão nova **substitui** a antiga; arquivo idêntico é ignorado; a versão anterior vai para backup e o manifesto registra o histórico [7.2.13].
- **Quarentena** para arquivo sem ano no nome [7.2.14].
- **ColunaX descartadas**, mas usadas como detector de linha deslocada [7.2.15].
- Levantamento das colunas presentes em cada arquivo e script para visualizar essa matriz [7.2.24, 7.2.25].
- **`colunasQuantidade`**: divisão **fixa** definida por Ricardo sobre a matriz de presença — as 11 colunas de `criancas_0_3` em diante são **Minoria** (listadas em `config.COLUNAS_MINORIA`), as 23 demais são **Maioria**; cada linha recebe "Minoria" se a sua unidade tem dados nas colunas da Minoria (9 unidades) e "Maioria" caso contrário (44 unidades) [7.2.26, 7.2.35, 7.2.45].

## Etapa 2 — Dados faltantes
- Colunas de texto: `-` = a unidade não tem a coluna [7.2.4]; `Não respondeu socioeconômico`; `Não se aplica` (ex.: tipo de deficiência de quem não tem deficiência); `Não informado` [7.2.3, 7.2.16].
- **Coluna 100% vazia numa unidade = `-`** (pergunta não feita), ex.: `jovem_aprendiz` em 12 unidades de 2025 [7.2.22].
- Colunas numéricas: o faltante **fica vazio (NaN)**, não vira 0 — o 0 já é resposta válida nessas colunas [7.2.17–7.2.19].
- Composição familiar: **não imputar 0** em perguntas deixadas em branco; quem respondeu 0 continua com 0 [7.2.21].

## Etapa 3 — Padronização
- Aprovada como proposta [7.2.23]: tipos de deficiência unificados (Física, Visual, Auditiva, Intelectual); parentesco agrupado; perguntas "Se sim, …" separadas em Sim/Não + coluna `_detalhe`; `como_conheceu` em 11 colunas Sim/Não; "Outro (especificar)" → Outro; UF inválida corrigida pela cidade; grafias de cidade e bairro unificadas.
- `interesse_cursos_curtos` classificado em Sim / Não / Talvez / Outro, com o texto original em `_texto`; o **"Outro" continua "Outro"** [7.2.34].

## Etapa 4 — Outliers (valor inválido vira vazio; nada é inventado; tudo registrado na coluna `ajustes`)
- `renda_familiar`: formato brasileiro "3.000" → 3000; **0 a 99 → vazio**; **≥ R$ 30 mil → vazio**. A renda 0 deixou de ser mantida e também vira vazio: toda renda vazia de quem respondeu é "Não informado" [7.2.27, 7.2.53].
- `pessoas_moram`: 0 mantido (mora sozinho); **mais de 15 → vazio** [7.2.28].
- `pessoas_trabalham` maior que a casa (pessoas_moram + o jovem) → vazio, mantendo a renda; quando os valores estavam **trocados** entre as duas colunas, **os dois viram vazio** (opção B2) [7.2.31, 7.2.32].
- Composição familiar maior que a casa → vazio (a pessoa digitou idades, ex.: idosos = 70) [7.2.29, 7.2.37].
- `idade_inscricao` = **idade declarada pelo jovem no questionário** (coluna `idade_declarada`, antes vermelha); quem não respondeu o socioeconômico, tem idade declarada incoerente (> 2 anos de diferença) ou linha deslocada fica com o cálculo ano da inscrição − ano de nascimento; origem em `idade_inscricao_origem` [7.2.30, 7.2.47–7.2.49].

## Etapa 5 — Linhas deslocadas e duplicadas
- **15 linhas deslocadas mantidas** com `linha_deslocada = Sim`: contam nos totais, mas ficam fora das análises do questionário (opção A) [7.2.33].
- **Duplicadas** (uma linha por tipo de deficiência): **linhas repetidas excluídas** [7.2.36].

## Etapa 6 — Novas métricas
- `faixa_etaria`: Até 15 · 16–17 · 18–19 · 20–24 · 25 ou mais [7.2.38].
- `renda_per_capita` = renda ÷ (pessoas_moram + 1) — o jovem não está em "pessoas que moram" [7.2.39].
- `faixa_renda_per_capita`: Até R$ 218 (extrema pobreza — Lei 14.601/2023, art. 5º, II) · Até ½ SM (baixa renda — Decreto 11.016/2022, art. 5º, II) · ½ a 1 SM · Acima de 1 SM [7.2.40].
- `faixa_renda`: renda familiar em salários mínimos (Até 1 · 1–2 · 2–3 · 3–5 · Acima de 5; renda vazia = Não informado) usando **um único SM, o mais recente (R$ 1.621)** [7.2.41, 7.2.43].

## Etapa 7 — Dashboard
- Abas: 0 Visão geral/Unidades · 1 Perfil · 2 Renda e moradia · 3 Escolaridade · 4 Experiência · 5 Território, com filtros globais [7.2.50].
- Visualizações e justificativas na aba "Perguntas e visualizações" do relatório, **aprovadas**; composição familiar em barras horizontais empilhadas [7.2.51, 7.2.52].
- Protótipo em Streamlit (`app.py`) lendo a tabela do pipeline, com envio de novos arquivos pela barra lateral [7.2.52].
- Aba Território: mapa de símbolos por município + coroplético de bairros de Porto Alegre; malhas salvas no repositório (`dados/geo/`); bairro que não casa com a malha oficial = "Não identificado"; bairro com menos de 10 inscritos fica em cinza; sem ranking extra; clique-para-filtrar fica para depois [7.2.54]; depois incluído: clicar numa cidade do mapa liga/desliga a cidade no filtro global da barra lateral [7.2.55].

## Para a Fase 2 / em aberto
- Pedir à Fundação a **data de inscrição** de cada candidato, para a idade exata dos 2.373 que ficaram com idade calculada [7.2.49].
- Unificação de grafias de `nome_escola` (4.876 grafias distintas) — proposta, ainda não decidida [7.2.46].
- Enriquecimento com o cadastro de unidades (aba N-2171): cidade da unidade e `mora_na_cidade_da_unidade` [7.2.42].
- Ambiente do dashboard: protótipo feito em Streamlit (recomendação); escolha final entre Streamlit e Dash a confirmar. Etapa 8 (documentação final) em andamento.

---

# Parte B — Histórico completo

### H1. Importação dos arquivos para o Google Sheets

| # | Solicitação / decisão | Motivo |
|---|---|---|
| 1.1 | Criar um Apps Script que leia uma pasta do Google Drive e crie **uma página (aba) por arquivo .xls** encontrado. | "Tenho vários" arquivos. |
| 1.2 | O Apps Script fica **dentro do Google Sheets**. | *(sem motivo informado)* |
| 1.3 | Pasta de origem no Drive: `1Gc2DHYcIXwrzpcwJTQSflnOyPECpnKeR` (53 arquivos). | — |
| 1.4 | Investigar por que alguns arquivos foram importados vazios, já que ao abri-los manualmente havia conteúdo. | — |

### H2. Comparação dos cabeçalhos

| # | Solicitação / decisão | Motivo |
|---|---|---|
| 2.1 | Script que leia cada aba e pegue **apenas a primeira linha**, de A1 até a última coluna definida pela própria aba, sem precisar informar quantas colunas há. | "Não sei se todos têm as mesmas colunas." "Assim conseguimos comparar os headers." |
| 2.2 | Consolidar tudo numa planilha: **primeira coluna = nome da planilha**, e na mesma linha, nas colunas seguintes, o cabeçalho. | "Para facilitar" e "para identificarmos". |
| 2.3 | Classificar as colunas por cor no arquivo de cabeçalhos: **verde** = usar; **vermelho** = retirar; **azul** = mesma métrica com nomes de coluna diferentes, consolidar em uma só. | Definir o que entra, o que sai e o que é duplicado. |
| 2.4 | Ser consultado nas decisões sobre as colunas. | — |

### H3. Consolidação dos dados

| # | Solicitação / decisão | Motivo |
|---|---|---|
| 3.1 | Script que percorra todas as abas seguindo um **modelo de cabeçalho com ordem de colunas fixa**: se a coluna existe na aba, copia os valores; se não existe, preenche com **"-"**. | "-" indica que a coluna não existe. |
| 3.2 | Gerar um **consolidado único com as mesmas colunas** para todas as sedes. | "Várias planilhas têm colunas iguais, mas em muitas faltam colunas, o que causa colunas em ordem e quantidades diferentes; consolidar tudo isso sob uma mesma planilha com colunas iguais facilita para posterior manipulação." |
| 3.3 | Perguntou se o processo deveria ser em Python ou Apps Script. Seguiu com o **script Python rodando no Google Colab**. | *(sem motivo informado)* |
| 3.4 | Cuidar dos **acentos nos nomes de colunas**. | Os acentos "causam o CSV a ficar estranho". |
| 3.5 | Aprovou: **"-"** = a sede não tem a coluna; **vazio** = a coluna existe, mas o candidato não respondeu. | De acordo com o sugerido. |
| 3.6 | Novos arquivos podem chegar e precisarão passar pelo mesmo processo; pediu para revisar se o script cobre esse caso. | — |
| 3.7 | Arquivo de entrada no Colab fica na pasta `sample_data`. | — |

### H4. Identificação das sedes

| # | Solicitação / decisão | Motivo |
|---|---|---|
| 4.1 | Cada página/arquivo representa uma **sede da Fundação Pescar**; o nome do arquivo (ou a coluna 1 da página de cabeçalhos) vira um identificador no formato **`nome_id`**, trocando espaços em branco entre números ou palavras por **"-"**. | O sufixo `_id` "identifica que é um id para aquela sede". |
| 4.2 | Aprovou o formato com **3 colunas**: `sede_id` (ex.: `banrisul-2025_id`), `sede` (ex.: `Banrisul`) e `ano` (ex.: `2025`). | *(sem motivo informado)* |

### H5. Decisões sobre as colunas

#### 5.1 Verde — manter (30)

1. Idade
2. Sexo
3. Tem Deficiencia
4. Tipo Deficiencia
5. Raça
6. Como você conheceu a Unidade Projeto Pescar para a qual está se inscrevendo?
7. Bairro
8. Cidade
9. Unidade Federativa
10. QUANTAS PESSOAS MORAM COM VOCÊ? (INFORMAR APENAS NÚMEROS)
11. QUANTAS SÃO CRIANÇAS DE 0 A 3 ANOS? (INFORMAR APENAS NÚMEROS)
12. QUANTAS CRIANÇAS DE 4 A 12 ANOS? (INFORMAR APENAS NÚMEROS)
13. QUANTOS ADOLESCENTES DE 13 A 18 ANOS? (INFORMAR APENAS NÚMEROS)
14. QUANTOS IDOSOS ACIMA DE 65 ANOS (INFORMAR APENAS NÚMEROS)
15. QUANTIDADE DE PESSOAS DEFICIENTES QUE MORAM COM VOCÊ? (INFORMAR APENAS NÚMEROS)
16. GRAU DE PARENTESCO COM SEU REPRESENTANTE LEGAL (PAI, MÃE, TIA, AVÔ...)
17. RENDA FAMILIAR MENSAL: É A SOMA DO SALÁRIO DE TODOS OS MORADORES DA CASA, POR MÊS (INFORMAR APENAS O
18. SUA FAMÍLIA FAZ PARTE DE ALGUM PROGRAMA DE TRANSFERÊNCIA DE RENDA? EX.: BOLSA FAMÍLIA
19. SITUAÇÃO DA MORADIA: TIPO DE CONSTRUÇÃO
20. QUAL O TIPO DE SUA MORADIA?
21. VIDA ESCOLAR: VOCÊ ESTUDA ATUALMENTE?
22. ATÉ QUE ANO VOCÊ ESTUDOU OU ESTÁ ESTUDANDO?
23. SUA ESCOLA É?
24. HORÁRIO DAS AULAS:
25. JÁ FEZ ALGUM CURSO PROFISSIONALIZANTE?
26. JÁ TRABALHOU COM CARTEIRA ASSINADA OU ESTÁGIO?
27. JÁ TEVE ALGUM TRABALHO INFORMAL? (SEM REGISTRO NA CARTEIRA DE TRABALHO)
28. JÁ FOI JOVEM APRENDIZ?
29. VOCÊ GOSTARIA DE FAZER OUTROS CURSOS VOLTADOS À PROFISSIONALIZAÇÃO, PORÉM COM MENOR CARGA HORÁRIA E
30. VOCÊ JÁ PARTICIPOU EM OUTRA UNIDADE DO PROJETO PESCAR?

#### 5.2 Vermelho — retirar (5)

1. QUAL O NOME DA SUA ESCOLA?
2. Descricao Deficiencia
3. Deixe um telefone para recados
4. QUAL SUA IDADE (INFORMAR APENAS NÚMEROS)
5. Telefone

#### 5.3 Azul — mesma métrica, consolidar em uma coluna (3)

| Coluna | Consolidada com |
|---|---|
| QUANTAS PESSOAS TRABALHAM NA SUA CASA OU POSSUEM RENDA? (INFORMAR APENAS NÚMEROS) | QUANTAS PESSOAS TRABALHAM? (INFORMAR APENAS NÚMEROS) |
| QUANTAS PESSOAS TRABALHAM? (INFORMAR APENAS NÚMEROS) | QUANTAS PESSOAS TRABALHAM NA SUA CASA OU POSSUEM RENDA? (INFORMAR APENAS NÚMEROS) |
| A MORADIA É? | QUAL O TIPO DE SUA MORADIA? — **confirmado por Ricardo** |

#### 5.4 Colunas sem cor — decididas na conversa

| Coluna | Decisão | Motivo |
|---|---|---|
| Codigo do Candidato | Manter | *(sem motivo informado)* |
| Respondeu socioeconômico | Manter | "Esta é bem importante." |
| Data Nascimento | Manter | *(sem motivo informado)* |
| POSSUI CADASTRO ÚNICO/CADÚNICO PARA PROGRAMAS SOCIAIS | Retirar | *(sem motivo informado)* |
| POSSUI CARTEIRA PROFISSIONAL - CTPS? | Retirar | *(sem motivo informado)* |
| Coluna1 … Coluna7 (e Column 27) | Criar um Apps Script que leia todas as páginas e liste, no estilo da aba de cabeçalhos, com o nome do arquivo, **somente as colunas "ColunaX" e seus dados**; pediu para ser avisado se houvesse forma mais fácil de verificar se estão vazias sem copiar os dados. | "Assim conseguimos verificar se estão vazios ou não." |

### H6. Verificação e profiling

| # | Solicitação / decisão | Motivo |
|---|---|---|
| 6.1 | Verificar se o CSV consolidado está correto conforme o definido. | — |
| 6.2 | Catalogar quais colunas estavam em verde, vermelho e azul, conferindo no arquivo de cabeçalhos. | Fazer isso "antes de continuarmos". |
| 6.3 | Fazer o **profiling** dos dados e salvar em **HTML** (biblioteca `fg-data-profiling`, no Colab); a execução falhou por falta de RAM. | Fazer isso "antes de avançar". |
| 6.4 | Criar este README com as decisões e motivos dados por Ricardo. | "Para logarmos." |

### H7. Parte 1 do trabalho — pré-processamento (15/10/2026)

#### 7.1 Contexto do negócio (nas palavras de Ricardo)

A Fundação ajuda jovens, principalmente de periferia, a conseguirem formação técnica num curso mediado por uma empresa: a empresa acolhe a Fundação dentro dela com uma unidade, capacita os jovens e depois os contrata integralmente — este é o objetivo.

#### 7.2 Decisões e solicitações

| # | Solicitação / decisão | Motivo |
|---|---|---|
| 7.2.1 | Tudo o que for decidido deve ser anotado. | — |
| 7.2.2 | Trabalhar com plano: cada passo recebe o OK de Ricardo antes de ser executado; decisões tomadas em conjunto. | — |
| 7.2.3 | Dados faltantes recebem **"Não informado"** (ex.: sexo vazio). | — |
| 7.2.4 | Para colunas que não existem na unidade, **manter o "-"**. | — |
| 7.2.5 | Analisar todas as colunas e **ajustar os outliers** de cada uma. | "Vamos perceber que existem valores outliers para cada coluna que definimos." |
| 7.2.6 | **Identificar quantas linhas têm dados deslocados** e decidir depois o que fazer com elas. | "A culpa é no momento do preenchimento do documento original, as pessoas colocaram no lugar errado." |
| 7.2.7 | Criar colunas derivadas como **faixa_renda** e **faixa_etaria**. | "Novas métricas que nos ajudem para facilitar as análises." |
| 7.2.8 | O pré-processador/dashboard em Python deve **receber os ~50 arquivos e arquivos adicionais**, pré-processar da mesma forma, **consolidar numa única tabela persistida** e **atualizar o dashboard de forma automática, sem Apps Script**. | O programa deve suportar a chegada de novos arquivos automaticamente. |
| 7.2.9 | Objetivo desta sessão: garantir que o pré-processamento foi feito, anotado e decidido; depois, pensar nas perguntas de negócio (esboço em TrabVisualizacaoIdeias) e justificar as visualizações escolhidas. | — |
| 7.2.10 | **Plano de 8 etapas aprovado** (estrutura/ingestão → faltantes → padronização → outliers → deslocadas/duplicadas → novas métricas → pipeline/dashboard → documentação). Alterações serão avisadas durante a sessão ou antes de cada etapa. | — |
| 7.2.11 | Enviou o zip com os **53 arquivos originais** (`planilhasInscritos.zip`, todos .xlsx), que passam a ser a fonte do pipeline. | — |
| 7.2.12 | Tabela consolidada persistida em **CSV**. | *(sem motivo informado)* |
| 7.2.13 | **Unidade reenviada — opção A (substituir):** quando chega de novo o arquivo de uma unidade já processada, as linhas antigas daquela unidade são substituídas pelas novas; arquivo idêntico (mesmo conteúdo) é ignorado; o manifesto guarda o histórico e o arquivo anterior vai para backup. | Concordou com a opção A. |
| 7.2.14 | **Quarentena** para arquivos sem ano no nome (não entram na tabela até serem renomeados). Confirmado que hoje nenhum dos 53 arquivos está nessa situação; os casos F. X. Kunst e Hub – Assistente Administrativo eram efeito do limite de 31 caracteres de nome de aba ao baixar do Sheets como .xlsx, e não existem nos arquivos originais. | Aprovou ("A de quarentena Ok"). |
| 7.2.15 | **ColunaX — descartar.** Pediu verificação de que o descarte é seguro. | "Se verificarmos as respostas da coluna X, acho que muitas estão corretas e o descarte pode ser feito de forma segura." |
| 7.2.16 | **Etapas 1 e 2 aprovadas.** Etapa 2: rótulos `-` (unidade não tem a coluna), `Não respondeu socioeconômico`, `Não se aplica` e `Não informado` nas colunas de texto. | Aprovou as duas etapas. |
| 7.2.17 | Colunas numéricas: perguntou se o faltante fica **vazio ou NaN**. Implementado com **célula vazia** no CSV (o pandas lê como NaN; texto "NaN" quebraria a coluna numérica no Excel/Sheets). | Pergunta de Ricardo; confirmado em 7.2.19. |
| 7.2.18 | Considerou usar **0 em vez de vazio** nas colunas numéricas e pediu para verificar, coluna por coluna, o que cada uma representa e se o 0 já está presente — **resolver isso antes de qualquer regra ou etapa nova**. | Entender se o 0 já tem significado em cada coluna. |
| 7.2.19 | **Numéricas — regra geral: vazio continua vazio (NaN)** em `idade`, `pessoas_moram`, `pessoas_trabalham` e `renda_familiar` (o vazio vem de quem não respondeu o socioeconômico e o 0 já tem significado próprio nessas colunas). | Aprovou a proposta 1. |
| 7.2.20 | **Zeros de renda (213)** serão tratados na Etapa 4 (outliers). | Concordou com a proposta 3. |
| 7.2.21 | **Composição familiar — não imputar (opção C).** Vazios nas perguntas de crianças, adolescentes, idosos e pessoas com deficiência continuam vazios, mesmo quando a pessoa respondeu as outras; quem respondeu 0 continua com 0. | "O vazio representa o 'não sei/não sabe', mas poderia representar o 0 só que não temos certeza, assumir não é legal." |
| 7.2.22 | **Coluna 100% vazia numa unidade vale como `-`** (a pergunta não foi feita naquela unidade). Hoje afeta `jovem_aprendiz` em 12 unidades de 2025 (3.130 respondentes). | Concordou. |
| 7.2.23 | **Etapa 3 (padronização) aprovada**; quer ver o resultado de `interesse_cursos_curtos` antes de fechar. | "Vamos ver como fica o interesse_cursos_curtos." |
| 7.2.24 | **Levantamento de quais colunas estão ausentes em cada arquivo**, para saber quais colunas a maioria tem — feito **antes** de verificar outliers. | "Assim sabemos quais colunas tem na maioria." |
| 7.2.25 | Criar um **script Python para visualizar a matriz de colunas** (`pipeline/matriz_colunas.py`): gera resumo, CSV, PNG e gráfico interativo (Plotly). | Pedido de Ricardo. |
| 7.2.26 | Criar a coluna **`colunasQuantidade`** com os valores **Maioria** e **Minoria**: o corte é a coluna `criancas_0_3` — à esquerda dela (no PNG da matriz) é Maioria, dela para a direita é Minoria. Implementado como classificação das colunas do modelo (`relatorio/colunas_quantidade.csv`) e marcado no PNG; para arquivos futuros, o corte é automático: coluna com dados em ≥ 50% dos arquivos = Maioria (hoje: 23 Maioria, 11 Minoria — exatamente o corte indicado). | "Olhando para o png… aquela coluna crianças03 é o corte. Para a esquerda dela é maioria, dela para direita, minoria." |
| 7.2.27 | **Etapa 4 — renda_familiar:** aprovadas as regras (formato brasileiro "3.000" → 3000; valores de 1 a 99 → vazio; renda 0 mantida — **revisto em 7.2.53: renda 0 também vira vazio**). Valores **≥ R$ 30 mil (telefones, centavos sem vírgula etc.) → vazio** (sem dividir por 100). | Concordou com a renda; ≥ 30 mil: "vamos colocar como vazio". |
| 7.2.28 | **Etapa 4 — pessoas_moram:** 0 mantido (mora sozinho); mais de 15 → vazio. | "O pessoas moram está correto." |
| 7.2.29 | **Etapa 4 — composição familiar:** valor maior que o tamanho da casa (pessoas_moram + o jovem) → vazio. | "A de crianças, idosos etc está ok para estes valores outliers." |
| 7.2.30 | **Etapa 4 — idade:** criar `idade_inscricao` = ano da inscrição − ano de nascimento. | "Assim temos a idade direto na inscrição." |
| 7.2.31 | **Etapa 4 — pessoas_trabalham:** analisar os casos em que a renda foi digitada nesta coluna (pessoas_trabalham igual à renda, ou valores trocados entre as duas colunas) **antes de ajustar**. | "Temos inscritos que colocaram a renda nesta coluna… vamos verificar principalmente estes valores e ajustar." |
| 7.2.32 | **Etapa 4 — pessoas_trabalham maior que a casa (pessoas_moram + o jovem):** aprovadas as propostas — grupos A (renda repetida, 466), C (1), D (valor em reais diferente da renda, 160) e E (número pequeno mas maior que a casa, 9): `pessoas_trabalham` → vazio, `renda_familiar` mantida. **Grupo B (valores trocados, 10): opção B2 — os dois valores viram vazio** (não destrocar). Todo ajuste fica registrado na coluna `ajustes`. | "Vamos eliminar, B2. E aprovo as propostas." |
| 7.2.33 | **Etapa 5 — linhas deslocadas: opção A.** As 15 linhas são mantidas com `linha_deslocada = Sim`; contam nos totais de inscritos (unidade, sexo, idade, cidade), mas ficam fora das análises do questionário socioeconômico. | Escolheu a opção A. |
| 7.2.34 | **`interesse_cursos_curtos`: o "Outro" continua "Outro"** (respostas que só citam uma área ou falam de horário não viram Sim). | "O outro mantém como Outro." |
| 7.2.35 | **`colunasQuantidade` também por linha:** se a unidade tem as colunas da Minoria, todas as linhas dela recebem "Minoria"; se tem só as colunas da Maioria, recebem "Maioria". Serve para filtrar e saber de quais dados cada linha dispõe. | "O objetivo é identificar quais unidades tem coluna maioria e minoria, transferir isto para as linhas, assim conseguimos filtrar e saber quais dados estão na maioria ou minoria." |
| 7.2.36 | **Duplicadas (candidatos com mais de um tipo de deficiência): excluir as linhas repetidas.** | "Como são poucas, acho mais fácil excluir." |
| 7.2.37 | **Composição familiar maior que a casa → vazio**: de acordo, após explicação com exemplos reais (pessoa digitou a idade em vez da quantidade, ex.: adolescentes = 15, idosos = 70). | "Estou de acordo." |
| 7.2.38 | **`faixa_etaria`** (sobre `idade_inscricao`): Até 15 · 16–17 · 18–19 · 20–24 · 25 ou mais. | "De acordo com faixa_etaria." |
| 7.2.39 | **`renda_per_capita`** aprovada. Entendimento de Ricardo: "pessoas que moram" **não inclui o jovem** (são as pessoas a mais). Logo, renda per capita = renda_familiar ÷ (pessoas_moram + 1). | "Considero que 'pessoas que moram' são a mais, sem contar o jovem." |
| 7.2.40 | **`faixa_renda_per_capita`** aprovada, com referência legal: até R$ 218 = extrema pobreza (linha de elegibilidade do Bolsa Família, Lei 14.601/2023, art. 5º, II); até ½ salário mínimo = baixa renda (Cadastro Único, Decreto 11.016/2022, art. 5º, II); ½ a 1 SM; acima de 1 SM. | "Legal, vamos usar e mostre a referência." |
| 7.2.41 | **`faixa_renda`** (renda familiar em salários mínimos): achou interessante, mas está **em dúvida sobre usar o salário mínimo do ano da inscrição** — resolvido em 7.2.43. | "Interessante mas em dúvida sobre essa de separar o salário mínimo no ano da inscrição." |
| 7.2.42 | **Enriquecimento com o cadastro de unidades (aba N-2171)** — cidade da unidade e `mora_na_cidade_da_unidade` — **fica para a Fase 2**. | "Anote nas decisões e deixamos isto para a fase 2." |
| 7.2.43 | **Salário mínimo de referência: opção B — um único SM, o mais recente cadastrado (hoje R$ 1.621, 2026), para todas as inscrições.** Vale para `faixa_renda` (renda familiar em SM: Até 1 · 1–2 · 2–3 · 3–5 · Acima de 5; a faixa "Sem renda" saiu em 7.2.53) e para o ½ SM da `faixa_renda_per_capita`. Quando um SM mais novo for cadastrado, as faixas são recalculadas com ele. | "Vamos usar o SM mais recente, B." |
| 7.2.44 | Com o pré-processamento completo: **reorganizar este documento por etapa** (o que foi decidido em cada uma) e criar um **relatório do pré-processamento** com uma tabela "tratamento · linhas" para cada coluna, no formato da tabela de ajustes da Etapa 4; depois, enviar o **código completo** para testar localmente. | "Para mostrarmos o pré-processamento de forma clara e conseguirmos recordar o que foi feito." |
| 7.2.45 | **Maioria/Minoria: fixar a divisão.** Em vez da regra automática de 50% (que hoje dava o mesmo resultado), as 11 colunas da Minoria ficam numa lista fixa no `config.py` e só mudam se alguém editar a lista; uma coluna nova no modelo entra como Maioria até ser incluída na lista. | "Vamos fixar a divisão." |
| 7.2.46 | **"QUAL O NOME DA SUA ESCOLA?" passa a ser coluna verde** e entra na tabela final como `nome_escola` (antes estava em vermelho/descartada). Existe em 52 dos 53 arquivos (falta em Ilha da Pintada 2025 - 1) e é Maioria. | "Devemos incluir como coluna verde, ou seja, entra na tabela final." |
| 7.2.47 | Perguntou **por que existe e o que representa a coluna "QUAL SUA IDADE"** (vermelha). Verificação: é a idade **declarada pelo jovem no questionário**, na data da inscrição; mostrou que `idade_inscricao` (ano − ano de nascimento) superestima a idade em 1 ano para cerca de 3/4 dos inscritos — decisão sobre como calcular a idade na inscrição pendente. | Pergunta de Ricardo. |
| 7.2.48 | **Idade na inscrição: manter o cálculo atual** (`idade_inscricao` = ano da inscrição − ano de nascimento) e **documentar no relatório a limitação encontrada** (superestima em 1 ano para cerca de 3/4 dos inscritos, comprovado pela idade declarada no questionário), com as tabelas do problema, para mostrar no pitch. Próximo passo: pedir à Fundação a data de inscrição. | "Vamos manter como está e atualizamos o relatório com a tabela que mostra o problema achado, assim podemos mostrar no pitch." |
| 7.2.49 | **Idade na inscrição = idade declarada no questionário ("QUAL SUA IDADE"); quem não respondeu o socioeconômico fica com o cálculo do sistema (ano da inscrição − ano de nascimento)** — substitui 7.2.48. "QUAL SUA IDADE" deixa de ser vermelha e entra como `idade_declarada`. Complemento proposto pelo Claude: idade declarada incoerente com a data de nascimento (diferença > 2 anos, 174 casos: "0", "1", "500503"…) e linhas deslocadas também usam o cálculo; a origem fica em `idade_inscricao_origem` (Declarada 10.400 / Calculada 2.373). Relatório atualizado com o problema e a correção. | "A idade hoje tem 3 lugares… o nascimento tá correto e o idade é a idade daquela pessoa quando foi feita a exportação… usar o QUAL SUA IDADE pro momento da inscrição tá legal, e quando a pessoa não respondeu, usar a idade do sistema − ano nascimento que já temos. Acho que assim fica mais completo." |
| 7.2.50 | **Estrutura do dashboard por abas temáticas** (proposta de Ricardo): 1 Perfil do jovem · 2 Renda e moradia · 3 Escolaridade · 4 Experiência · 5 Território/demografia; com os ajustes discutidos: aba 0 "Visão geral / Unidades" (treemap, canais, 2025 × 2026) e filtros globais. | "Vou apresentar isso no pitch: o dash vai ter abas que respondem sobre dados diferentes." |
| 7.2.51 | **Visualizações propostas por Ricardo e ajustes discutidos** — bullet (refeito: % baixa renda por unidade × média), heatmap (movido para a pergunta "o perfil muda por unidade?"; perfil geral em barras ordenadas), sunburst de experiência (2 níveis + informal só na Minoria), treemap (cor = % baixa renda, não o mesmo dado da área), mapa (por município + bairros de POA; mapa de calor nas ruas inviável sem endereço), deficiência em barras (não distribuição normal), Sankey estuda → etapa → faixa etária, cursos em barras por área + nuvem ilustrativa, composição familiar em box plot + barras. Registrado na aba "Perguntas e visualizações" do relatório, **em análise para aprovação**; protótipo em Streamlit para teste. | "Coloque tudo isto no relatório, vamos analisar e aprovar. Depois de colocar no relatório, monte o protótipo para eu visualizar." |
| 7.2.52 | **Visualizações aprovadas** (todas as da aba "Perguntas e visualizações"), com uma mudança: **composição familiar só em barras horizontais empilhadas** (sai o box plot). Protótipo em Streamlit (`app.py`) para teste. | "Aprovo todas, e a composição familiar vamos fazer barras horizontais empilhadas." |
| 7.2.53 | **Renda 0 passa a ser outlier → vazio** (12/11/2026, checkpoint da Parte 2). Segue a regra geral de outliers (valor inválido vira vazio): assim, toda renda vazia de quem respondeu o socioeconômico é "Não informado" na `faixa_renda`, e a faixa "Sem renda" deixa de existir. Efeito: 213 linhas (210 estavam em "Sem renda"); extrema pobreza per capita 1.762 → 1.565; baixa renda (até ½ SM per capita) 82,6% → 82,3% dos que informaram a renda; linhas com ajuste 1.146 → 1.339. Registrado em `ajustes` como "renda_familiar: 0 -> vazio (renda não informada)". | "Para valores 0, tínhamos mantido 0, devemos colocar como vazio. Assim sabemos que toda renda vazia é não informado." |
| 7.2.54 | **Aba Território** (01/12/2026): (1) bairros de Porto Alegre que não casam com a malha oficial ficam como **"Não identificado"**; (2) arquivos de mapa **salvos no repositório** (`dados/geo/`); (3) bairro com **menos de 10 inscritos** aparece sem cor (% instável); **sem ranking extra** por enquanto; (4) **clique numa cidade para filtrar as outras abas fica para depois**. | "Vamos colocar como não identificado os dados que não baterem. Arquivo de mapa pode baixar no repo. Pode ser mínimo de 10 inscritos, e por enquanto sem ranking extra. Entra depois o filtro." |
| 7.2.55 | **Clique no mapa filtra o dashboard**: clicar num círculo do mapa de municípios adiciona a cidade ao filtro "Cidade do inscrito" da barra lateral (junto com os outros filtros globais), e todas as abas passam a mostrar só essa cidade; clicar de novo tira. | "Faz o filtro e coloque ele ao lado junto com os outros, assim ao clicar muda ali também." |
| 7.2.56 | **Mapas da aba Território em folium (Leaflet)** no lugar dos mapas WebGL do Plotly: no Safari os mapas `scatter_map`/`choropleth_map` ficavam em branco (só a legenda); a versão SVG do Plotly funcionava mas ficou visualmente pior. O folium mantém o visual aprovado (fundo de ruas, círculos, bairros coloridos, tooltip) e o clique-para-filtrar. Novas dependências: `folium`, `streamlit-folium`. | "Assim o mapa fica bem pior, não tem nenhuma maneira de fazer funcionar com o Safari a maneira que estava antes?" |
| 7.2.57 | **Barras ao lado dos mapas** (revê o "sem ranking extra" de 7.2.54): ao lado de cada mapa, barras horizontais com os 15 municípios / bairros de Porto Alegre com mais inscritos, na mesma cor do mapa (% de baixa renda; cinza = menos de 10 respostas), para dar noção da quantidade de cada local. | "Vale colocar uma visualização de barras ao lado para ter noção das cidades e bairros." |
| 7.2.58 | **Filtro global "Perfil do jovem"** na barra lateral, junto com os outros: Mulher, Homem, Pretos e pardos (Preta + Parda), Baixa renda (até ½ SM per capita), Estuda atualmente, Já trabalhou (carteira/estágio, informal ou jovem aprendiz = Sim), Até 17 anos (faixas Até 15 e 16–17). Itens do mesmo tema somam (OU), temas diferentes se cruzam (E). Renda, estudo e trabalho vêm do questionário, então quem não respondeu o socioeconômico sai desses recortes. | "Vale colocar mais um filtro ao lado de perfil ou algo do tipo, como mulher, homem, pretos e pardos, baixa renda, estuda, já trabalhou, até 17 anos." |
| 7.2.59 | **Mais perfis no filtro "Perfil do jovem"**: Recebe programa social (`programa_transferencia_renda` = Sim), Pessoa com deficiência, Não estuda (no mesmo tema de "Estuda", soma), Escola pública (Estadual, Municipal ou Federal), Nunca trabalhou (carteira/estágio = Não e nem informal nem aprendiz = Sim; mesmo tema de "Já trabalhou") e Já participou de outra unidade. Extrema pobreza **não** entra. Programa social, escola e outra unidade só existem no formulário longo (Minoria): marcados com * no filtro. | "Coloque eles, não precisa colocar extrema pobreza. Coloca se já participou em outra unidade." |
| 7.2.60 | **Cor dos mapas e barras da aba Território: escala divergente** (como um heatmap). Branco = % de baixa renda médio dos filtros atuais; vermelho = acima da média, azul = abaixo; satura a 15 pontos percentuais da média; cinza = menos de 10 respostas. Substitui o azul de 50–100% (pouco contraste). A média acompanha os filtros. | "B, divergentes, que daí funciona tipo o heatmap." |
| 7.2.61 | **Meio da escala divergente em amarelo-claro** (azul → amarelo → vermelho, paleta RdYlBu) no lugar do branco: o branco da média se confundia com o fundo cinza-claro do mapa. Mantém a lógica de 7.2.60 (amarelo = média, vermelho = acima, azul = abaixo). | "Da forma agora acaba que no mapa a cor da média fica parecida com o fundo do mapa, e fica meio confuso." |
| 7.2.62 | **Volta da escala divergente (7.2.60/61) para a opção C: contínua Viridis** (roxo → verde → amarelo) com a escala ajustada para **70–100%** de baixa renda (abaixo de 70 fica na cor do 70). Mais contraste que o azul único de 50–100%, sem depender da média dos filtros. Cinza = menos de 10 respostas; contorno cinza nas barras e círculos mantido. | "Vamos voltar, e fazer o C." |
| 7.2.63 | **Refatoração: uma aba por arquivo** em `abas/` (`visao_geral`, `perfil`, `renda_moradia`, `escolaridade`, `experiencia`, `territorio`; peças comuns em `comum.py`). Cada módulo expõe `mostrar(df, q)`; o `app.py` fica só com carga dos dados, barra lateral e o laço das abas. Só move código, sem mudar comportamento. Ao editar `abas/`, reiniciar o Streamlit (módulos importados não recarregam). | "quero agora dar uma refatorada para separar cada tab em arquivos diferentes, ai fica mais facil de visualizar e alterar." |
| 7.2.64 | **Renda e moradia: sai o bullet de % baixa renda por unidade; a barra 100% empilhada das faixas de renda per capita (antes num expander) passa a ser o gráfico principal.** Ela mostra o mesmo (as duas primeiras faixas = baixa renda) e ainda a distribuição completa. | "quero mostrar só a tabela de faixas de renda ao inves da %de inscritos por renda per capta, ja que ela mostra as mesmas coisas melhor" |
| 7.2.65 | **Linha da média volta na barra empilhada de renda**, e as unidades passam a ser ordenadas por % de baixa renda (maior no topo). A fronteira do 2º azul (até ½ SM) comparada à linha mostra se a unidade está acima ou abaixo da média. Linha laranja tracejada para contrastar com os azuis no tema claro e no escuro. | "dava para colocar a linha de média igual antes" / "Sim, faz isso" |
| 7.2.66 | **Storytelling: frase de resposta abaixo de cada pergunta + frase de abertura no topo.** As perguntas continuam como títulos; logo abaixo, uma frase calculada com os filtros atuais responde (ex.: "Sim. 27 de 29 unidades têm 70% ou mais de baixa renda"). Palavras de julgamento ("Sim", "Pouca", "indicação pessoal") só aparecem quando o número as sustenta, para não mentir com filtros. Caixa com barra azul à esquerda (`resposta()` em `abas/comum.py`). Testado sem filtro e com 1 unidade, 1 ano, perfil raro e cidade fora de Porto Alegre. | "manter uma coisa mais storytelling e flow" / "Sim, começa" |
| 7.2.67 | **Frases independentes dos dados atuais.** Todas passam para `abas/frases.py` e só descrevem (maior, menor, mais comum, quanto), sem veredito ("Sim", "Pouca", "indicação pessoal pesa mais") nem categorias fixas ("a maioria no Ensino Médio"): tudo sai dos dados filtrados. Cada frase devolve texto ou nada; se faltar coluna ou dado, ela some e o gráfico segue (`comum.resposta` captura o erro). Casos de 1 unidade, 1 cidade e amostra pequena têm redação própria. Testado com base completa, 1 unidade, 1 ano, 1 cidade fora de POA e 10 linhas aleatórias. Substitui a redação de 7.2.66. | "As frases parece estar muito dependentes dos dados atuais, se eles colocarem os dados deles pode ser muito diferentes" |
| 7.2.68 | **Nuvem de palavras dos cursos descartada** (estava como "Planejado" na aba Experiência). As barras por área já respondem à pergunta; na nuvem o tamanho da palavra é difícil de comparar e as grafias livres espalhariam o mesmo curso em várias palavras. Aviso removido. | "Acho que talvez vale remover" |
| 7.2.69 | **Variação % no gráfico "O que mudou entre os anos?".** Ao passar o mouse em qualquer um dos dois pontos ou no meio da linha, a dica mostra os inscritos de cada ano e a variação absoluta e em % (sobre o ano inicial). | "vale aparecer uma porcentagem de quanto mudou, talvez ao colocar o mouse em cima da linha" |
| 7.2.70 | **Revisão das frases de resposta.** Anos: deixa claro que compara só as unidades presentes nos dois anos. Escolaridade: distorção idade-série passa a contar só quem estuda e está do 1º ao 3º ano do EM (o Sankey juntava quem parou de estudar; 14% → 13%). Cursos: ignora a área "Outros". Canais: base = quem respondeu à pergunta. Abertura: não quebra sem idade/renda. Deficiência: "Nenhum inscrito declarou deficiência" quando zero. Redação: "somam X% dos inscritos", "16–17 anos", "estuda atualmente: Sim". | "quero que confira que as frases do código estão corretas e nenhuma está sem sentido" |
| 7.2.71 | **Logo da Fundação no topo esquerdo** (topo da barra lateral), em cartão de fundo claro para ler também no tema escuro (`assets/logo_pescar_card.png`; o `st.logo` nativo fica com 32 px de altura, ilegível). **Perfil do jovem ganha 11 recortes:** Brancos, Indígenas, Estuda de manhã / à tarde / à noite, Já foi jovem aprendiz, Já fez curso profissionalizante, Quer fazer cursos curtos, Mora em casa própria / de aluguel / em ocupação ou abrigo, Casa com 5 pessoas ou mais (pessoas_moram ≥ 4, pois não conta o jovem) e 18 anos ou mais. Mesmo tema continua OU, temas diferentes E. | "Consegue adicionar no topo esquerdo a logo. E também colocar mais filtros no perfil do jovem" |
| 7.2.72 | **Mesma regra dos bairros no mapa de cidades:** município com menos de 10 respostas de renda fica cinza no mapa e nas barras, e a dica diz "menos de 10 respostas de renda". Também muda o título "Quantos inscritos têm deficiência, e de que tipo?" para "Quantas pessoas com deficiência se inscreveram?". | "No gráfico de cidade dá para ter a mesma coisa de 10 candidatos" / "Altere a frase de quantos tem deficiência" |
| 7.2.73 | **Remover planilhas já enviadas pela barra lateral**, abaixo do envio: escolhe-se uma ou mais, confirma-se numa caixa e o botão "Remover e reprocessar" tira o arquivo de `dados/brutos/`, move para `dados/backup/` (nada é apagado; volta enviando de novo), registra "removido" no manifesto e roda o pipeline. Pode remover todas: aí a tabela processada é apagada e o painel volta a pedir o envio de planilhas. | "Coloque um botão junto ao envio de documentos para remover os que já estão enviados" |
