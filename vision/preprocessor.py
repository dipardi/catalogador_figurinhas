import cv2
import numpy as np


def melhorar_imagem(frame: np.ndarray) -> np.ndarray:
    """Leve ajuste de contraste — rápido o suficiente para rodar em tempo real."""
    return cv2.convertScaleAbs(frame, alpha=1.1, beta=10)


def detectar_retangulo_figurinha(frame: np.ndarray) -> tuple[np.ndarray | None, tuple | None]:
    """
    Detecta o retângulo da figurinha no frame.
    Retorna (recorte_da_figurinha, (x, y, w, h)) ou (None, None).
    """
    altura_frame, largura_frame = frame.shape[:2]
    area_frame = altura_frame * largura_frame

    cinza = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(cinza, (5, 5), 0)
    bordas = cv2.Canny(blur, 30, 100)
    bordas = cv2.dilate(bordas, None, iterations=2)

    contornos, _ = cv2.findContours(bordas, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contornos = sorted(contornos, key=cv2.contourArea, reverse=True)[:10]

    melhor = None
    melhor_area = 0

    for cnt in contornos:
        perimetro = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * perimetro, True)

        if len(approx) != 4:
            continue

        x, y, w, h = cv2.boundingRect(approx)
        area = w * h

        if area < 0.04 * area_frame or area > 0.85 * area_frame:
            continue

        proporcao = min(w, h) / max(w, h)
        if not (0.55 <= proporcao <= 0.92):
            continue

        if area > melhor_area:
            melhor_area = area
            melhor = (x, y, w, h)

    if melhor is None:
        return None, None

    x, y, w, h = melhor
    margem = 6
    x1 = max(0, x - margem)
    y1 = max(0, y - margem)
    x2 = min(largura_frame, x + w + margem)
    y2 = min(altura_frame, y + h + margem)

    recorte = frame[y1:y2, x1:x2]
    return recorte, (x, y, w, h)


def preparar_para_ocr(recorte: np.ndarray) -> np.ndarray:
    """Recorta só a faixa inferior da figurinha (onde fica nome/clube) e redimensiona."""
    h, w = recorte.shape[:2]

    # Pega só os 35% de baixo — onde ficam nome, data de nascimento e clube
    y_inicio = int(h * 0.65)
    faixa = recorte[y_inicio:h, 0:w]

    # Redimensiona para altura fixa para o OCR ter resolução suficiente
    altura_alvo = 300
    fh, fw = faixa.shape[:2]
    escala = altura_alvo / fh
    novo_w = int(fw * escala)
    redimensionado = cv2.resize(faixa, (novo_w, altura_alvo), interpolation=cv2.INTER_CUBIC)
    return redimensionado
