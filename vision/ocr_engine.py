from __future__ import annotations
import numpy as np
import easyocr


class OCREngine:
    def __init__(self) -> None:
        self._reader: easyocr.Reader | None = None

    def carregar(self) -> None:
        # Suporta português, espanhol, inglês e francês para cobrir os nomes
        self._reader = easyocr.Reader(["pt", "es", "en", "fr"], gpu=False, verbose=False)
        print("EasyOCR carregado.")

    def extrair_texto(self, imagem: np.ndarray) -> list[str]:
        """
        Retorna lista de strings de texto detectados na imagem,
        filtrados por confiança mínima.
        """
        if self._reader is None:
            return []

        resultados = self._reader.readtext(imagem, detail=1, paragraph=False)
        textos = [
            texto.strip()
            for (_, texto, confianca) in resultados
            if confianca >= 0.25 and len(texto.strip()) >= 2
        ]
        return textos

    def texto_completo(self, imagem: np.ndarray) -> str:
        """Retorna todo o texto extraído como uma única string."""
        partes = self.extrair_texto(imagem)
        return " ".join(partes)
