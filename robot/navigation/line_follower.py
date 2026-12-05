#!/usr/bin/env python3
"""
Robot seguidor de linha - Raspberry Pi 5 + OpenCV
Usa open_motors() de motors.py (drive(left, right) com valores 0.0 a 1.0).

  python3 line_follower.py              # corre com motores
  python3 line_follower.py --dry-run    # so visao, sem motores
  python3 line_follower.py --debug      # mostra janelas (precisa de ecra)
  python3 line_follower.py --white-line # linha branca em fundo escuro
  python3 line_follower.py --cam 1      # outro indice de webcam (por defeito 0)
  python3 line_follower.py --csi        # camara CSI (Picamera2) em vez de USB
"""

import argparse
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

KP, KI, KD = 0.9, 0.0, 0.25

BASE_SPEED = 0.45
MAX_SPEED = 0.8
SEARCH_SPEED = 0.35      # roda externa ao procurar a linha (pivot)
LOST_TIMEOUT = 3.0       # segundos a procurar antes de parar


# ------------------------------- CAMARA -------------------------------------

class Camera:
    def __init__(self, use_usb=True, index=0):
        self.use_usb = use_usb
        if use_usb:
            self.cap = cv2.VideoCapture(index, cv2.CAP_V4L2)
            if not self.cap.isOpened():
                raise RuntimeError(
                    f"Nao consegui abrir a webcam no indice {index}. "
                    "Verifica com: ls /dev/video*  (e tenta --cam 1, 2...)"
                )
            # MJPG da mais FPS que o formato por defeito (YUYV) em USB
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_W)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # menos latencia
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

    def read(self):
        if self.use_usb:
            ok, frame = self.cap.read()
            if not ok:
                return None
            if frame.shape[1] != FRAME_W or frame.shape[0] != FRAME_H:
                frame = cv2.resize(frame, (FRAME_W, FRAME_H))
            return frame
        return self.cam.capture_array()

    def close(self):
        if self.use_usb:
            self.cap.release()
        else:
            self.cam.stop()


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
    ap.add_argument("--csi", action="store_true", help="usa camara CSI em vez de USB")
    ap.add_argument("--cam", type=int, default=0, help="indice da webcam USB")
    args = ap.parse_args()

    cam = Camera(use_usb=not args.csi, index=args.cam)
    pid = PID(KP, KI, KD)
    motors_ctx = nullcontext(lambda l, r: None) if args.dry_run else open_motors()

    last_error = 0.0
    lost_since = None

    print("A correr. Ctrl+C para parar.")
    try:
        with motors_ctx as drive:
            while True:
                frame = cam.read()
                if frame is None:
                    continue

                error, cx, mask = detect_line(frame, args.white_line, args.debug)

                if error is not None:
                    # Linha encontrada: segue com PID
                    lost_since = None
                    last_error = error
                    correction = pid.update(error)
                    speed = BASE_SPEED * (1.0 - 0.5 * min(abs(error), 1.0))

                    left = clamp01(speed + correction, MAX_SPEED)
                    right = clamp01(speed - correction, MAX_SPEED)
                    drive(left, right)
                    state = f"SEGUIR err={error:+.2f} L={left:.2f} R={right:.2f}"
                else:
                    # Linha perdida: pivot para o lado onde a viu por ultimo
                    pid.reset()
                    if lost_since is None:
                        lost_since = time.monotonic()

                    if time.monotonic() - lost_since > LOST_TIMEOUT:
                        drive(0, 0)
                        state = "PARADO (linha perdida)"
                    elif last_error >= 0:
                        drive(SEARCH_SPEED, 0)   # vira a direita
                        state = "PROCURAR (direita)"
                    else:
                        drive(0, SEARCH_SPEED)   # vira a esquerda
                        state = "PROCURAR (esquerda)"

                if args.debug:
                    cv2.putText(frame, state, (5, 15), cv2.FONT_HERSHEY_SIMPLEX,
                                0.45, (0, 255, 255), 1)
                    cv2.imshow("frame", frame)
                    cv2.imshow("mask", mask)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
                else:
                    print(state, end="\r")
    except KeyboardInterrupt:
        pass
    finally:
        cam.close()
        cv2.destroyAllWindows()
        print("\nTerminado.")


if __name__ == "__main__":
    main()
