# Projeto Pescar — pré-processamento dos inscritos

Pipeline em Python que lê as planilhas de inscritos de cada unidade (uma por unidade e ano),
padroniza, limpa e consolida tudo numa **tabela única persistida em CSV**. Aceita arquivos novos
a qualquer momento: basta colocá-los na pasta de entrada e rodar de novo.

Todas as regras e o motivo de cada uma estão em **`DECISOES.md`**.

## Instalação (uma vez)

Requer Python 3.10 ou mais novo.

```bash
cd pescar
python3 -m venv .venv
source .venv/bin/activate          # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

1. Coloque os arquivos `.xlsx` em `dados/entrada/`.
   O nome do arquivo precisa ter o ano: `Unidade AAAA.xlsx` ou `Unidade AAAA - N.xlsx`
   (ex.: `Banrisul 2025.xlsx`, `Ilha da Pintada 2025 - 1.xlsx`).
2. Rode o pipeline:

```bash
python -m pipeline.run
```

3. Resultados em `dados/processado/`:

| Arquivo | Conteúdo |
|---|---|
| `inscritos.csv` | A tabela única (um inscrito por linha) |
| `manifesto.csv` | Histórico: cada arquivo recebido, quando, e o que aconteceu (novo, substituído, ignorado, quarentena) |
| `log_qualidade.csv` | Ocorrências da última execução (linhas deslocadas, colunas fora do modelo…) |
| `colunas_quantidade.csv` | Classificação Maioria/Minoria das colunas |

Para ler a tabela no pandas:

```python
import pandas as pd
df = pd.read_csv("dados/processado/inscritos.csv", na_values="-", dtype={"codigo_candidato": str})
```

### Arquivos novos ou atualizados

| Situação | O que acontece |
|---|---|
| Unidade nova | Entra na tabela |
| Mesmo arquivo de novo (conteúdo idêntico) | Ignorado |
| Nova versão de uma unidade já processada | Substitui a anterior; a antiga vai para `dados/backup/` |
| Nome sem ano | Vai para `dados/quarentena/` e não entra na tabela |

Os arquivos aceitos ficam em `dados/brutos/` (a versão vigente de cada unidade). A tabela é sempre
reconstruída a partir dessa pasta.

## Dashboard (protótipo)

```bash
streamlit run app.py
```

Abre no navegador com seis abas (Visão geral, Perfil, Renda e moradia, Escolaridade, Experiência, Território)
e filtros globais na barra lateral. Pela própria barra lateral dá para **enviar novas planilhas**: o pipeline
roda e o dashboard se atualiza. Os dados de cada gráfico vêm de `pipeline/dashboard_dados.py`.

## Relatórios

```bash
python -m pipeline.relatorio        # relatorio/preprocessamento.md — o que cada etapa fez em cada coluna
python -m pipeline.matriz_colunas   # relatorio/presenca_colunas.png (+ .html com plotly) — colunas por arquivo
```

## No Google Colab

```python
!unzip -q pescar_codigo.zip -d /content/pescar
%cd /content/pescar
# envie os .xlsx para /content/pescar/dados/entrada/ (barra lateral) e rode:
!python -m pipeline.run
!python -m pipeline.relatorio

from pipeline.matriz_colunas import gerar_matriz, mostrar
mostrar(gerar_matriz("dados/brutos"))   # gráfico interativo
```

## Estrutura

```
pipeline/
  config.py          decisões em forma de configuração (colunas, rótulos, limites, salário mínimo)
  ingestao.py        Etapa 1 — leitura, triagem (novo/substituído/ignorado/quarentena), mapeamento das colunas
  faltantes.py       Etapa 2 — rótulos de dados faltantes
  padronizacao.py    Etapa 3 — grafias, Sim/Não + detalhe, interesse, como conheceu, UF, bairro
  outliers.py        Etapa 4 — renda, pessoas, composição familiar, idade na inscrição
  consistencia.py    Etapa 5 — duplicadas e Maioria/Minoria
  metricas.py        Etapa 6 — faixa etária, faixas de renda, renda per capita
  run.py             executa tudo
  relatorio.py       relatório do pré-processamento
  matriz_colunas.py  matriz de presença das colunas
  dashboard_dados.py dados prontos para cada gráfico do dashboard
app.py               protótipo do dashboard (Streamlit)
dados/entrada/       coloque aqui os arquivos novos
DECISOES.md          documento de decisões
```

## Manutenção

- **Novo salário mínimo:** acrescente o ano em `SALARIO_MINIMO` (`pipeline/config.py`).
- **Coluna nova num formulário:** o pipeline avisa em `log_qualidade.csv` ("coluna fora do modelo").
  Para aproveitá-la, inclua em `MODELO`; para descartá-la sem aviso, inclua em `DESCARTAR`.
