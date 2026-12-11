"""Leitura e inspeção inicial do CSV bruto (sem alterar os dados)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # backend sem interface gráfica
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

COLUNA_ID = "id_registro_didatico"
COLUNA_ALVO = "HeartDiseaseorAttack"


class LeitorDados:
    """Lê o CSV bruto, imprime o relatório de inspeção e gera gráficos."""

    def __init__(self, caminho_csv, pasta_saidas="saidas"):
        """Define o CSV de origem e a pasta onde os gráficos serão salvos."""
        self.caminho_csv = Path(caminho_csv)
        self.pasta_saidas = Path(pasta_saidas)
        self.df = None

    def ler(self):
        """Carrega o CSV em um DataFrame e o retorna (original preservado em disco)."""
        self.df = pd.read_csv(self.caminho_csv)
        return self.df

    def relatorio(self):
        """Imprime no terminal o relatório completo de inspeção."""
        if self.df is None:
            self.ler()
        pd.set_option("display.width", 200)
        pd.set_option("display.max_columns", None)
        pd.set_option("display.max_rows", None)
        self._estrutura()
        self._amostra()
        self._ausentes()
        self._duplicidades()
        self._estatisticas()

    def gerar_graficos(self):
        """Salva em PNG: barras do alvo, distribuição de BMI e barras de Age."""
        if self.df is None:
            self.ler()
        self.pasta_saidas.mkdir(parents=True, exist_ok=True)
        self._grafico_barras(COLUNA_ALVO, "grafico_01_heartdisease.png",
                             "Contagem de HeartDiseaseorAttack")
        self._grafico_bmi("grafico_02_bmi.png")
        self._grafico_barras("Age", "grafico_03_age.png",
                             "Contagem por categoria de Age")

    # --- seções do relatório ---

    @staticmethod
    def _titulo(texto):
        print(f"\n{'=' * 70}\n{texto}\n{'=' * 70}")

    def _estrutura(self):
        """Dimensões, nomes e tipos das colunas."""
        self._titulo("1. ESTRUTURA")
        print(f"Arquivo: {self.caminho_csv}")
        print(f"Linhas: {self.df.shape[0]} | Colunas: {self.df.shape[1]}")
        print(self.df.dtypes.to_string())

    def _amostra(self):
        """Primeiros registros e uma amostra aleatória (semente fixa)."""
        self._titulo("2. AMOSTRA DOS REGISTROS")
        print("Primeiros 5:")
        print(self.df.head())
        print("\nAleatórios 5 (random_state=42):")
        print(self.df.sample(5, random_state=42))

    def _ausentes(self):
        """Contagem e percentual de valores ausentes por coluna."""
        self._titulo("3. VALORES AUSENTES")
        qtd = self.df.isna().sum()
        resumo = pd.DataFrame({"ausentes": qtd,
                               "%": (qtd / len(self.df) * 100).round(3)})
        print(resumo.to_string())
        print(f"Total de células ausentes: {int(qtd.sum())}")

    def _duplicidades(self):
        """IDs repetidos e linhas 100% idênticas."""
        self._titulo("4. DUPLICIDADES")
        if COLUNA_ID in self.df.columns:
            ids = self.df[COLUNA_ID]
            print(f"{COLUNA_ID}: {ids.nunique()} únicos, "
                  f"{int(ids.duplicated().sum())} repetições (além da 1ª ocorrência), "
                  f"{int(ids.duplicated(keep=False).sum())} linhas envolvidas")
            repetidos = self.df[ids.duplicated(keep=False)].sort_values(COLUNA_ID)
            if not repetidos.empty:
                print("Exemplos de IDs repetidos:")
                print(repetidos.head(10))
                iguais = repetidos.duplicated(keep=False).sum()
                print(f"Dessas, linhas inteiramente idênticas: {int(iguais)}")
        else:
            print(f"Coluna {COLUNA_ID} não encontrada.")
        print(f"Linhas 100% idênticas (todas as colunas): "
              f"{int(self.df.duplicated().sum())} repetições")
        sem_id = [c for c in self.df.columns if c != COLUNA_ID]
        print(f"Linhas idênticas ignorando o ID: "
              f"{int(self.df.duplicated(subset=sem_id).sum())} repetições")

    def _estatisticas(self):
        """describe() e valores distintos das colunas de baixa cardinalidade."""
        self._titulo("5. RESUMO ESTATÍSTICO (describe)")
        print(self.df.describe().T.to_string())
        self._titulo("6. VALORES DISTINTOS (colunas com até 15 valores)")
        for col in self.df.columns:
            if col != COLUNA_ID and self.df[col].nunique(dropna=True) <= 15:
                cont = self.df[col].value_counts(dropna=False).sort_index()
                print(f"{col}: {cont.to_dict()}")

    # --- gráficos ---

    def _salvar(self, nome):
        """Finaliza e salva a figura atual em saidas/."""
        plt.tight_layout()
        plt.savefig(self.pasta_saidas / nome, dpi=120)
        plt.close()

    def _grafico_barras(self, coluna, nome, titulo):
        """Gráfico de barras com a contagem de cada valor de uma coluna."""
        plt.figure(figsize=(8, 5))
        ax = sns.countplot(x=self.df[coluna], color="steelblue")
        ax.bar_label(ax.containers[0])
        ax.set_title(titulo)
        self._salvar(nome)

    def _grafico_bmi(self, nome):
        """Histogramas de BMI lado a lado: distribuição completa e recorte de 10 a 70."""
        bmi = self.df["BMI"].dropna()
        _, eixos = plt.subplots(1, 2, figsize=(14, 5))
        sns.histplot(bmi, bins=80, color="darkorange", ax=eixos[0])
        eixos[0].set_title(f"BMI completo (min={bmi.min():.0f}, max={bmi.max():.0f})")
        eixos[0].set_yscale("log")  # escala log deixa visíveis os poucos extremos
        recorte = bmi[bmi.between(10, 70)]
        sns.histplot(recorte, bins=60, kde=True, color="steelblue", ax=eixos[1])
        eixos[1].set_title(f"Recorte 10 a 70 ({len(recorte)} de {len(bmi)} registros)")
        self._salvar(nome)


if __name__ == "__main__":
    import sys

    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if destino is None:
        arquivos = sorted(Path("dados/brutos").glob("*.csv"))
        if len(arquivos) != 1:
            sys.exit("Informe o CSV: python -m pipeline_limpeza.leitor <caminho>")
        destino = arquivos[0]
    leitor = LeitorDados(destino)
    leitor.relatorio()
    leitor.gerar_graficos()
