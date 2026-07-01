from __future__ import annotations
import cv2
import numpy as np
import os
import unicodedata

PASTA_BRASOES = os.path.join(os.path.dirname(os.path.dirname(__file__)), "brasoes")

MAPA_BRASOES = {
    "brasil":    "BRA",
    "argentina": "ARG",
    "alemanha":  "ALE",
    "colombia":  "COL",
    "croacia":   "CRO",
    "equador":   "ECU",
    "espanha":   "ESP",
    "franca":    "FRA",
    "holanda":   "HOL",
    "inglaterra":"ING",
    "marrocos":  "MAR",
    "mexico":    "MEX",
    "noruega":   "NOR",
    "portugal":  "POR",
    "uruguai":   "URU",
}

# Mínimo de pontos correspondentes para aceitar o match
MIN_MATCHES = 8


def _normalizar_nome(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


class DetectorBrasao:
    def __init__(self) -> None:
        # Guarda (keypoints, descriptors) de cada template
        self._referencias: dict[str, tuple] = {}
        self._orb = cv2.ORB_create(nfeatures=500)
        self._matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

    def carregar(self) -> None:
        arquivos_disponiveis: dict[str, str] = {}
        if os.path.exists(PASTA_BRASOES):
            for arquivo in os.listdir(PASTA_BRASOES):
                arquivos_disponiveis[_normalizar_nome(arquivo)] = os.path.join(PASTA_BRASOES, arquivo)

        carregados = 0
        for nome in MAPA_BRASOES:
            caminho = (arquivos_disponiveis.get(f"{nome}.jpg")
                       or arquivos_disponiveis.get(f"{nome}.jpeg")
                       or arquivos_disponiveis.get(f"{nome}.png"))
            if not caminho:
                continue
            img = cv2.imread(caminho, cv2.IMREAD_GRAYSCALE)
            if img is None:
                continue
            # Recorta a região central da foto onde fica o brasão
            h, w = img.shape[:2]
            margem_v = int(h * 0.15)
            margem_h = int(w * 0.15)
            recorte = img[margem_v:h - margem_v, margem_h:w - margem_h]
            recorte = cv2.resize(recorte, (200, 200))
            kp, des = self._orb.detectAndCompute(recorte, None)
            if des is not None and len(des) >= MIN_MATCHES:
                self._referencias[nome] = (kp, des)
                carregados += 1

        print(f"Brasões carregados: {carregados}/{len(MAPA_BRASOES)}")

    def detectar(self, frame: np.ndarray) -> tuple[str | None, float]:
        """
        Usa ORB + BFMatcher para identificar o brasão no frame.
        Retorna (sigla_da_selecao, score) ou (None, 0.0).
        """
        if not self._referencias:
            return None, 0.0

        cinza = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        cinza = cv2.resize(cinza, (200, 200))
        kp_frame, des_frame = self._orb.detectAndCompute(cinza, None)

        if des_frame is None or len(des_frame) < MIN_MATCHES:
            return None, 0.0

        melhor_nome = None
        melhor_score = 0.0

        for nome, (kp_ref, des_ref) in self._referencias.items():
            matches = self._matcher.match(des_frame, des_ref)
            if not matches:
                continue
            # Ordena por distância — quanto menor, melhor
            matches = sorted(matches, key=lambda m: m.distance)
            bons = [m for m in matches if m.distance < 60]
            score = len(bons) / max(len(des_ref), 1)
            if score > melhor_score:
                melhor_score = score
                melhor_nome = nome

        # Score normalizado: fraction de descritores que deram match bom
        LIMIAR = 0.08
        if melhor_score >= LIMIAR and melhor_nome is not None:
            return MAPA_BRASOES[melhor_nome], min(melhor_score * 5, 1.0)

        return None, melhor_score
