"""Paramètres du robot suiveur de ligne (tout ce qu'on règle se trouve ici)."""

CAMERA_INDEX = 0

FRAME_WIDTH = 320
FRAME_HEIGHT = 240

# Zone d'intérêt : partie inférieure de l'image
ROI_START = 0.40

# Détection de la ligne noire
THRESHOLD = 90
MIN_AREA = 150

# Configuration des moteurs (entre 0 et 1)
BASE_SPEED = 0.14
CURVE_SPEED = 0.11
MIN_SPEED = 0.0
MAX_SPEED = 0.20

# Correcteur proportionnel
KP = 0.09
KD = 0.006

# Zone de tolérance autour du centre
TOLERANCE = 0.08

# Filtrage de l'erreur
ALPHA = 0.85

MAX_CORRECTION = 0.05

# Inverser si le robot tourne du mauvais côté
STEERING_SIGN = 1

# Temps entre deux corrections
LOOP_DELAY = 0.02

# Port du streaming vidéo (option --stream)
STREAM_PORT = 5000
# Récupération de la ligne perdue
HOLD_TIME = 0.3          # s : on garde la dernière commande
SEARCH_SPEED = 0.16      # vitesse de la roue extérieure pendant la recherche
SEARCH_FIRST_TIME = 1.2  # s : recherche du côté où la ligne a disparu
SEARCH_SECOND_TIME = 2.4 # s : puis de l'autre côté, puis STOP
SIDE_MIN_ERROR = 0.10    # erreur minimale pour mémoriser le côté de la ligne
