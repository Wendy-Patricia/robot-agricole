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
  python3 -m robot.navigation.line_follower --csi        # camara CSI
"""

import argparse
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import time
from contextlib import nullcontext

import cv2
import numpy as np

from robot.navigation.motors import open_motors

# ----------------------------- CONFIGURACAO ---------------------------------

FRAME_W, FRAME_H = 320, 240
ROI_TOP = int(FRAME_H * 0.55)
ROI_BOTTOM = FRAME_H
MIN_AREA = 150

# Controlo
KP, KI, KD = 0.3, 0.0, 0.0
MAX_CORRECTION = 0.2     # limite da correcao diferencial entre rodas
SMOOTH = 0.6             # 0..1: maior = reage mais depressa, menor = mais suave

# Velocidades (0.0 a 1.0)
BASE_SPEED = 0.3
MAX_SPEED = 0.8
SEARCH_SPEED = 0.25      # roda externa ao procurar a linha (pivot)

# Perda de linha
HOLD_TIME = 0.4          # s a manter o ultimo comando quando perde a linha
LOST_TIMEOUT = 3.0       # s ate parar de vez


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

def detect_line(frame, white_line=False, debug=False):
    """Devolve (erro em [-1,1], cx, mask). erro None se nao ha linha."""
    roi = frame[ROI_TOP:ROI_BOTTOM, :]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)

    mode = cv2.THRESH_BINARY if white_line else cv2.THRESH_BINARY_INV
    _, mask = cv2.threshold(gray, 0, 255, mode + cv2.THRESH_OTSU)

    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = [c for c in contours if cv2.contourArea(c) >= MIN_AREA]
    if not contours:
        return None, None, mask

    c = max(contours, key=cv2.contourArea)
    m = cv2.moments(c)
    if m["m00"] == 0:
        return None, None, mask

    cx = int(m["m10"] / m["m00"])
    cy = int(m["m01"] / m["m00"])
    half = FRAME_W / 2
    error = (cx - half) / half

    if debug:
        cv2.drawContours(roi, [c], -1, (0, 255, 0), 2)
        cv2.circle(roi, (cx, cy), 6, (0, 0, 255), -1)
        cv2.line(roi, (FRAME_W // 2, 0), (FRAME_W // 2, roi.shape[0]), (255, 0, 0), 1)

    return error, cx, mask


# --------------------------------- PID --------------------------------------

class PID:
    def __init__(self, kp, ki, kd):
        self.kp, self.ki, self.kd = kp, ki, kd
        self.reset()

    def reset(self):
        self.integral = 0.0
        self.prev_error = 0.0
        self.prev_t = None

    def update(self, error):
        now = time.monotonic()
        dt = (now - self.prev_t) if self.prev_t else 0.0
        self.prev_t = now
        if dt > 0:
            self.integral = max(-1.0, min(1.0, self.integral + error * dt))
            deriv = (error - self.prev_error) / dt
        else:
            deriv = 0.0
        self.prev_error = error
        return self.kp * error + self.ki * self.integral + self.kd * deriv


def clamp01(v, vmax=1.0):
    """O drive() so aceita 0..1 (so anda para a frente)."""
    return max(0.0, min(vmax, v))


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
    args = ap.parse_args()

    cam = Camera(use_usb=not args.csi, index=args.cam)
    pid = PID(KP, KI, KD)
    motors_ctx = nullcontext(lambda l, r: None) if args.dry_run else open_motors()

    stream = StreamServer(args.port) if args.stream else None
    if stream:
        print(f"Video em http://<IP-do-Pi>:{args.port}  (hostname -I mostra o IP)")
    last_stream = 0.0

    seen_line = False        # so procura/pivota depois de ter visto a linha
    smoothed = 0.0
    last_error = 0.0
    last_cmd = (0.0, 0.0)
    lost_since = None
    last_print = 0.0

    print("A correr. Ctrl+C para parar.")
    try:
        with motors_ctx as drive:
            while True:
                frame = cam.read()
                if frame is None:
                    continue

                error, cx, mask = detect_line(frame, args.white_line, args.debug or args.stream)
                now = time.monotonic()

                if error is not None:
                    # Linha encontrada: segue com PID sobre o erro suavizado
                    if lost_since is not None or not seen_line:
                        smoothed = error
                    else:
                        smoothed = SMOOTH * error + (1 - SMOOTH) * smoothed
                    seen_line = True
                    lost_since = None
                    last_error = smoothed

                    correction = pid.update(smoothed)
                    correction = max(-MAX_CORRECTION, min(MAX_CORRECTION, correction))
                    speed = BASE_SPEED * (1.0 - 0.4 * min(abs(smoothed), 1.0))

                    left = clamp01(speed + correction, MAX_SPEED)
                    right = clamp01(speed - correction, MAX_SPEED)
                    last_cmd = (left, right)
                    drive(left, right)
                    state = f"SEGUIR err={smoothed:+.2f} L={left:.2f} R={right:.2f}"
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
                    else:
                        pid.reset()
                        if last_error >= 0:
                            drive(SEARCH_SPEED, 0)   # vira a direita
                            state = "PROCURAR (direita)"
                        else:
                            drive(0, SEARCH_SPEED)   # vira a esquerda
                            state = "PROCURAR (esquerda)"

                if stream and now - last_stream > 0.1:     # ~10 fps
                    cv2.putText(frame, state, (5, 15), cv2.FONT_HERSHEY_SIMPLEX,
                                0.45, (0, 255, 255), 1)
                    stream.push(np.vstack([frame, cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)]))
                    last_stream = now

                if args.debug:
                    cv2.putText(frame, state, (5, 15), cv2.FONT_HERSHEY_SIMPLEX,
                                0.45, (0, 255, 255), 1)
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