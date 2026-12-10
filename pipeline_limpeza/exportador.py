"""Exportação dos CSVs tratados e conferência automática."""

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

COLUNA_ALVO = "HeartDiseaseorAttack"


class ExportadorDados:
    """Salva treino e teste limpos e confere os arquivos gravados."""

    def __init__(self, pasta="dados/processados", proporcao_teste=0.2, tolerancia=0.001):
        """Define a pasta de saída, a proporção de teste esperada e a tolerância."""
        self.pasta = Path(pasta)
        self.proporcao_teste = proporcao_teste
        self.tolerancia = tolerancia
        self.caminho_treino = self.pasta / "treino_limpo.csv"
        self.caminho_teste = self.pasta / "teste_limpo.csv"

    def exportar(self, treino, teste):
        """Grava treino_limpo.csv e teste_limpo.csv (sem índice)."""
        self.pasta.mkdir(parents=True, exist_ok=True)
        treino.to_csv(self.caminho_treino, index=False)
        teste.to_csv(self.caminho_teste, index=False)
        logger.info("Exportado: %s | %s", self.caminho_treino, self.caminho_teste)

    def conferir(self, treino, teste):
        """Relê os arquivos e valida existência, formato, proporção, nulos e alvo.

        Retorna True se todas as conferências passarem; cada resultado vai para o log.
        """
        arquivos = {"treino": (self.caminho_treino, treino),
                    "teste": (self.caminho_teste, teste)}
        lidos, ok = {}, True
        for nome, (caminho, original) in arquivos.items():
            if not caminho.exists():
                logger.error("Conferência: %s não existe (%s)", nome, caminho)
                return False
            lido = pd.read_csv(caminho)
            lidos[nome] = lido
            ok &= self._conferir_arquivo(nome, lido, original)
        ok &= self._conferir_proporcao(lidos["treino"], lidos["teste"])
        return bool(ok)

    def _conferir_arquivo(self, nome, lido, original):
        """Confere dimensões, colunas, nulos e presença do alvo de um arquivo."""
        checagens = {
            "dimensões iguais ao DataFrame em memória": lido.shape == original.shape,
            "colunas idênticas": list(lido.columns) == list(original.columns),
            "zero nulos": int(lido.isna().sum().sum()) == 0,
            f"contém {COLUNA_ALVO}": COLUNA_ALVO in lido.columns,
        }
        logger.info("Conferência %s: %d linhas x %d colunas", nome, *lido.shape)
        return self._registrar(nome, checagens)

    def _conferir_proporcao(self, treino, teste):
        """Confere a proporção 80/20 e a do alvo entre treino e teste."""
        total = len(treino) + len(teste)
        prop = len(teste) / total
        dif_alvo = abs(treino[COLUNA_ALVO].mean() - teste[COLUNA_ALVO].mean())
        logger.info("Proporção teste = %.4f | alvo=1 treino %.4f, teste %.4f",
                    prop, treino[COLUNA_ALVO].mean(), teste[COLUNA_ALVO].mean())
        checagens = {
            f"teste ≈ {self.proporcao_teste:.0%}": abs(prop - self.proporcao_teste) <= self.tolerancia,
            "alvo estratificado (dif < 0.001)": dif_alvo < 0.001,
        }
        return self._registrar("proporção", checagens)

    @staticmethod
    def _registrar(nome, checagens):
        """Loga cada checagem (INFO se passou, ERROR se falhou); retorna se todas passaram."""
        for descricao, passou in checagens.items():
            if passou:
                logger.info("Conferência %s OK: %s", nome, descricao)
            else:
                logger.error("Conferência %s FALHOU: %s", nome, descricao)
        return all(checagens.values())
