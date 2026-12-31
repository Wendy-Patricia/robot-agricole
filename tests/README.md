# Tests et diagnostics du robot

Tous les tests sont regroupés dans `tests/`. Exécuter les commandes depuis la racine du projet, qui contient `robot/` et `tests/`. Sur Linux et Raspberry Pi, utiliser `python3` à la place de `python` si nécessaire.

## Organisation

| Emplacement | Rôle |
| --- | --- |
| `api/` | Tests Pytest des dix ressources CRUD, validations, contraintes SQL et endpoints de santé |
| `navigation/test_navigation_control.py` | Correcteur PD, direction, tolérance et limites des vitesses |
| `navigation/test_navigation_vision.py` | Détection sur images synthétiques, position, bruit et zone d’intérêt |
| `navigation/test_navigation_follower.py` | Filtrage, perte de ligne, panne de caméra et arrêt sur exception |
| `hardware/test_hardware_diagnostic.py` | Vérification simulée du diagnostic moteur et de ses paramètres |
| `hardware/hardware_test.py` | Diagnostic manuel sur le robot réel |
| `requirements.txt` | Dépendances de l’API et de toutes les suites de tests |

## Installer les dépendances des tests unitaires

Utiliser Python 3.10 ou plus récent. `unittest` est inclus dans Python. Les tests de navigation utilisent NumPy et OpenCV ; ceux de l’API utilisent Pytest, HTTPX et les dépendances FastAPI/SQLAlchemy. Aucun moteur, GPIO, écran ou caméra n’est nécessaire.

Installation dans l’environnement Python choisi :

```sh
python -m pip install -r tests/requirements.txt
```

Pour isoler les dépendances, créer un environnement virtuel :

```sh
python -m venv .venv
```

Sous Windows PowerShell, sans activer cet environnement :

```powershell
.\.venv\Scripts\python.exe -m pip install -r tests/requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Sous Linux, sans activer cet environnement :

```sh
.venv/bin/python -m pip install -r tests/requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

Dans la suite du guide, remplacer `python` par le chemin de cet interpréteur si l’environnement n’est pas activé.

## Exécuter les tests unitaires

Tous les tests automatisés, y compris l’API et les tests existants avec `unittest` :

```sh
python -m pytest -q
```

Uniquement les tests existants avec `unittest` (navigation et diagnostic simulé) :

```sh
python -m unittest discover -s tests -v
```

Uniquement les tests de navigation :

```sh
python -m unittest discover -s tests/navigation -v
```

Un seul fichier, par exemple la vision :

```sh
python -m unittest tests.navigation.test_navigation_vision -v
```

Uniquement les tests simulés du diagnostic matériel :

```sh
python -m unittest tests.hardware.test_hardware_diagnostic -v
```

La suite `unittest` comporte actuellement **19 tests**, dont **16 pour la navigation**. Le résultat `OK` confirme la réussite des tests sélectionnés. `FAIL` indique une assertion non satisfaite et `ERROR` une exception pendant un test ou son chargement : consulter la trace affichée.

La découverte avec `unittest` ne lance pas le diagnostic physique `hardware_test.py`. Les périphériques sont simulés dans les tests unitaires.

## Tester l’API avec Pytest

Depuis la racine du projet, après installation de `tests/requirements.txt` :

```sh
python -m pytest tests/api -q
```

Sous Windows PowerShell, avec l’environnement virtuel non activé :

```powershell
.\.venv\Scripts\python.exe -m pip install -r tests/requirements.txt
.\.venv\Scripts\python.exe -m pytest tests/api -v
```

La suite API comporte **109 cas** et couvre :

- Les opérations CRUD des dix ressources, les réponses JSON et la persistance des modifications.
- Les ressources absentes (404), champs requis, types et dates invalides (422), modifications vides (400) et pagination.
- Les conflits SQL (409) : clés étrangères, champs non nullables, surface, dimensions, confiance et dates de mission ; la conservation des données après rejet.
- Les champs facultatifs explicitement remis à `null` et la suppression d’un robot référencé.
- `/`, `/health` et `/health/db`, avec succès, connexion indisponible et échec de requête simulés. Le contrat actuel de `/health/db` renvoie HTTP 200 même lorsque le JSON indique `unhealthy`.

`tests/api/conftest.py` crée une base SQLite en mémoire neuve pour chaque test, active les clés étrangères et remplace la dépendance `get_db` ainsi que l’engine utilisé par `/health/db`. Les sessions et remplacements sont nettoyés après chaque test. Les parents nécessaires sont créés via l’API.

Aucun serveur HTTP, conteneur PostgreSQL, fichier `.env` ou matériel n’est nécessaire. Les variables PostgreSQL requises à l’import reçoivent temporairement des valeurs fictives ; aucune connexion PostgreSQL n’est ouverte. SQLite vérifie les contraintes des modèles utilisées ici ; ces tests ne valident pas les migrations Alembic ni les particularités de PostgreSQL, comme les limites de longueur des colonnes `VARCHAR`.

La configuration `pytest.ini` ajoute `api/` au chemin d’import et limite la découverte aux fichiers `test_*.py`, ce qui exclut le diagnostic manuel `hardware_test.py`. La découverte `unittest` ne collecte pas les fonctions Pytest de l’API.

## Préparer le diagnostic sur le robot réel

Exécuter les commandes suivantes sur le Raspberry Pi, avec la caméra USB et le contrôleur de moteurs connectés. L’environnement Python du robot doit disposer de NumPy, OpenCV, `gpiozero` et `lgpio`, ainsi que des droits d’accès à la caméra et aux GPIO.

Si ces bibliothèques ne sont pas déjà disponibles dans cet environnement :

```sh
python3 -m pip install numpy opencv-python-headless gpiozero lgpio
```

Pour utiliser les fenêtres avec `--show`, installer `opencv-python` à la place de `opencv-python-headless` et disposer d’une session graphique. Les deux variantes fournissent le même module `cv2` : conserver une seule variante par environnement. Le fichier `tests/requirements.txt` utilise la variante headless, adaptée aux tests sans écran.

### Tester les moteurs

Placer le robot sur un support avec les roues sans contact avec le sol.

```sh
python3 -m tests.hardware.hardware_test motors
```

Le diagnostic actionne successivement le côté gauche, le côté droit, puis les deux côtés. Chaque étape dure une seconde par défaut, suivie d’un arrêt et d’une pause d’une seconde. Vérifier visuellement le côté indiqué et la rotation vers l’avant.

Pour tester à 20 % de vitesse pendant deux secondes par étape :

```sh
python3 -m tests.hardware.hardware_test motors --speed 0.20 --motor-duration 2
```

Le câblage utilisé par `robot/navigation/motors.py` est en numérotation BCM : 17 pour l’activation, 22/23 et 27/18 pour les moteurs. Ce module croise les vitesses entre ses deux objets GPIO : vérifier que les côtés physiques correspondent aux messages du diagnostic. Le diagnostic ne modifie pas ce mapping.

### Tester la détection de ligne

Ce mode n’active pas les moteurs.

```sh
python3 -m tests.hardware.hardware_test line --line-duration 30
```

Déplacer une ligne noire sur fond blanc devant la caméra, dans la partie inférieure de l’image correspondant à la zone d’intérêt.

| Observation | Résultat attendu dans le terminal |
| --- | --- |
| Ligne au centre | `LIGNE DETECTEE`, erreur proche de zéro |
| Ligne à gauche | Erreur négative |
| Ligne à droite | Erreur positive |
| Ligne absente de la zone d’intérêt | `LIGNE PERDUE` |

Avec un écran connecté au robot :

```sh
python3 -m tests.hardware.hardware_test line --camera 0 --line-duration 30 --show
```

Les captures sont enregistrées environ une fois par seconde et remplacent les précédentes :

| Fichier par défaut | Contenu |
| --- | --- |
| `debug_hardware/camera.jpg` | Image brute |
| `debug_hardware/detection.jpg` | Image annotée avec la zone et la ligne détectée |
| `debug_hardware/mask.png` | Masque binaire de la zone analysée |

Le bilan final indique le nombre d’images avec ligne parmi les images traitées. Il s’agit d’une observation, pas d’une validation automatique du matériel.

### Exécuter les deux diagnostics

```sh
python3 -m tests.hardware.hardware_test all
```

Les moteurs sont testés en premier, puis la détection s’exécute avec les moteurs arrêtés. Ce mode ne lance pas le suivi autonome.

### Options disponibles

| Argument | Valeur par défaut | Fonction |
| --- | --- | --- |
| `mode` | Obligatoire | `motors`, `line` ou `all` |
| `--speed` | `config.BASE_SPEED`, actuellement `0.14` | Vitesse strictement positive et inférieure ou égale à `1` |
| `--motor-duration` | `1` | Secondes par étape moteur |
| `--line-duration` | `15` | Durée du diagnostic de détection, en secondes |
| `--camera` | `config.CAMERA_INDEX`, actuellement `0` | Index de la caméra USB |
| `--show` | Désactivé | Afficher les fenêtres OpenCV |
| `--output` | `debug_hardware` | Dossier des captures, relatif au répertoire courant |

Les durées doivent être des nombres positifs finis. Utiliser un point pour les décimales, par exemple `0.20`.

Afficher l’aide :

```sh
python3 -m tests.hardware.hardware_test --help
```

Interrompre avec `Ctrl+C`. Avec `--show`, la touche `q` termine le test de ligne. Le diagnostic commande l’arrêt des moteurs à sa sortie, y compris lors d’une interruption Python, et libère la caméra après utilisation.

## Résoudre les problèmes courants

| Problème | Vérification |
| --- | --- |
| `No module named tests` ou `robot` | Se placer à la racine et utiliser les commandes `-m` de ce guide |
| `No module named cv2` ou `numpy` | Installer les dépendances avec le même interpréteur que celui utilisé pour les tests |
| `No module named gpiozero` ou `lgpio` | Installer les dépendances matérielles dans l’environnement du Raspberry Pi |
| Caméra ou image indisponible | Vérifier le branchement USB, les droits d’accès, `--camera` et qu’aucun autre programme n’utilise la caméra |
| Fenêtres indisponibles avec `--show` | Utiliser OpenCV avec interface graphique et une session avec écran, ou retirer `--show` et consulter les captures |
| Ligne toujours perdue | Consulter `camera.jpg` et `mask.png`, vérifier l’éclairage, le contraste et la présence de la ligne dans la zone analysée |
| Mauvais côté moteur ou absence de mouvement | Vérifier câblage, alimentation, droits GPIO et mapping existant dans `motors.py` |

Les tests unitaires vérifient le comportement du logiciel simulé. Le fonctionnement physique doit être confirmé par les diagnostics sur le robot.
