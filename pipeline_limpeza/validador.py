"""Validação: duplicatas exatas e códigos fora do domínio."""

import numpy as np
import pandas as pd

COLUNA_ID = "id_registro_didatico"
BMI_MINIMO = 0    # BMI negativo é impossível
BMI_MAXIMO = 100  # teto adotado (alternativa considerada: 70); ver docs/decisoes_limpeza.md
CODIGOS_INVALIDOS = {"HighBP": 9, "Age": 99}


class ValidadorDados:
    """Detecta e trata duplicatas e valores inválidos, registrando as quantidades."""

    def __init__(self):
        """Inicializa o dicionário de contagens do que foi alterado."""
        self.contagens = {}

    def remover_duplicatas(self, df):
        """Remove linhas 100% idênticas (inclui o ID); respostas iguais com IDs distintos são mantidas."""
        antes = len(df)
        resultado = df.drop_duplicates().reset_index(drop=True)
        self.contagens["duplicatas_removidas"] = antes - len(resultado)
        return resultado

    def converter_invalidos_em_nan(self, df):
        """Converte códigos fora do domínio e BMI fora de [0, 100] em NaN (cópia do df)."""
        resultado = df.copy()
        for coluna, codigo in CODIGOS_INVALIDOS.items():
            mascara = resultado[coluna] == codigo
            self.contagens[f"{coluna}=={codigo}"] = int(mascara.sum())
            resultado.loc[mascara, coluna] = np.nan
        bmi = resultado["BMI"]
        self.contagens["BMI<0"] = int((bmi < BMI_MINIMO).sum())
        self.contagens[f"BMI>{BMI_MAXIMO}"] = int((bmi > BMI_MAXIMO).sum())
        resultado.loc[(bmi < BMI_MINIMO) | (bmi > BMI_MAXIMO), "BMI"] = np.nan
        return resultado

    @staticmethod
    def remover_id(df):
        """Remove o identificador artificial, usado só na checagem de duplicatas."""
        return df.drop(columns=[COLUNA_ID])
