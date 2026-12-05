import cv2
import threading
import time

from flask import Flask, Response


class CameraStream:

    def __init__(self, port=5000):
        self.app = Flask(__name__)
        self.port = port
        self.frame = None
        self.lock = threading.Lock()

        self.app.add_url_rule("/", "index", self.index)

        self.app.add_url_rule(
            "/video_feed",
            "video_feed",
            self.video_feed
        )

    def update(self, frame):
        """Mettre à jour la dernière image."""

        success, buffer = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, 75]
        )

        if success:
            with self.lock:
                self.frame = buffer.tobytes()

    def generate(self):
        """Générer le flux vidéo."""

        while True:
            with self.lock:
                frame = self.frame

            if frame is not None:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + frame
                    + b"\r\n"
                )

            time.sleep(0.05)

    def video_feed(self):
        return Response(
            self.generate(),
            mimetype="multipart/x-mixed-replace; boundary=frame"
        )

    def index(self):
        return """
        <html>
            <head>
                <title>Robot Agricole</title>
            </head>
            <body style="background:#111;color:white;text-align:center;">
                <h1>Robot Agricole</h1>
                <h2>Navigation autonome</h2>
                <img src="/video_feed" width="800"
                     style="max-width:95%;">
            </body>
        </html>
        """

    def start(self):
        thread = threading.Thread(
            target=self.app.run,
            kwargs={
                "host": "0.0.0.0",
                "port": self.port,
                "threaded": True,
                "debug": False,
                "use_reloader": False
            },
            daemon=True
        )

        thread.start()
