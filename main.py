"""Ponto de entrada: executa a pipeline de limpeza sobre o CSV bruto."""

import sys

from pipeline_limpeza.pipeline import PipelineLimpeza

CAMINHO_CSV = "dados/brutos/Dataset_indicadores_cardiovasculares.csv"

if __name__ == "__main__":
    sucesso = PipelineLimpeza(CAMINHO_CSV).executar()
    sys.exit(0 if sucesso else 1)
