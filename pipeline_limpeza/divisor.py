"""Divisão reprodutível em treino e teste."""

from sklearn.model_selection import train_test_split

SEMENTE = 42
PROPORCAO_TESTE = 0.2
COLUNA_ALVO = "HeartDiseaseorAttack"


class DivisorDados:
    """Divide o DataFrame em treino e teste, estratificando pelo alvo."""

    def __init__(self, proporcao_teste=PROPORCAO_TESTE, semente=SEMENTE):
        """Define a proporção de teste e a semente fixa."""
        self.proporcao_teste = proporcao_teste
        self.semente = semente

    def dividir(self, df):
        """Retorna (treino, teste) estratificados por HeartDiseaseorAttack."""
        treino, teste = train_test_split(
            df,
            test_size=self.proporcao_teste,
            random_state=self.semente,
            stratify=df[COLUNA_ALVO],
        )
        return treino.reset_index(drop=True), teste.reset_index(drop=True)
