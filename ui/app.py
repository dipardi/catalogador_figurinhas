from __future__ import annotations
import threading
import queue
import time
import tkinter as tk
from tkinter import ttk, font as tkfont
import cv2
import numpy as np
from PIL import Image, ImageTk

from vision.preprocessor import melhorar_imagem, detectar_retangulo_figurinha, preparar_para_ocr
from vision.detector import DetectorYOLO, desenhar_objetos, desenhar_figurinha
from vision.ocr_engine import OCREngine
from vision.brasao_detector import DetectorBrasao
from matching.matcher import buscar_figurinha, ResultadoMatch
from database.db import incrementar_quantidade, get_session
from database.models import Figurinha
import config

# ─── Paleta ────────────────────────────────────────────────────────────────────
COR_FUNDO      = "#0d1117"
COR_PAINEL     = "#161b22"
COR_BORDA      = "#30363d"
COR_DESTAQUE   = "#238636"
COR_REPETIDA   = "#d29922"
COR_NOVA       = "#1f6feb"
COR_TEXTO      = "#e6edf3"
COR_TEXTO_SEC  = "#8b949e"
COR_ALERTA     = "#da3633"
FONTE_TITULO   = ("Segoe UI", 13, "bold")
FONTE_CAMPO    = ("Segoe UI", 11)
FONTE_VALOR    = ("Segoe UI", 11, "bold")
FONTE_STATUS   = ("Segoe UI", 14, "bold")
FONTE_PEQUENA  = ("Segoe UI", 9)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Catalogador de Figurinhas — Copa do Mundo")
        self.configure(bg=COR_FUNDO)
        self.resizable(False, False)

        # Estado interno
        self._fila: queue.Queue = queue.Queue(maxsize=2)
        self._ultima_ocr = 0.0
        self._ultimo_resultado: ResultadoMatch | None = None
        self._bbox_figurinha: tuple | None = None
        self._objetos_yolo: list[dict] = []
        self._rodando = True
        self._figurinha_confirmada = False
        self._contador_frames = 0
        self._yolo_rodando = False  # evita disparar múltiplas threads YOLO ao mesmo tempo

        self._yolo = DetectorYOLO()
        self._ocr = OCREngine()
        self._brasao = DetectorBrasao()

        self._construir_ui()
        self._inicializar_modelos()

    # ── Construção da interface ──────────────────────────────────────────────

    def _construir_ui(self) -> None:
        # Cabeçalho
        cabecalho = tk.Frame(self, bg=COR_FUNDO)
        cabecalho.pack(fill="x", padx=12, pady=(10, 4))
        tk.Label(
            cabecalho,
            text="⚽  Catalogador de Figurinhas Panini — Copa do Mundo",
            bg=COR_FUNDO, fg=COR_TEXTO,
            font=("Segoe UI", 15, "bold"),
        ).pack(side="left")

        # Layout principal: câmera | painel info
        corpo = tk.Frame(self, bg=COR_FUNDO)
        corpo.pack(padx=12, pady=4)

        # Câmera
        quadro_camera = tk.Frame(corpo, bg=COR_BORDA, bd=1, relief="flat")
        quadro_camera.pack(side="left", padx=(0, 8))
        self._label_camera = tk.Label(quadro_camera, bg="black")
        self._label_camera.pack()

        # Painel lateral
        painel = tk.Frame(corpo, bg=COR_PAINEL, width=300)
        painel.pack(side="left", fill="y")
        painel.pack_propagate(False)

        # ── Status de identificação
        self._frame_status = tk.Frame(painel, bg=COR_PAINEL)
        self._frame_status.pack(fill="x", padx=12, pady=(14, 8))

        self._label_status = tk.Label(
            self._frame_status,
            text="Aguardando figurinha...",
            bg=COR_PAINEL, fg=COR_TEXTO_SEC,
            font=FONTE_STATUS, wraplength=275, justify="center",
        )
        self._label_status.pack()

        self._label_confianca = tk.Label(
            self._frame_status, text="",
            bg=COR_PAINEL, fg=COR_TEXTO_SEC, font=FONTE_PEQUENA,
        )
        self._label_confianca.pack()

        ttk.Separator(painel, orient="horizontal").pack(fill="x", padx=8, pady=6)

        # ── Campos de informação
        self._campos: dict[str, tk.Label] = {}
        linhas = [
            ("Código",     "codigo"),
            ("Jogador",    "nome"),
            ("País",       "pais"),
            ("Clube",      "clube"),
            ("Posição",    "posicao"),
            ("Idade",      "idade"),
            ("Altura",     "altura"),
            ("Quantidade", "quantidade"),
        ]

        grid = tk.Frame(painel, bg=COR_PAINEL)
        grid.pack(fill="x", padx=12)

        for i, (rotulo, chave) in enumerate(linhas):
            tk.Label(
                grid, text=f"{rotulo}:", bg=COR_PAINEL,
                fg=COR_TEXTO_SEC, font=FONTE_CAMPO, anchor="w",
            ).grid(row=i, column=0, sticky="w", pady=3)

            lbl = tk.Label(
                grid, text="—", bg=COR_PAINEL,
                fg=COR_TEXTO, font=FONTE_VALOR, anchor="w",
            )
            lbl.grid(row=i, column=1, sticky="w", padx=(8, 0), pady=3)
            self._campos[chave] = lbl

        ttk.Separator(painel, orient="horizontal").pack(fill="x", padx=8, pady=10)

        # ── Botões
        frame_botoes = tk.Frame(painel, bg=COR_PAINEL)
        frame_botoes.pack(fill="x", padx=12, pady=(0, 8))

        self._btn_registrar = tk.Button(
            frame_botoes,
            text="✅  Registrar Figurinha",
            bg=COR_DESTAQUE, fg="white",
            font=FONTE_CAMPO, relief="flat",
            padx=10, pady=6, cursor="hand2",
            command=self._registrar_figurinha,
            state="disabled",
        )
        self._btn_registrar.pack(fill="x", pady=(0, 6))

        tk.Button(
            frame_botoes,
            text="🔄  Limpar",
            bg=COR_PAINEL, fg=COR_TEXTO_SEC,
            font=FONTE_PEQUENA, relief="flat",
            padx=6, pady=4, cursor="hand2",
            command=self._limpar_painel,
        ).pack(fill="x")

        # ── Objetos detectados
        ttk.Separator(painel, orient="horizontal").pack(fill="x", padx=8, pady=8)
        tk.Label(
            painel, text="Objetos detectados (YOLO):",
            bg=COR_PAINEL, fg=COR_TEXTO_SEC, font=FONTE_PEQUENA,
        ).pack(anchor="w", padx=12)

        self._label_objetos = tk.Label(
            painel, text="—",
            bg=COR_PAINEL, fg=COR_TEXTO, font=FONTE_PEQUENA,
            wraplength=275, justify="left",
        )
        self._label_objetos.pack(anchor="w", padx=12, pady=(2, 10))

        # ── Barra inferior
        barra = tk.Frame(self, bg=COR_BORDA, height=1)
        barra.pack(fill="x")
        self._label_rodape = tk.Label(
            self, text="Iniciando modelos de IA...",
            bg=COR_FUNDO, fg=COR_TEXTO_SEC, font=FONTE_PEQUENA,
        )
        self._label_rodape.pack(pady=4)

    # ── Inicialização dos modelos (thread separada) ──────────────────────────

    def _inicializar_modelos(self) -> None:
        def _carregar():
            self._atualizar_rodape("Carregando YOLO...")
            self._yolo.carregar()
            self._atualizar_rodape("Carregando EasyOCR (pode demorar ~30s na primeira vez)...")
            self._ocr.carregar()
            self._brasao.carregar()
            self._atualizar_rodape("Modelos prontos. Iniciando câmera...")
            threading.Thread(target=self._loop_camera, daemon=True).start()
            self.after(30, self._atualizar_frame)

        threading.Thread(target=_carregar, daemon=True).start()

    # ── Loop de câmera (thread de captura) ──────────────────────────────────

    def _loop_camera(self) -> None:
        # Para usar câmera do celular (IP Webcam): troque 0 pelo IP do app
        # Exemplo: cap = cv2.VideoCapture("http://192.168.1.100:8080/video")
        cap = cv2.VideoCapture("http://192.168.1.100:8080/video")
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # sempre pega o frame mais recente, descarta fila
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)

        if not cap.isOpened():
            self._atualizar_rodape("ERRO: Câmera não encontrada.")
            return

        while self._rodando:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.05)
                continue

            self._contador_frames += 1
            frame_melhorado = melhorar_imagem(frame)

            # YOLO em thread separada a cada 15 frames — não bloqueia a câmera
            if self._contador_frames % 15 == 0 and not self._yolo_rodando:
                self._yolo_rodando = True
                threading.Thread(
                    target=self._executar_yolo,
                    args=(frame_melhorado.copy(),),
                    daemon=True,
                ).start()

            # Detecção do retângulo da figurinha
            recorte, bbox = detectar_retangulo_figurinha(frame_melhorado)
            self._bbox_figurinha = bbox

            # OCR periódico — para se já identificou com confiança Alta
            agora = time.time()
            ja_identificou = (
                self._ultimo_resultado is not None
                and self._ultimo_resultado.identificado
                and self._ultimo_resultado.confianca == "Alta"
            )
            if recorte is not None and not ja_identificou and (agora - self._ultima_ocr) >= config.OCR_INTERVAL:
                self._ultima_ocr = agora
                threading.Thread(
                    target=self._executar_ocr,
                    args=(recorte.copy(),),
                    daemon=True,
                ).start()

            # Desenha anotações no frame
            frame_anotado = frame_melhorado.copy()
            frame_anotado = desenhar_objetos(frame_anotado, self._objetos_yolo)
            if bbox is not None:
                frame_anotado = desenhar_figurinha(
                    frame_anotado, bbox,
                    identificada=self._ultimo_resultado is not None
                                 and self._ultimo_resultado.identificado,
                )

            # Sem nada detectado → mensagem
            if bbox is None and not self._objetos_yolo:
                self._atualizar_rodape("Nenhum objeto identificado. Posicione uma figurinha ou objeto.")

            # Envia frame para a fila da UI
            if not self._fila.full():
                self._fila.put_nowait(frame_anotado)

        cap.release()

    def _executar_yolo(self, frame: np.ndarray) -> None:
        try:
            self._objetos_yolo = self._yolo.detectar(frame)
        finally:
            self._yolo_rodando = False

    def _executar_ocr(self, recorte: np.ndarray) -> None:
        # Tenta primeiro identificar como brasão (sem OCR)
        sigla, score_brasao = self._brasao.detectar(recorte)
        if sigla:
            codigo_brasao = f"{sigla}_01"
            from database.db import get_session
            from database.models import Figurinha as Fig
            with get_session() as s:
                fig = s.query(Fig).filter(Fig.codigo == codigo_brasao).first()
                if fig:
                    from matching.matcher import ResultadoMatch
                    resultado = ResultadoMatch(figurinha=fig, score=score_brasao * 100)
                    self._ultimo_resultado = resultado
                    self.after(0, self._exibir_resultado, resultado)
                    print(f"[BRASÃO] {fig.pais} detectado (score: {score_brasao:.2f})")
                    return

        preparado = preparar_para_ocr(recorte)
        textos = self._ocr.extrair_texto(preparado)

        if not textos:
            return

        resultado = buscar_figurinha(textos)
        if resultado and resultado.identificado:
            # Só loga e atualiza UI se for uma figurinha diferente da última
            ultima = self._ultimo_resultado
            if ultima is None or ultima.figurinha.codigo != resultado.figurinha.codigo:
                self._ultimo_resultado = resultado
                self.after(0, self._exibir_resultado, resultado)
                print(f"\n{'─'*50}")
                print(f"  FIGURINHA IDENTIFICADA")
                print(f"  Código   : {resultado.figurinha.codigo}")
                print(f"  Nome     : {resultado.figurinha.nome}")
                print(f"  Score    : {resultado.score:.1f}/100  [{resultado.confianca}]")
                print(f"{'─'*50}")
            else:
                self._ultimo_resultado = resultado  # atualiza score silenciosamente
        elif resultado and resultado.nao_catalogada:
            self.after(0, self._exibir_nao_catalogada, textos)
        else:
            self.after(0, self._exibir_nao_identificado, textos)

    # ── Atualização da UI ────────────────────────────────────────────────────

    def _atualizar_frame(self) -> None:
        try:
            frame = self._fila.get_nowait()
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            # Reduz para caber na tela (640x480 exibição)
            img = img.resize((640, 480), Image.LANCZOS)
            foto = ImageTk.PhotoImage(image=img)
            self._label_camera.config(image=foto)
            self._label_camera.image = foto  # evita GC

            # Atualiza label de objetos
            if self._objetos_yolo:
                nomes = list({o["label"] for o in self._objetos_yolo})
                self._label_objetos.config(text=", ".join(nomes))
                self._atualizar_rodape(f"YOLO: {len(self._objetos_yolo)} objeto(s) detectado(s).")
            else:
                self._label_objetos.config(text="—")

        except queue.Empty:
            pass

        if self._rodando:
            self.after(33, self._atualizar_frame)  # ~30 fps

    def _exibir_resultado(self, resultado: ResultadoMatch) -> None:
        # Relê a quantidade atual do banco antes de exibir
        with get_session() as s:
            fig_atual = s.query(Figurinha).filter(
                Figurinha.codigo == resultado.figurinha.codigo
            ).first()
            if fig_atual:
                resultado.figurinha.quantidade = fig_atual.quantidade

        fig = resultado.figurinha
        self._figurinha_confirmada = False

        cor_status = COR_NOVA if fig.quantidade == 0 else COR_REPETIDA
        status_texto = "🆕 FIGURINHA NOVA!" if fig.quantidade == 0 else f"🔁 REPETIDA ({fig.quantidade}x)"

        self._label_status.config(text=status_texto, fg=cor_status)
        self._label_confianca.config(
            text=f"Confiança: {resultado.confianca} ({resultado.score:.0f}/100)"
        )

        self._campos["codigo"].config(text=fig.codigo)
        self._campos["nome"].config(text=fig.nome)
        self._campos["pais"].config(text=f"{fig.pais}  ({fig.sigla})")
        self._campos["clube"].config(text=fig.clube or "—")
        self._campos["posicao"].config(text=fig.posicao or "—")
        self._campos["idade"].config(text=f"{fig.idade} anos" if fig.idade else "—")
        self._campos["altura"].config(text=fig.altura or "—")
        self._campos["quantidade"].config(
            text=str(fig.quantidade),
            fg=COR_REPETIDA if fig.quantidade > 1 else COR_TEXTO,
        )

        self._btn_registrar.config(state="normal")
        self._atualizar_rodape(f"Identificado: {fig.nome} | {fig.pais}")

    def _exibir_nao_identificado(self, textos: list[str]) -> None:
        if self._ultimo_resultado is not None:
            return
        self._label_status.config(
            text="Figurinha não reconhecida", fg=COR_ALERTA
        )
        self._label_confianca.config(
            text=f"Texto lido: {' | '.join(textos[:3])}"
        )
        print(f"[OCR] Texto extraído sem correspondência: {textos}")

    def _exibir_nao_catalogada(self, textos: list[str]) -> None:
        if self._ultimo_resultado is not None:
            return
        self._label_status.config(
            text="⚠️ Figurinha não catalogada", fg=COR_REPETIDA
        )
        self._label_confianca.config(
            text="Jogador não está no banco de dados"
        )
        for lbl in self._campos.values():
            lbl.config(text="—", fg=COR_TEXTO)
        self._btn_registrar.config(state="disabled")
        self._atualizar_rodape("Figurinha detectada mas não catalogada no sistema.")
        print(f"[OCR] Figurinha não catalogada. Texto lido: {textos}")

    def _registrar_figurinha(self) -> None:
        if self._ultimo_resultado is None or not self._ultimo_resultado.identificado:
            return

        codigo = self._ultimo_resultado.figurinha.codigo
        fig_atualizada = incrementar_quantidade(codigo)
        if fig_atualizada:
            self._ultimo_resultado.figurinha.quantidade = fig_atualizada.quantidade
            self._campos["quantidade"].config(text=str(fig_atualizada.quantidade))
            status = fig_atualizada.status
            self._label_status.config(
                text=f"✅ Registrada! {status}", fg=COR_DESTAQUE
            )
            self._atualizar_rodape(f"Quantidade atualizada: {fig_atualizada.nome} → {fig_atualizada.quantidade}x")
            print(f"[DB] {fig_atualizada.nome} registrada. Total: {fig_atualizada.quantidade}")

    def _limpar_painel(self) -> None:
        self._ultimo_resultado = None
        self._label_status.config(text="Aguardando figurinha...", fg=COR_TEXTO_SEC)
        self._label_confianca.config(text="")
        for chave, lbl in self._campos.items():
            lbl.config(text="—", fg=COR_TEXTO)
        self._btn_registrar.config(state="disabled")

    def _atualizar_rodape(self, texto: str) -> None:
        self.after(0, lambda: self._label_rodape.config(text=texto))

    # ── Encerramento ─────────────────────────────────────────────────────────

    def fechar(self) -> None:
        self._rodando = False
        self.after(200, self.destroy)
