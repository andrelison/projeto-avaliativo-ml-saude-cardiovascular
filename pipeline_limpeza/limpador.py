"""Imputação de ausentes (fit só no treino) e padronização de tipos."""

import logging

import pandas as pd

logger = logging.getLogger(__name__)

COLUNAS_MEDIANA = ["BMI", "MentHlth", "PhysHlth"]
COLUNAS_MODA = ["HighBP", "Age"]


class LimpadorDados:
    """Imputador em estilo fit/transform: aprende no treino e aplica em treino e teste."""

    def __init__(self, colunas_mediana=None, colunas_moda=None):
        """Define as colunas imputadas por mediana e por moda."""
        self.colunas_mediana = colunas_mediana or COLUNAS_MEDIANA
        self.colunas_moda = colunas_moda or COLUNAS_MODA
        self.valores_aprendidos = {}

    def fit(self, treino):
        """Calcula mediana e moda usando exclusivamente o treino."""
        for coluna in self.colunas_mediana:
            self.valores_aprendidos[coluna] = treino[coluna].median()
        for coluna in self.colunas_moda:
            # moda pode ser múltipla; usa o menor valor para ser determinístico
            self.valores_aprendidos[coluna] = treino[coluna].mode().min()
        return self

    def transform(self, df):
        """Preenche ausentes com os valores aprendidos no fit; retorna uma cópia."""
        if not self.valores_aprendidos:
            raise RuntimeError("Chame fit() no treino antes de transform().")
        return df.fillna(self.valores_aprendidos)

    def fit_transform(self, treino):
        """Atalho: fit e transform no treino."""
        return self.fit(treino).transform(treino)

    def padronizar_tipos(self, df):
        """Converte colunas com valores inteiros para int64, preservando os códigos.

        Colunas com valores fracionários (ou não numéricos) permanecem como estão e a
        falha é registrada em aviso. Retorna (df convertido, lista de colunas não convertidas).
        """
        resultado = df.copy()
        falhas = []
        for coluna in resultado.columns:
            try:
                valores = pd.to_numeric(resultado[coluna], errors="raise")
                if (valores % 1 != 0).any():
                    raise ValueError("há valores fracionários")
                resultado[coluna] = valores.astype("int64")
            except (ValueError, TypeError) as erro:
                falhas.append(coluna)
                logger.warning("Falha ao converter '%s' para int64: %s", coluna, erro)
        return resultado, falhas
