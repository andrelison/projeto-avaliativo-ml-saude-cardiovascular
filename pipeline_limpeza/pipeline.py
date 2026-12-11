"""Orquestração da pipeline: leitura, validação, divisão, limpeza e exportação."""

import hashlib
import logging
from pathlib import Path

from pipeline_limpeza.divisor import DivisorDados
from pipeline_limpeza.exportador import ExportadorDados
from pipeline_limpeza.leitor import LeitorDados
from pipeline_limpeza.limpador import LimpadorDados
from pipeline_limpeza.validador import ValidadorDados

logger = logging.getLogger(__name__)


class PipelineLimpeza:
    """Coordena as etapas da limpeza e registra a execução em logs/pipeline.log."""

    def __init__(self, caminho_csv, arquivo_log="logs/pipeline.log"):
        """Define o CSV bruto e o arquivo de log, e instancia os componentes."""
        self.caminho_csv = Path(caminho_csv)
        self.arquivo_log = Path(arquivo_log)
        self.leitor = LeitorDados(self.caminho_csv)
        self.validador = ValidadorDados()
        self.divisor = DivisorDados()
        self.limpador = LimpadorDados()
        self.exportador = ExportadorDados()

    def executar(self):
        """Executa a pipeline completa; retorna True se a conferência final passar."""
        self._configurar_log()
        logger.info("[INÍCIO] Pipeline de limpeza | entrada: %s", self.caminho_csv)
        hash_antes = self._hash_entrada()
        try:
            df = self._ler()
            self._gerar_graficos()
            df = self._validar(df)
            treino, teste = self._dividir(df)
            treino, teste = self._limpar(treino, teste)
            self.exportador.exportar(treino, teste)
            ok = self._conferir(treino, teste, hash_antes)
        except Exception:
            logger.exception("[ERRO] Pipeline interrompida")
            raise
        logger.info("[FIM] Pipeline concluída | conferências %s", "OK" if ok else "COM FALHAS")
        return ok

    # --- etapas ---

    def _ler(self):
        """Etapa 1: lê o CSV bruto."""
        df = self.leitor.ler()
        logger.info("[1-LEITURA] %d linhas x %d colunas lidas; ausentes: %s",
                    *df.shape, self._ausentes(df))
        return df

    def _gerar_graficos(self):
        """Gera os 3 gráficos de inspeção (sobre os dados brutos, antes da limpeza)."""
        self.leitor.gerar_graficos()
        arquivos = sorted(p.name for p in self.leitor.pasta_saidas.glob("grafico_*.png"))
        logger.info("[1-GRÁFICOS] %d gráficos salvos em %s: %s",
                    len(arquivos), self.leitor.pasta_saidas, arquivos)

    def _validar(self, df):
        """Etapa 2: remove duplicatas exatas, marca inválidos como NaN e remove o ID."""
        n_antes = len(df)
        df = self.validador.remover_duplicatas(df)
        logger.info("[2-DUPLICATAS] %d -> %d linhas (%d duplicatas exatas removidas)",
                    n_antes, len(df), self.validador.contagens["duplicatas_removidas"])
        df = self.validador.converter_invalidos_em_nan(df)
        invalidos = {k: v for k, v in self.validador.contagens.items()
                     if k != "duplicatas_removidas"}
        logger.info("[2-INVALIDOS] convertidos em NaN: %s", invalidos)
        df = self.validador.remover_id(df)
        logger.info("[2-ID] id_registro_didatico removido | %d colunas restantes", df.shape[1])
        return df

    def _dividir(self, df):
        """Etapa 3: split estratificado 80/20 (semente 42), antes de qualquer imputação."""
        treino, teste = self.divisor.dividir(df)
        logger.info("[3-DIVISÃO] treino=%d teste=%d (semente=%d, estratificado por alvo)",
                    len(treino), len(teste), self.divisor.semente)
        logger.info("[3-DIVISÃO] ausentes treino: %s | teste: %s",
                    self._ausentes(treino), self._ausentes(teste))
        return treino, teste

    def _limpar(self, treino, teste):
        """Etapa 4: imputa (fit só no treino) e padroniza tipos."""
        self.limpador.fit(treino)
        logger.info("[4-IMPUTAÇÃO] valores aprendidos no TREINO: %s",
                    {k: float(v) for k, v in self.limpador.valores_aprendidos.items()})
        treino = self.limpador.transform(treino)
        teste = self.limpador.transform(teste)
        logger.info("[4-IMPUTAÇÃO] ausentes restantes: treino=%d teste=%d",
                    treino.isna().sum().sum(), teste.isna().sum().sum())
        treino, falhas_treino = self.limpador.padronizar_tipos(treino)
        teste, falhas_teste = self.limpador.padronizar_tipos(teste)
        if falhas_treino or falhas_teste:
            logger.warning("[4-TIPOS] colunas não convertidas: treino=%s teste=%s",
                           falhas_treino, falhas_teste)
        else:
            logger.info("[4-TIPOS] todas as colunas convertidas para int64")
        return treino, teste

    def _conferir(self, treino, teste, hash_antes):
        """Etapa 5: confere arquivos exportados e a integridade da entrada."""
        ok = self.exportador.conferir(treino, teste)
        preservada = self._hash_entrada() == hash_antes
        if preservada:
            logger.info("[5-ENTRADA] CSV bruto preservado (hash idêntico)")
        else:
            logger.error("[5-ENTRADA] CSV bruto foi alterado!")
        return ok and preservada

    # --- utilidades ---

    @staticmethod
    def _ausentes(df):
        """Retorna {coluna: qtd} apenas das colunas com ausentes."""
        contagem = df.isna().sum()
        return {col: int(qtd) for col, qtd in contagem.items() if qtd > 0}

    def _hash_entrada(self):
        """SHA-256 do CSV bruto, para provar que a entrada não foi modificada."""
        return hashlib.sha256(self.caminho_csv.read_bytes()).hexdigest()

    def _configurar_log(self):
        """Configura o logging para arquivo (sobrescrito a cada execução) e terminal."""
        self.arquivo_log.parent.mkdir(parents=True, exist_ok=True)
        formato = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s",
                                    "%Y-%m-%d %H:%M:%S")
        raiz = logging.getLogger()
        raiz.handlers.clear()
        raiz.setLevel(logging.INFO)
        # matplotlib emite avisos informativos ao plotar categorias; fora do log da pipeline
        logging.getLogger("matplotlib").setLevel(logging.WARNING)
        for handler in (logging.FileHandler(self.arquivo_log, mode="w", encoding="utf-8"),
                        logging.StreamHandler()):
            handler.setFormatter(formato)
            raiz.addHandler(handler)
