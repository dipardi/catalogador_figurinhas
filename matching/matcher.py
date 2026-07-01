from __future__ import annotations
import unicodedata
import re
from rapidfuzz import fuzz
from database.db import get_session
from database.models import Figurinha
import config


def _normalizar(texto: str) -> str:
    """Remove acentos, caixa e caracteres especiais."""
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return " ".join(texto.split())


def _pontuar(figurinha: Figurinha, texto_ocr_norm: str) -> float:
    """
    Combina múltiplos campos para gerar uma pontuação de 0-100.
    Pesos: nome (50%), país (30%), clube (20%).
    """
    nome_norm = _normalizar(figurinha.nome)
    pais_norm = _normalizar(figurinha.pais)
    clube_norm = _normalizar(figurinha.clube)
    sigla_norm = figurinha.sigla.lower()

    score_nome = fuzz.partial_ratio(nome_norm, texto_ocr_norm)
    score_pais = max(
        fuzz.partial_ratio(pais_norm, texto_ocr_norm),
        fuzz.partial_ratio(sigla_norm, texto_ocr_norm) * 0.9,
    )
    score_clube = fuzz.partial_ratio(clube_norm, texto_ocr_norm)

    return score_nome * 0.65 + score_pais * 0.20 + score_clube * 0.15


class ResultadoMatch:
    def __init__(self, figurinha: Figurinha, score: float, nao_catalogada: bool = False) -> None:
        self.figurinha = figurinha
        self.score = score
        self.nao_catalogada = nao_catalogada  # OCR leu texto mas não achou no banco

    @property
    def confianca(self) -> str:
        if self.score >= config.MATCH_THRESHOLD_HIGH:
            return "Alta"
        if self.score >= config.MATCH_THRESHOLD_MEDIUM:
            return "Média"
        return "Baixa"

    @property
    def identificado(self) -> bool:
        return self.score >= config.MATCH_THRESHOLD_MEDIUM and not self.nao_catalogada


def buscar_figurinha(textos_ocr: list[str]) -> ResultadoMatch | None:
    """
    Recebe lista de textos extraídos pelo OCR e tenta identificar
    a figurinha correspondente no banco de dados.
    """
    if not textos_ocr:
        return None

    texto_completo = _normalizar(" ".join(textos_ocr))

    if len(texto_completo) < 3:
        return None

    with get_session() as session:
        todas = session.query(Figurinha).all()
        if not todas:
            return None

        melhor: tuple[float, Figurinha] | None = None
        for fig in todas:
            score = _pontuar(fig, texto_completo)
            if melhor is None or score > melhor[0]:
                melhor = (score, fig)

    if melhor is None:
        return None

    score, fig = melhor

    # OCR leu algo mas score baixo demais = figurinha existe mas não está no banco
    if score < config.MATCH_THRESHOLD_MEDIUM and len(texto_completo) >= 6:
        return ResultadoMatch(figurinha=fig, score=score, nao_catalogada=True)

    return ResultadoMatch(figurinha=fig, score=score)
