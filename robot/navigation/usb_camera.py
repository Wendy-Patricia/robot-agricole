"""Accès à la caméra USB."""

import cv2

from robot.navigation import config


def open_camera(index=config.CAMERA_INDEX):
    """Initialiser la caméra USB."""

    camera = cv2.VideoCapture(index, cv2.CAP_V4L2)

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    camera.set(cv2.CAP_PROP_FPS, 30)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not camera.isOpened():
        camera.release()
        raise RuntimeError("Impossible d'ouvrir la caméra.")

    return camera