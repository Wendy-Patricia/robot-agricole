#!/usr/bin/env python3
"""
Robot seguidor de linha - Raspberry Pi 5 + OpenCV + webcam USB
Usa open_motors() de robot/navigation/motors.py (drive(left, right), 0.0 a 1.0).

Correr a partir da raiz do projeto:
  python3 -m robot.navigation.line_follower              # com motores
  python3 -m robot.navigation.line_follower --dry-run    # so visao
  python3 -m robot.navigation.line_follower --debug      # janelas (precisa de ecra)
  python3 -m robot.navigation.line_follower --white-line # linha branca
  python3 -m robot.navigation.line_follower --stream     # video no browser do PC
  python3 -m robot.navigation.line_follower --cam 1      # outro indice de webcam
  python3 -m robot.navigation.line_follower --thresh 60   # limiar fixo da linha escura
  python3 -m robot.navigation.line_follower --csi        # camara CSI
"""

import argparse
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import time
from collections import deque
from contextlib import nullcontext

import cv2
import numpy as np

from robot.navigation.motors import open_motors

# ----------------------------- CONFIGURACAO ---------------------------------

FRAME_W, FRAME_H = 320, 240
ROI_TOP = int(FRAME_H * 0.40)
ROI_BOTTOM = FRAME_H
MIN_AREA = 150

# Controlo: t em [-1, 1] (negativo = virar esquerda, positivo = virar direita)
#   t = KP * erro_perto + KH * (erro_longe - erro_perto)
# KH usa a linha mais a frente (look-ahead) para antecipar curvas/arcos.
KP = 1.0
KH = 0.8
SMOOTH = 0.6             # 0..1: maior = reage mais depressa, menor = mais suave
N_BANDS = 3              # faixas horizontais da ROI (de cima para baixo)
MIN_BAND_PIXELS = 60     # pixels minimos de linha para contar uma faixa
THRESH = None            # None = automatico; ou um numero (ex. 60) com --thresh

# Velocidades (0.0 a 1.0). As rodas ficam speed*(1+t) e speed*(1-t).
BASE_SPEED = 0.22
MIN_SPEED = 0.15         # velocidade minima em curvas
SLOW_K = 0.5             # quanto abranda quando a linha curva (0 = nunca)
MAX_SPEED = 0.8
SEARCH_SPEED = 0.22      # roda externa ao procurar a linha (pivot)

# Perda de linha
HOLD_TIME = 0.4          # s a manter o ultimo comando quando perde a linha
LOST_TIMEOUT = 3.0       # s ate parar de vez

# Registo de diagnostico: erro alto durante muito tempo = algo esta mal
STUCK_POS = 0.35         # |pos| acima disto ...
STUCK_TIME = 1.5         # ... durante estes segundos grava imagem "preso.jpg"


# ------------------------------- CAMARA -------------------------------------

class Camera:
    """USB: thread a ler sempre a frame mais recente (sem buffer/atraso)."""

    def __init__(self, use_usb=True, index=0):
        self.use_usb = use_usb
        if use_usb:
            self.cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
            if not self.cap.isOpened():
                raise RuntimeError(
                    f"Nao consegui abrir a webcam no indice {index}. "
                    "Verifica com: ls /dev/video*  (e tenta --cam 1, 2...)"
                )
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_W)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            self._lock = threading.Lock()
            self._frame = None
            self._new = False
            self._running = True
            self._thread = threading.Thread(target=self._reader, daemon=True)
            self._thread.start()
            time.sleep(0.5)
        else:
            from picamera2 import Picamera2
            self.cam = Picamera2()
            cfg = self.cam.create_video_configuration(
                main={"size": (FRAME_W, FRAME_H), "format": "RGB888"},
                controls={"FrameRate": 60},
            )
            self.cam.configure(cfg)
            self.cam.start()
            time.sleep(0.5)

    def _reader(self):
        while self._running:
            ok, frame = self.cap.read()
            if not ok:
                time.sleep(0.01)
                continue
            if frame.shape[1] != FRAME_W or frame.shape[0] != FRAME_H:
                frame = cv2.resize(frame, (FRAME_W, FRAME_H))
            with self._lock:
                self._frame = frame
                self._new = True

    def read(self):
        """Devolve a frame mais recente, ou None se ainda nao ha uma nova."""
        if not self.use_usb:
            return self.cam.capture_array()
        with self._lock:
            if not self._new:
                frame = None
            else:
                frame = self._frame.copy()
                self._new = False
        if frame is None:
            time.sleep(0.002)
        return frame

    def close(self):
        if self.use_usb:
            self._running = False
            self._thread.join(timeout=1.0)
            self.cap.release()
        else:
            self.cam.stop()


# ------------------------------ STREAM (MJPEG) ------------------------------

class StreamServer:
    """Servidor HTTP minimo que transmite a imagem de debug como MJPEG."""

    PAGE = (b'<html><head><title>Robot</title></head>'
            b'<body style="margin:0;background:#111">'
            b'<img src="/stream.mjpg" style="max-width:100%;width:640px">'
            b'</body></html>')

    def __init__(self, port=8080):
        self.jpg = None
        self.cond = threading.Condition()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path == "/":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html")
                    self.send_header("Content-Length", str(len(outer.PAGE)))
                    self.end_headers()
                    self.wfile.write(outer.PAGE)
                elif self.path.startswith("/stream.mjpg"):
                    self.send_response(200)
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Content-Type",
                                     "multipart/x-mixed-replace; boundary=frame")
                    self.end_headers()
                    try:
                        while True:
                            with outer.cond:
                                outer.cond.wait(timeout=2)
                                jpg = outer.jpg
                            if jpg is None:
                                continue
                            self.wfile.write(
                                b"--frame\r\nContent-Type: image/jpeg\r\n"
                                b"Content-Length: %d\r\n\r\n" % len(jpg))
                            self.wfile.write(jpg)
                            self.wfile.write(b"\r\n")
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                else:
                    self.send_error(404)

        self.httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        self.httpd.daemon_threads = True
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def push(self, img):
        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
        if ok:
            with self.cond:
                self.jpg = buf.tobytes()
                self.cond.notify_all()

    def close(self):
        self.httpd.shutdown()


# ------------------------------- VISAO --------------------------------------

def find_threshold(gray):
    """
    Limiar para linha ESCURA. Comeca com Otsu; enquanto os pixeis escuros ainda
    tiverem tons bem diferentes (sombra, madeira, linha preta), volta a separar e
    fica com o grupo mais escuro. Para quando so resta um tom (a linha).
    """
    t, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    for _ in range(3):
        dark = gray[gray < t]
        if dark.size < 200:
            break
        t2, _ = cv2.threshold(dark.reshape(-1, 1), 0, 255,
                              cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        lo, hi = dark[dark < t2], dark[dark >= t2]
        if lo.size > 100 and hi.size > 100 and hi.mean() - lo.mean() > 15:
            t = t2
        else:
            break
    return t


def detect_line(frame, white_line=False, debug=False, thresh=None):
    """
    Devolve (pos_err, head_err, mask).
      pos_err : erro lateral da linha na faixa mais PERTO do robot, em [-1, 1]
      head_err: (erro da faixa mais LONGE) - (erro da faixa perto): curvatura
    pos_err None se nao ha linha.
    """
    roi = frame[ROI_TOP:ROI_BOTTOM, :]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)

    if thresh is not None:
        mode = cv2.THRESH_BINARY if white_line else cv2.THRESH_BINARY_INV
        _, mask = cv2.threshold(gray, thresh, 255, mode)
    elif white_line:
        _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    else:
        t = find_threshold(gray)
        _, mask = cv2.threshold(gray, t, 255, cv2.THRESH_BINARY_INV)

    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = [c for c in contours if cv2.contourArea(c) >= MIN_AREA]
    if not contours:
        return None, None, mask

    # Entre os contornos grandes, escolhe o mais escuro (a linha e o mais preto;
    # madeira, sombras e bordas sao mais claras).
    biggest = max(cv2.contourArea(c) for c in contours)
    candidates = [c for c in contours if cv2.contourArea(c) >= 0.3 * biggest]

    def darkness(c):
        m = np.zeros_like(mask)
        cv2.drawContours(m, [c], -1, 255, -1)
        mean = cv2.mean(gray, mask=m)[0]
        return -mean if white_line else mean      # menor = mais escuro

    c = min(candidates, key=darkness)
    clean = np.zeros_like(mask)
    cv2.drawContours(clean, [c], -1, 255, -1)

    # Centroide da linha em cada faixa horizontal (0 = topo/longe)
    h = clean.shape[0]
    half = FRAME_W / 2
    found = []   # (cx, cy)
    for i in range(N_BANDS):
        y0, y1 = i * h // N_BANDS, (i + 1) * h // N_BANDS
        m = cv2.moments(clean[y0:y1, :], binaryImage=True)
        if m["m00"] >= MIN_BAND_PIXELS:
            found.append((m["m10"] / m["m00"], (y0 + y1) // 2))
    if not found:
        return None, None, mask

    near_cx, near_cy = found[-1]     # faixa mais baixa com linha
    far_cx, far_cy = found[0]        # faixa mais alta com linha
    pos_err = (near_cx - half) / half
    far_err = (far_cx - half) / half
    head_err = (far_err - pos_err) if len(found) > 1 else 0.0

    if debug:
        cv2.drawContours(roi, [c], -1, (0, 255, 0), 2)
        for cx, cy in found:
            cv2.circle(roi, (int(cx), int(cy)), 4, (255, 0, 255), -1)
        cv2.circle(roi, (int(near_cx), int(near_cy)), 7, (0, 0, 255), -1)
        cv2.circle(roi, (int(far_cx), int(far_cy)), 7, (255, 255, 0), -1)
        cv2.line(roi, (FRAME_W // 2, 0), (FRAME_W // 2, roi.shape[0]), (255, 0, 0), 1)

    return pos_err, head_err, mask


def clamp01(v, vmax=1.0):
    """O drive() so aceita 0..1 (so anda para a frente)."""
    return max(0.0, min(vmax, v))


def save_composite(path, frame, mask, label):
    """Grava frame anotada + mascara (para ver porque a linha se perdeu)."""
    img = frame.copy()
    cv2.putText(img, label, (5, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    cv2.imwrite(path, np.vstack([img, cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)]))


# ------------------------------- PRINCIPAL ----------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--white-line", action="store_true")
    ap.add_argument("--csi", action="store_true", help="camara CSI em vez de USB")
    ap.add_argument("--stream", action="store_true",
                    help="transmite o video no browser (http://IP:8080)")
    ap.add_argument("--port", type=int, default=8080, help="porta do --stream")
    ap.add_argument("--cam", type=int, default=0, help="indice da webcam USB")
    ap.add_argument("--thresh", type=int, default=THRESH,
                    help="limiar fixo 0-255 (por defeito automatico)")
    args = ap.parse_args()

    cam = Camera(use_usb=not args.csi, index=args.cam)
    motors_ctx = nullcontext(lambda l, r: None) if args.dry_run else open_motors()

    stream = StreamServer(args.port) if args.stream else None
    if stream:
        print(f"Video em http://<IP-do-Pi>:{args.port}  (hostname -I mostra o IP)")
    last_stream = 0.0

    seen_line = False        # so procura/pivota depois de ter visto a linha
    s_pos = s_head = 0.0     # valores suavizados
    last_t = 0.0             # ultima direcao de viragem conhecida
    last_cmd = (0.0, 0.0)
    lost_since = None
    last_print = 0.0

    history = deque(maxlen=60)   # ultimos estados, para analisar quando perde a linha
    last_seen = None             # (frame, mask) da ultima vez que viu a linha
    dumped = False
    stuck_since = None
    stuck_dumped = False
    t0 = time.monotonic()

    print("A correr. Ctrl+C para parar.")
    try:
        with motors_ctx as drive:
            while True:
                frame = cam.read()
                if frame is None:
                    continue

                pos, head, mask = detect_line(
                    frame, args.white_line, True, args.thresh)
                now = time.monotonic()

                if pos is not None:
                    if lost_since is not None or not seen_line:
                        s_pos, s_head = pos, head
                    else:
                        s_pos = SMOOTH * pos + (1 - SMOOTH) * s_pos
                        s_head = SMOOTH * head + (1 - SMOOTH) * s_head
                    seen_line = True
                    lost_since = None
                    dumped = False
                    last_seen = (frame, mask)
                    if abs(s_pos) > STUCK_POS:
                        if stuck_since is None:
                            stuck_since = now
                    else:
                        stuck_since = None
                        stuck_dumped = False

                    t = KP * s_pos + KH * s_head
                    t = max(-1.0, min(1.0, t))
                    last_t = t

                    speed = BASE_SPEED * (1.0 - SLOW_K * min(abs(s_head), 1.0))
                    speed = max(MIN_SPEED, speed)
                    left = clamp01(speed * (1 + t), MAX_SPEED)
                    right = clamp01(speed * (1 - t), MAX_SPEED)
                    last_cmd = (left, right)
                    drive(left, right)
                    state = (f"SEGUIR pos={s_pos:+.2f} curva={s_head:+.2f} "
                             f"t={t:+.2f} L={left:.2f} R={right:.2f}")
                else:
                    if lost_since is None:
                        lost_since = now
                    lost_for = now - lost_since

                    if not seen_line:
                        drive(0, 0)
                        state = "A ESPERAR LINHA"
                    elif lost_for < HOLD_TIME:
                        drive(*last_cmd)             # perda curta: continua
                        state = "MANTER"
                    elif lost_for > LOST_TIMEOUT:
                        drive(0, 0)
                        state = "PARADO (linha perdida)"
                    elif last_t >= 0:
                        drive(SEARCH_SPEED, 0)       # vira a direita
                        state = "PROCURAR (direita)"
                    else:
                        drive(0, SEARCH_SPEED)       # vira a esquerda
                        state = "PROCURAR (esquerda)"

                history.append(f"{now - t0:7.2f}s {state}")
                reason = None
                if state.startswith("PROCURAR") and not dumped:
                    dumped = True
                    reason = "LINHA PERDIDA"
                elif (stuck_since is not None and not stuck_dumped
                      and now - stuck_since > STUCK_TIME):
                    stuck_dumped = True
                    reason = f"ERRO ALTO (|pos|>{STUCK_POS}) HA {STUCK_TIME}s"
                if reason:
                    print(f"\n=== {reason}: ultimos estados ===")
                    print("\n".join(list(history)[-40:]))
                    if reason == "LINHA PERDIDA":
                        print("=== imagens: perdeu_antes.jpg / perdeu_agora.jpg ===\n")
                        if last_seen is not None:
                            save_composite("perdeu_antes.jpg", *last_seen,
                                           "ULTIMA COM LINHA")
                        save_composite("perdeu_agora.jpg", frame, mask, "SEM LINHA")
                    else:
                        print("=== imagem: preso.jpg ===\n")
                        save_composite("preso.jpg", frame, mask, "ERRO ALTO")

                if stream and now - last_stream > 0.1:     # ~10 fps
                    cv2.putText(frame, state[:44], (5, 15), cv2.FONT_HERSHEY_SIMPLEX,
                                0.4, (0, 255, 255), 1)
                    stream.push(np.vstack([frame, cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)]))
                    last_stream = now

                if args.debug:
                    cv2.putText(frame, state[:44], (5, 15), cv2.FONT_HERSHEY_SIMPLEX,
                                0.4, (0, 255, 255), 1)
                    cv2.imshow("frame", frame)
                    cv2.imshow("mask", mask)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
                elif now - last_print > 0.1:
                    print(state)
                    last_print = now
    except KeyboardInterrupt:
        pass
    finally:
        if stream:
            stream.close()
        cam.close()
        cv2.destroyAllWindows()
        print("\nTerminado.")


if __name__ == "__main__":
    main()