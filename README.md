# Mini-projet TNIA – Compression vidéo


## Objectif

Ce projet étudie l'influence de la compression vidéo sur deux aspects :

- la qualité visuelle d'une vidéo, en comparant H.264, H.265 et VP9 sur `BasketballDrive.yuv` ;
- la précision et la disponibilité des points détectés par MediaPipe et RTMW sur une vidéo originale et sa version anonymisée, avant et après compression H.264.

La qualité d'image est mesurée par le PSNR. Pour la reconnaissance du mouvement, les coordonnées prédites sont comparées aux annotations manuelles de `reference.csv`.

## 1. Installation

Les commandes suivantes sont prévues pour Linux (Bash). Le sujet recommande Python 3.8 à 3.11 ; Python 3.11 est un bon choix si plusieurs versions sont installées. FFmpeg et FFprobe doivent être disponibles.

```bash
sudo apt install ffmpeg python3-venv
```

Depuis la racine du dépôt :

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install "mediapipe==0.10.21" tqdm pandas numpy onnxruntime rtmlib matplotlib Pillow
mkdir -p compressed results figures
```

La commande de création du venv suppose que Python 3.11 est installé. Si nécessaire, utiliser une autre version compatible disponible sur la machine. MediaPipe installe une variante d'OpenCV comme dépendance ; éviter d'installer simultanément plusieurs variantes du paquet OpenCV. La version MediaPipe 0.10.21 permet d'utiliser l'ancienne API `mp.solutions.holistic` requise par le script fourni.

Contrôler l'installation :

```bash
python --version
ffmpeg -version
ffprobe -version
python -c "import cv2, mediapipe, onnxruntime, rtmlib; print('OK')"
```

Lors du premier lancement de RTMW, les modèles ONNX sont téléchargés automatiquement par `rtmlib` dans le cache de l'utilisateur. Ils sont ensuite réutilisés. Les calculs sur CPU peuvent prendre plusieurs minutes par vidéo.

## 2. Organisation des fichiers

Les noms ci-dessous correspondent aux fichiers utilisés pendant les expériences. Le dossier `report/` est facultatif : il désigne un exemple d'emplacement où extraire l'archive des sources LaTeX et des scripts d'analyse.

```text
Project-Tnia/
├── demo.MP4                   # Vidéo originale fournie
├── anonymized_demo.mp4        # Même vidéo, visage anonymisé
├── BasketballDrive.yuv        # Vidéo brute du TD4 (partie A)
├── reference.csv             # Vérité terrain
├── extract_mediapipe.py       # Script de détection MediaPipe
├── extract_rtmw.py            # Script de détection RTMW
├── evaluate.py               # Évaluation des fichiers de results/
├── compressed/               # Vidéos réencodées
├── results/                  # Coordonnées prédites, CSV
├── figures/                  # Captures d'écran éventuelles
└── report/                   # Sources du rapport (si extraites ici)
    ├── Rapport_TNIA.tex
    ├── part_a.tex
    ├── b1.tex ... b4.tex
    ├── analysis/             # Données, calculs et génération de graphes
    └── figures/              # Figures incluses dans le PDF
```

Respecter la casse des fichiers, notamment `demo.MP4`. Les fichiers vidéo proviennent des ressources du cours et doivent être placés dans le dépôt local avant de lancer les commandes. Vérifier l'autorisation de diffusion de ces données avant de les publier sur un dépôt public.

## 3. Partie A – Comparaison des codecs

La vidéo brute `BasketballDrive.yuv` utilisée comporte 97 images YUV 4:2:0 à 8 bits, de définition 1920 × 1080. La cadence retenue est 25 images/s, comme au TD4. Un fichier YUV brut ne contient pas ces métadonnées : il faut donc les indiquer à FFmpeg.

Les trois codecs comparés sont H.264 (`libx264`), H.265 (`libx265`) et VP9 (`libvpx-vp9`). Les débits cibles retenus après une calibration visuelle sont 300, 3 000 et 24 000 kb/s.

### Calibration et comparaison

Le script `part_a.py` est fourni dans le dossier `analysis/` de l'archive du rapport. En supposant que cette archive a été extraite dans `report/`, lancer depuis la racine :

```bash
python report/analysis/part_a.py calibrate BasketballDrive.yuv \
    --fps 25 --rates 300 1000 3000 8000 16000 24000 --frame 90

python report/analysis/part_a.py compare BasketballDrive.yuv \
    --fps 25 --rates 300 3000 24000 --frame 90
```

Le script réalise les encodages, extrait la même image (indice 90, soit 3,60 s), vérifie le nombre de paquets vidéo et mesure le PSNR et le débit réel. Les résultats se trouvent dans `part_a/calibrate/` et `part_a/compare/` : vidéos MKV, captures PNG, fichiers CSV et archives de résultats.

Pour illustrer la commande FFmpeg utilisée, un encodage H.264 à 300 kb/s correspond à :

```bash
ffmpeg -f rawvideo -pixel_format yuv420p -video_size 1920x1080 \
    -framerate 25 -i BasketballDrive.yuv -frames:v 97 \
    -c:v libx264 -preset fast -threads 6 \
    -b:v 300k -minrate 300k -maxrate 300k -bufsize 600k \
    -g 50 -pix_fmt yuv420p -an compressed/basket_h264_300k.mkv
```

La commande de mesure du PSNR correspondante est :

```bash
ffmpeg -i compressed/basket_h264_300k.mkv \
    -f rawvideo -pixel_format yuv420p -video_size 1920x1080 \
    -framerate 25 -i BasketballDrive.yuv \
    -filter_complex "[0:v][1:v]psnr=shortest=1" \
    -frames:v 97 -an -f null -
```

Pour H.265, le script utilise `libx265` avec le préréglage `fast`. Pour VP9, il utilise `libvpx-vp9`, `deadline=good`, `cpu-used=4` et le traitement parallèle par lignes. Le débit cible, le tampon de deux secondes, la définition et la cadence restent identiques.

## 4. Partie B.1 – Vidéo originale

La vidéo `demo.MP4` comporte 902 images, à 30 images/s et en 1920 × 1080. Le codec utilisé pour toute la partie B est H.264.

### Compression à 100 kb/s

```bash
ffmpeg -i demo.MP4 -c:v libx264 \
    -b:v 100k -minrate 100k -maxrate 100k \
    -bufsize 200k -an compressed/demo_100k.mp4
```

`-b:v` fixe le débit cible, `-minrate` et `-maxrate` paramètrent le contrôle du débit, `-bufsize` fixe le tampon VBV (ici deux secondes) et `-an` supprime l'audio. Le débit réellement produit peut différer de la cible : il ne s'agit pas d'une garantie de débit constant exact. Aucun changement de résolution ou de cadence n'est demandé.

### Extraction des points

MediaPipe sur la vidéo originale puis comprimée :

```bash
python extract_mediapipe.py -i demo.MP4 -o results/mp_original.csv -s right
python extract_mediapipe.py -i compressed/demo_100k.mp4 -o results/mp_100k.csv -s right
```

RTMW sur ces deux vidéos :

```bash
python extract_rtmw.py -i demo.MP4 -o results/rtmw_original.csv -s right
python extract_rtmw.py -i compressed/demo_100k.mp4 -o results/rtmw_100k.csv -s right
```

### PSNR

```bash
ffmpeg -hide_banner -i compressed/demo_100k.mp4 \
    -i demo.MP4 -lavfi psnr -an -f null -
```

La valeur `average` affichée par le filtre PSNR est la valeur globale utilisée dans le rapport.

## 5. Partie B.2 – Vidéo anonymisée

Même protocole, sur la vidéo anonymisée.

```bash
ffmpeg -i anonymized_demo.mp4 -c:v libx264 \
    -b:v 100k -minrate 100k -maxrate 100k \
    -bufsize 200k -an compressed/anonymized_100k.mp4
```

```bash
python extract_mediapipe.py -i anonymized_demo.mp4 -o results/mp_anon_original.csv -s right
python extract_mediapipe.py -i compressed/anonymized_100k.mp4 -o results/mp_anon_100k.csv -s right

python extract_rtmw.py -i anonymized_demo.mp4 -o results/rtmw_anon_original.csv -s right
python extract_rtmw.py -i compressed/anonymized_100k.mp4 -o results/rtmw_anon_100k.csv -s right
```

PSNR par rapport à la **vidéo anonymisée avant compression**, et non par rapport à `demo.MP4` :

```bash
ffmpeg -hide_banner -i compressed/anonymized_100k.mp4 \
    -i anonymized_demo.mp4 -lavfi psnr -an -f null -
```

La comparaison des points détectés utilise toujours les mêmes annotations manuelles de `reference.csv`.

## 6. Partie B.3 – Influence du débit sur MediaPipe

La vidéo originale est réencodée à six débits supplémentaires : 200, 500, 1 000, 2 000, 4 000 et 6 000 kb/s. Les résultats à 100 kb/s sont réutilisés de B.1.

```bash
for b in 200 500 1000 2000 4000 6000; do
    ffmpeg -i demo.MP4 -c:v libx264 \
        -b:v ${b}k -minrate ${b}k -maxrate ${b}k \
        -bufsize $((b * 2))k -an compressed/demo_${b}k.mp4
done
```

Seul MediaPipe est nécessaire pour cette partie :

```bash
for b in 200 500 1000 2000 4000 6000; do
    python extract_mediapipe.py -i compressed/demo_${b}k.mp4 \
        -o results/mp_${b}k.csv -s right
done
```

Mesure du PSNR pour chaque débit :

```bash
for b in 100 200 500 1000 2000 4000 6000; do
    echo "===== ${b} kb/s ====="
    ffmpeg -hide_banner -nostats -i compressed/demo_${b}k.mp4 \
        -i demo.MP4 -lavfi psnr -an -f null - 2>&1 \
        | grep "PSNR y:"
done
```

Le débit vidéo réel peut être lu à la dernière ligne `kb/s:` du journal x264. Pour vérifier le débit, le nombre d'images et la cadence d'un fichier :

```bash
ffprobe -v error -select_streams v:0 -count_frames \
    -show_entries stream=bit_rate,nb_read_frames,avg_frame_rate,width,height \
    -of default=noprint_wrappers=1 compressed/demo_500k.mp4
```

FFprobe mesure le débit vidéo en bit/s ; le rapport de la partie B reprend les valeurs du journal x264 en kb/s. Une légère différence entre les deux mesures est normale.

## 7. Fonctionnement des scripts et évaluation

Les extracteurs lisent chaque image avec OpenCV et lancent une inférence. MediaPipe Holistic combine la détection du corps, des mains et du visage. RTMW utilise le modèle whole-body de `rtmlib`, avec le backend ONNX Runtime. Les configurations utilisées sélectionnent le bras droit (`-s right`).

Arguments des scripts :

| Argument | Rôle |
|---|---|
| `-i` / `--input` | Vidéo d'entrée |
| `-o` / `--output` | Chemin du CSV de sortie |
| `-s right` / `--side right` | Côté du bras étudié |
| `--show-window` | Affichage facultatif des détections pendant le traitement |

Exemple de visualisation :

```bash
python extract_mediapipe.py -i demo.MP4 \
    -o figures/mp_visualisation.csv -s right --show-window
```

Le CSV contient une ligne par image et les coordonnées horizontales et verticales en pixels des points retenus : 4 points du corps, 19 points des doigts et 2 points des yeux, soit 25 points. Une image complète doit contenir 25 paires de coordonnées valides. Une absence de valeur indique un point non exporté par le modèle, tandis qu'une valeur disponible n'est pas nécessairement une localisation exacte.

Le script d'évaluation compare les CSV de `results/` à `reference.csv` :

```bash
python evaluate.py
```

Il affiche les erreurs par région et les données manquantes, et enregistre `evaluation.csv`. Les calculs vérifiés utilisés dans le rapport sont également disponibles dans l'archive LaTeX.

### Métriques

Le PSNR compare la vidéo réencodée à la vidéo de référence. Sur une composante codée sur 8 bits :

```text
PSNR = 10 × log10(255² / MSE)
```

Un PSNR plus élevé indique une erreur quadratique de reconstruction plus faible. Le PSNR global est calculé par FFmpeg sur les composantes Y, U et V.

Pour la reconnaissance de mouvement, chaque point prédit est comparé au point manuel correspondant. Le facteur de conversion donné dans le sujet est 0,86 mm/pixel.

```text
erreur_i = 0,86 × sqrt((x_i - x'_i)² + (y_i - y'_i)²)
erreur_moyenne = somme(erreur_i) / N
images_incomplètes (%) = 100 × nombre_images_incomplètes / 902
```

Les valeurs absentes sont exclues de la distance moyenne, mais comptabilisées dans le taux d'images incomplètes. Une comparaison supplémentaire sur un ensemble commun de points valides permet de contrôler le biais introduit par les absences de détection.

## 8. Reproduction des figures et du rapport

Extraire l'archive des sources du rapport dans `report/` (ou adapter les chemins si elle est extraite ailleurs). Elle contient les CSV des expériences effectuées et les scripts utilisés pour contrôler les données et générer les graphes.

Pour analyser de nouveaux résultats, copier les CSV correspondants dans `report/analysis/` :

```bash
cp reference.csv report/analysis/
cp results/mp_*.csv results/rtmw_*.csv report/analysis/
```

Recalculer ou mettre à jour les mesures vidéo dans les CSV correspondants (`a_calibration.csv`, `a_results.csv`, `b2_video_metrics.csv`, `b3_video_metrics.csv`) si les vidéos ont été réencodées. Les mesures déjà présentes dans l'archive correspondent aux expériences du rapport.

```bash
python report/analysis/verify_b1.py
python report/analysis/verify_b2.py
python report/analysis/verify_b3.py

python report/analysis/plot_a.py
python report/analysis/plot_b3.py
```

Les captures de B.1 sont issues de la visualisation des modèles à l'image d'indice 450 (15 s). Pour extraire l'image brute correspondante :

```bash
ffmpeg -i demo.MP4 -vf 'select=eq(n\,450)' -frames:v 1 figures/B1_original.png
ffmpeg -i compressed/demo_100k.mp4 -vf 'select=eq(n\,450)' -frames:v 1 figures/B1_compressed.png
```

Pour B.2, le script de visualisation superpose les vérités terrain (croix cyan) et les points détectés (cercles jaunes), directement à partir des CSV de l'expérience, sans relancer les modèles :

```bash
python report/analysis/plot_b2.py anonymized_demo.mp4 compressed/anonymized_100k.mp4
```

Les graphiques de B.3 représentent le PSNR et l'erreur globale en fonction du **débit réel**, les erreurs par région et la disponibilité des points au cours du temps.

Pour compiler le rapport :

```bash
cd report
pdflatex Rapport_TNIA.tex
pdflatex Rapport_TNIA.tex
```

Il est également possible d'importer l'archive LaTeX dans Overleaf et de sélectionner `Rapport_TNIA.tex` comme document principal.

## 9. Résultats principaux

À titre de référence, voici quelques mesures issues des expériences réalisées :

| Expérience | PSNR global (dB) | Erreur globale MediaPipe (mm) | Images incomplètes MediaPipe (%) |
|---|---:|---:|---:|
| Original | — | 10,37 | 6,87 |
| Original, cible 100 kb/s | 33,06 | 16,82 | 51,33 |
| Original, cible 500 kb/s | 41,24 | 10,80 | 7,54 |
| Original, cible 6 000 kb/s | 47,96 | 10,57 | 6,43 |
| Anonymisé avant compression | — | 12,32 | 8,76 |
| Anonymisé, cible 100 kb/s | 32,07 | 18,44 | 59,65 |

Pour la vidéo et la configuration étudiées, la cible de 500 kb/s (341,18 kb/s réels) fournit un compromis intéressant : presque la précision initiale pour une réduction de débit d'environ 95 %. Ce seuil n'est pas universel ; il dépend de la vidéo, du modèle et des paramètres d'encodage.

Les détails de la comparaison des codecs, de RTMW, des erreurs par région et des points communs sont présentés dans le rapport complet.
