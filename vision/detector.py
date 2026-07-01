from __future__ import annotations
import cv2
import numpy as np
from ultralytics import YOLO
import config


class DetectorYOLO:
    """Detecta objetos cotidianos usando YOLOv8 pré-treinado no COCO."""

    def __init__(self) -> None:
        self._model: YOLO | None = None

    def carregar(self) -> None:
        self._model = YOLO(config.YOLO_MODEL)
        print("YOLO carregado.")

    def detectar(self, frame: np.ndarray) -> list[dict]:
        """
        Retorna lista de objetos detectados.
        Cada item: {"label": str, "confianca": float, "bbox": (x1,y1,x2,y2)}
        """
        if self._model is None:
            return []

        resultados = self._model(
            frame,
            conf=config.YOLO_CONFIDENCE,
            verbose=False,
        )[0]

        objetos: list[dict] = []
        for box in resultados.boxes:
            label = resultados.names[int(box.cls)]
            if label not in config.RELEVANT_COCO_OBJECTS:
                continue
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            objetos.append({
                "label": label,
                "confianca": float(box.conf),
                "bbox": (x1, y1, x2, y2),
            })

        return objetos


def desenhar_objetos(frame: np.ndarray, objetos: list[dict]) -> np.ndarray:
    """Desenha bounding boxes azuis para objetos COCO no frame."""
    for obj in objetos:
        x1, y1, x2, y2 = obj["bbox"]
        label = f"{obj['label']} {obj['confianca']:.0%}"
        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 140, 0), 2)
        cv2.putText(frame, label, (x1, y1 - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 140, 0), 2)
    return frame


def desenhar_figurinha(
    frame: np.ndarray,
    bbox: tuple,
    identificada: bool,
) -> np.ndarray:
    """Desenha bounding box verde (identificada) ou amarelo (analisando)."""
    x, y, w, h = bbox
    cor = (0, 210, 0) if identificada else (0, 220, 220)
    label = "Figurinha" if identificada else "Analisando..."
    cv2.rectangle(frame, (x, y), (x + w, y + h), cor, 2)
    cv2.putText(frame, label, (x, y - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, cor, 2)
    return frame
