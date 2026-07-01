import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "figurinhas.db")

# Intervalo entre execuções do OCR (segundos)
OCR_INTERVAL = 2.0

# Detecção de retângulo da figurinha
STICKER_MIN_AREA = 12000
STICKER_ASPECT_MIN = 0.55
STICKER_ASPECT_MAX = 0.90

# Limiar de confiança para o match (0-100)
MATCH_THRESHOLD_HIGH = 82
MATCH_THRESHOLD_MEDIUM = 65

# YOLO
YOLO_MODEL = "yolov8n.pt"
YOLO_CONFIDENCE = 0.45

# Objetos COCO relevantes para exibir na tela
RELEVANT_COCO_OBJECTS = {
    "person", "pen", "cup", "bottle", "book", "scissors",
    "cell phone", "keyboard", "mouse", "remote", "clock",
    "backpack", "laptop", "chair", "potted plant", "vase",
    "pencil", "marker",
}

# Resolução da câmera
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
