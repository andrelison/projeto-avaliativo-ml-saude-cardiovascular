# Projeto Avaliativo – ML em Saúde Cardiovascular (Módulo 01)

Pipeline orientada a objetos em Python para **ler, inspecionar, limpar, dividir e exportar** a base de indicadores de saúde cardiovascular, deixando os dados prontos para análises futuras. O projeto termina na preparação dos dados: **não treina modelo**.

A variável alvo é `HeartDiseaseorAttack` (0 = sem histórico relatado de doença coronariana ou infarto; 1 = com histórico). Ela é preservada nos arquivos finais. Ela não representa parada cardíaca nem ocorrência futura e não deve ser usada para diagnóstico ou decisão clínica.

## Estrutura

```
.
├── main.py                          # ponto de entrada
├── requirements.txt                 # dependências com versões
├── dados/
│   ├── brutos/                      # CSV original (nunca alterado)
│   └── processados/                 # treino_limpo.csv e teste_limpo.csv
├── pipeline_limpeza/
│   ├── leitor.py                    # LeitorDados: leitura, relatório de inspeção, gráficos
│   ├── validador.py                 # ValidadorDados: duplicatas, códigos inválidos, remoção do ID
│   ├── divisor.py                   # DivisorDados: split 80/20 estratificado
│   ├── limpador.py                  # LimpadorDados: imputação (fit/transform) e tipos
│   ├── exportador.py                # ExportadorDados: exportação e conferência
│   └── pipeline.py                  # PipelineLimpeza: orquestra tudo e grava o log
├── docs/decisoes_limpeza.md         # justificativas e impactos das decisões
├── logs/pipeline.log                # log da última execução
└── saidas/                          # gráficos PNG
```

## Origem dos dados

- Fonte original: [CDC – BRFSS 2015](https://www.cdc.gov/brfss/annual_data/annual_2015.html).
- Recorte: [Heart Disease Health Indicators (Kaggle)](https://www.kaggle.com/datasets/alexteboul/heart-disease-health-indicators-dataset).
- Arquivo usado: `Dataset_indicadores_cardiovasculares.csv`, uma cópia didática com ruído controlado (254.880 linhas e 23 colunas, incluindo o identificador artificial `id_registro_didatico`), disponibilizada na pasta do Google Drive do curso (Turma 05, Módulo 01).

**Obtenção:** baixe o CSV na pasta do Drive do curso e salve-o em `dados/brutos/Dataset_indicadores_cardiovasculares.csv`.

## Ambiente e instalação

Versão do Python: **3.12** (desenvolvido e testado com 3.12.16).

```bash
python3 -m venv .venv
source .venv/bin/activate        # Linux/macOS
pip install -r requirements.txt
```

**Windows (PowerShell):**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1     # se bloquear: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
pip install -r requirements.txt
```

**Alternativa com [uv](https://docs.astral.sh/uv/)** (testada no Windows; evita ativar o ambiente):

```powershell
uv venv --python 3.12
uv pip install -r requirements.txt
uv run python main.py
```

> Use Python 3.12. Versões muito novas (por exemplo, 3.15 em teste) podem não ter pacotes prontos das dependências.

Dependências: pandas 3.1.2, numpy 2.5.5, matplotlib 3.11.2, seaborn 0.13.2 e scikit-learn 1.9.1.

## Execução

```bash
python main.py
```

O comando percorre toda a pipeline, do CSV bruto até os arquivos limpos e conferidos. O código de saída é 0 se todas as conferências passarem e 1 se alguma falhar.

Para ver o relatório completo de inspeção no terminal (estrutura, ausentes, duplicidades e estatísticas), execute:

```bash
python -m pipeline_limpeza.leitor
```

Etapas, na ordem:
1. Leitura do CSV bruto e geração dos 3 gráficos de inspeção.
2. Remoção das 1.200 duplicatas exatas, conversão de códigos inválidos em NaN (`HighBP == 9`, `Age == 99`, `BMI < 0`, `BMI > 100`) e remoção do ID.
3. Divisão 80% treino / 20% teste (`random_state=42`, estratificada pelo alvo), **antes** de qualquer imputação.
4. Imputação com `fit` só no treino (mediana para `BMI`, `MentHlth`, `PhysHlth`; moda para `HighBP`, `Age`) e padronização para `int64`.
5. Exportação e conferência automática dos arquivos.

## Execução no Google Colab

Em um notebook novo ([colab.research.google.com](https://colab.research.google.com)), execute uma célula por bloco:

```python
!git clone https://github.com/andrelison/projeto-avaliativo-ml-saude-cardiovascular.git
%cd projeto-avaliativo-ml-saude-cardiovascular
```

```python
!python --version
!pip install -q -r requirements.txt
```

```python
!python main.py
```

```python
import pandas as pd
from IPython.display import Image, display

treino = pd.read_csv("dados/processados/treino_limpo.csv")
teste = pd.read_csv("dados/processados/teste_limpo.csv")
print(treino.shape, teste.shape)
display(treino.head())
for g in ["grafico_01_heartdisease", "grafico_02_bmi", "grafico_03_age"]:
    display(Image(f"saidas/{g}.png"))
!cat logs/pipeline.log
```

Observações:
- O CSV bruto já está no repositório; não é preciso usar o Google Drive.
- Se o Colab pedir para reiniciar a sessão após o `pip install`, reinicie e execute o `git clone` de novo.
- Se a instalação do `requirements.txt` falhar por incompatibilidade com o Python do Colab, execute `!python main.py` direto com as bibliotecas já instaladas.
- O Colab usa uma cópia temporária: nada do que for executado ali altera o repositório do GitHub.

## Saídas esperadas

| Arquivo | Conteúdo |
|---|---|
| `dados/processados/treino_limpo.csv` | 202.944 linhas × 22 colunas |
| `dados/processados/teste_limpo.csv` | 50.736 linhas × 22 colunas |
| `saidas/grafico_01_heartdisease.png` | Barras de `HeartDiseaseorAttack` |
| `saidas/grafico_02_bmi.png` | BMI completo (escala log) e recorte de 10 a 70 |
| `saidas/grafico_03_age.png` | Barras das categorias de `Age` |
| `logs/pipeline.log` | Etapas, horários, volumetria, valores aprendidos no treino, avisos e erros |

Os gráficos mostram os dados **brutos**, para evidenciar os problemas antes da limpeza. A execução é reproduzível: duas execuções seguidas geram CSVs idênticos.

## Decisões de limpeza

As justificativas, alternativas e impactos quantitativos de cada decisão estão em [docs/decisoes_limpeza.md](docs/decisoes_limpeza.md).

## Limitações e melhorias futuras

- A imputação por mediana/moda é simples; testar KNN ou imputação múltipla.
- O teto de BMI em 100 é uma decisão do projeto, pois a documentação da base não define limites (alternativa de 70 documentada).
- A base é autorrelatada, de um único ano (2015), e `Sex` não descreve toda a diversidade de gênero; não há identificação de respondentes.
- O alvo é desbalanceado (cerca de 9,4% de valor 1); uma etapa de modelagem futura deve tratar isso.
- Faltam testes automatizados (`pytest`), um arquivo de configuração para parâmetros (teto de BMI, proporção, semente) e uma opção de linha de comando para caminhos.

## Uso de Inteligência Artificial

Uma ferramenta de IA (assistente de código) foi usada **como apoio** na estruturação do código, na revisão e na redação da documentação (`README.md` e `docs/decisoes_limpeza.md`). As decisões de limpeza (por exemplo, manter respostas iguais com IDs diferentes, o teto de BMI em 100 e a divisão antes da imputação) foram definidas e validadas por mim após analisar os resultados da inspeção e o documento de apoio da base. Os números citados vêm da execução da própria pipeline e podem ser conferidos em `logs/pipeline.log`.

## Referências

- CDC, *Behavioral Risk Factor Surveillance System* 2015.
- Material de apoio `Anotacoes_Saude_Cardiovascular.docx` e conteúdo das aulas do curso *Desenvolvimento de IA para Análise Preditiva* (Turma 05).
- Documentação de pandas, scikit-learn, matplotlib e seaborn.
