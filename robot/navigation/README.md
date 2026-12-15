# Module de navigation

## 1. Vue d’ensemble

Le module assure le suivi d’une ligne noire sur fond clair à partir d’une caméra
USB. Il estime la position de la ligne, calcule une correction de trajectoire et
commande les deux moteurs du robot. Le point d’entrée actuel est
`robot.navigation.line_follower`.

Les commandes de ce guide s’exécutent depuis la racine du projet, et non depuis
le dossier `robot/navigation`.

## 2. Fonctionnalités

- Acquisition d’images depuis une caméra USB avec le backend Linux V4L2.
- Détection de la ligne dans une zone d’intérêt en bas de l’image.
- Réduction du bruit, seuillage et sélection du plus grand contour valide.
- Calcul d’une erreur normalisée entre `-1` et `1` et filtrage exponentiel.
- Correction proportionnelle et dérivée (PD), avec ralentissement en virage.
- Arrêt des moteurs lorsque la ligne est perdue ou qu’une image est indisponible.
- Mode `--dry-run` avec caméra réelle et commandes moteur simulées.
- Visualisation OpenCV et diffusion vidéo dans un navigateur en option.

## 3. Architecture

```mermaid
flowchart LR
    Camera[usb_camera.py] --> Vision[vision.py]
    Vision --> Filter[Filtrage dans line_follower.py]
    Filter --> Control[control.py]
    Control --> Motors[motors.py]
    Vision --> Display[Affichage OpenCV ou camera_stream.py]
```

`line_follower.py` orchestre cette chaîne et gère le cycle de vie des ressources.

| Fichier | Responsabilité |
| --- | --- |
| `config.py` | Paramètres de caméra, vision, correction et vitesse |
| `usb_camera.py` | Ouverture et configuration de la caméra USB |
| `vision.py` | `detect_line(frame)` retourne l’erreur, l’image annotée et le masque |
| `control.py` | `calculate_speeds(error, previous_error, dt)` retourne les vitesses gauche/droite et la direction |
| `motors.py` | Gestion des GPIO et commande des moteurs via `open_motors()` |
| `line_follower.py` | Boucle de suivi, filtrage, arrêt et arguments CLI |
| `camera_stream.py` | Serveur Flask et flux vidéo MJPEG |
| `utils.py` | Fonction de limitation `clamp` |
| `navigation.py` | Ancien point d’entrée avec des imports incompatibles avec l’état actuel du projet |
| `recovery.py` | Ébauche de recherche de ligne, non intégrée à la boucle actuelle |

La vision convertit la zone d’intérêt en niveaux de gris, applique un flou
gaussien, un seuil inversé, puis une ouverture et une fermeture morphologiques.
Elle exclut les contours trop petits ou occupant plus de 65 % de la zone.
Le centre du plus grand contour restant détermine l’erreur : négative à gauche,
positive à droite et proche de zéro au centre.

Le contrôleur limite la dérivée et la correction. Dans la zone de tolérance,
il commande les deux moteurs à `BASE_SPEED`. Hors de cette zone, il adapte la
vitesse au décalage et applique la correction différentielle.

## 5. Installation

### Prérequis

- Python 3.10 ou plus récent.
- Pour le robot réel : Raspberry Pi sous Linux, caméra USB compatible V4L2,
  contrôleur de moteurs et accès aux GPIO.
- Pour `--show` : une session graphique et une version d’OpenCV avec affichage.
- Pour `--stream` : Flask et un accès réseau au robot.

Créer un environnement Python selon la configuration du Raspberry Pi :

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install numpy opencv-python gpiozero lgpio flask
```

Si les pilotes GPIO sont fournis par le système, un environnement créé avec
`python3 -m venv --system-site-packages .venv` permet d’y accéder.

Sur un robot sans écran, `opencv-python-headless` peut remplacer
`opencv-python`, mais `--show` ne sera pas disponible. Installer une seule
variante d’OpenCV dans un environnement, car elles fournissent le même module
`cv2`. Flask n’est nécessaire que pour le streaming et les bibliothèques GPIO
ne sont nécessaires que pour les moteurs réels.

Le câblage actuel utilise la numérotation BCM :

| Fonction | GPIO |
| --- | --- |
| Activation du contrôleur | 17 |
| Premier objet moteur, avant/arrière | 22 / 23 |
| Deuxième objet moteur, avant/arrière | 27 / 18 |

`motors.py` croise les vitesses entre ces deux objets. Vérifier les côtés
physiques et le sens de rotation avec le diagnostic moteur avant le suivi.

## 6. Utilisation

Commencer avec la caméra réelle sans activer les moteurs :

```sh
python3 -m robot.navigation.line_follower --dry-run
```

Afficher l’image annotée et le masque avec un écran :

```sh
python3 -m robot.navigation.line_follower --dry-run --show
```

Diffuser l’image sans activer les moteurs :

```sh
python3 -m robot.navigation.line_follower --dry-run --stream
```

Ouvrir ensuite `http://<adresse-IP-du-robot>:5000/` dans un navigateur.
Le serveur écoute sur toutes les interfaces réseau et ne dispose pas
d’authentification ; utiliser ce flux sur un réseau de confiance.

Lancer le suivi avec les moteurs réels :

```sh
python3 -m robot.navigation.line_follower
```

| Option | Effet |
| --- | --- |
| `--dry-run` | Simuler les commandes moteur, en conservant la caméra réelle |
| `--camera 1` | Sélectionner une autre caméra USB |
| `--show` | Afficher les fenêtres OpenCV |
| `--stream` | Activer le serveur de diffusion vidéo |
| `--help` | Afficher l’aide |

Les options peuvent être combinées. Sans `--dry-run`, les moteurs sont activés.
Arrêter avec `Ctrl+C`, ou avec `q` dans une fenêtre OpenCV si `--show` est actif.
La boucle commande l’arrêt des moteurs à sa sortie et libère la caméra.

En cas de perte de ligne, le robot s’arrête mais continue à analyser les images.
Il reprend le suivi dès qu’une ligne valide réapparaît. Une acquisition d’image
échouée provoque l’arrêt et la sortie de la boucle.

## 7. Configuration

Les paramètres se trouvent dans [config.py](config.py). Redémarrer le programme
après modification. Seul l’index de caméra peut aussi être changé par la CLI.

| Paramètre | Valeur actuelle | Fonction |
| --- | --- | --- |
| `CAMERA_INDEX` | `0` | Index de la caméra USB |
| `FRAME_WIDTH`, `FRAME_HEIGHT` | `320`, `240` | Dimensions demandées à la caméra |
| `ROI_START` | `0.40` | Début de la zone analysée, à 40 % de la hauteur |
| `THRESHOLD` | `90` | Seuil de détection des pixels sombres |
| `MIN_AREA` | `150` | Aire minimale d’un contour, en pixels carrés |
| `BASE_SPEED` | `0.14` | Vitesse en ligne droite |
| `CURVE_SPEED` | `0.11` | Vitesse de base en virage prononcé |
| `MIN_SPEED`, `MAX_SPEED` | `0.0`, `0.20` | Limites appliquées aux vitesses corrigées |
| `KP`, `KD` | `0.09`, `0.006` | Gains proportionnel et dérivé |
| `TOLERANCE` | `0.08` | Zone de déplacement sans correction |
| `ALPHA` | `0.85` | Poids de la nouvelle erreur dans le filtrage |
| `MAX_CORRECTION` | `0.05` | Amplitude maximale de correction |
| `STEERING_SIGN` | `1` | Signe de la correction, à inverser si nécessaire |
| `LOOP_DELAY` | `0.02` | Pause entre deux itérations, en secondes |
| `STREAM_PORT` | `5000` | Port du serveur vidéo |

La caméra demande aussi 30 images/s et un tampon d’une image dans
`usb_camera.py`. Leur prise en charge dépend du périphérique.

Pour régler la détection, vérifier d’abord le cadrage et le masque, puis adapter
le seuil et l’aire minimale. Régler ensuite les gains et les vitesses à partir
du comportement réel. Conserver des vitesses entre `0` et `1` et une vitesse
de base cohérente avec les limites, car la branche « ligne centrée » retourne
directement `BASE_SPEED`.

## 8. Tests

Tous les tests et diagnostics sont dans `tests/`. Consulter le
[guide des tests](../../tests/README.md) pour l’installation et les résultats
attendus.

Depuis la racine du projet, installer les dépendances dans un environnement
de test, puis lancer les tests unitaires de navigation :

```sh
python3 -m pip install -r tests/requirements.txt
python3 -m unittest discover -s tests/navigation -v
```

Les 16 tests de navigation couvrent le contrôle, la vision sur images
synthétiques et la boucle de suivi avec caméra et moteurs simulés.
Les dépendances de test utilisent OpenCV headless ; conserver OpenCV avec
interface graphique dans l’environnement du robot si `--show` est nécessaire.

Sur le robot réel, tester les moteurs avec les roues sans contact avec le sol :

```sh
python3 -m tests.hardware.hardware_test motors
```

Tester la détection sans activer les moteurs :

```sh
python3 -m tests.hardware.hardware_test line --line-duration 30
```

Ajouter `--show` avec un écran. Sans écran, consulter les captures dans
`debug_hardware/`. Pour exécuter les deux diagnostics successivement :

```sh
python3 -m tests.hardware.hardware_test all
```

## 9. Limites

- La détection repose sur un seuil fixe : ombres, reflets, faible contraste ou
  changements d’éclairage peuvent perturber le résultat.
- Le plus grand contour valide est choisi ; les intersections et les objets
  sombres concurrents ne sont pas interprétés comme des choix de parcours.
- Le module ne réalise ni détection d’obstacles, ni cartographie, ni localisation,
  ni reconnaissance des menaces agricoles.
- La recherche active de ligne n’est pas opérationnelle : `recovery.py` n’est
  pas intégré et référence des paramètres absents de `config.py`.
- `navigation.py` et le `main.py` à la racine utilisent des imports ou classes
  absents. Utiliser le point d’entrée `robot.navigation.line_follower` documenté ici.
- La commande moteur utilisée ne fait avancer les roues qu’à vitesse positive ;
  aucun recul n’est proposé par la boucle actuelle.
- Les performances dépendent de la caméra, du calcul et du streaming.
  `LOOP_DELAY` ne garantit pas une fréquence fixe de contrôle.
- Les arrêts logiciels ne remplacent pas un arrêt matériel en cas de panne
  d’alimentation, de blocage système ou de défaillance du contrôleur.
- Les tests unitaires ne valident pas le câblage, les performances physiques
  ou la qualité de détection dans les conditions réelles du terrain.
