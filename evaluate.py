from pathlib import Path

import numpy as np
import pandas as pd

MM_PER_PIXEL = 0.86

# Ground truth
reference = pd.read_csv("reference.csv", sep=";")

# Identify keypoints
points = [col[:-2] for col in reference.columns
          if col.endswith("_x")]

groups = {
    "Global": points,

    "Corps": [
        "opposite_shoulder",
        "shoulder",
        "elbow",
        "wrist"
    ],

    "Doigts": [
        p for p in points
        if p.startswith(("thumb_", "index_", "middle_finger_",
                         "ring_finger_", "little_finger_"))
    ],

    "Yeux": ["left_eye", "right_eye"]
}

columns = [
    p + axis
    for p in points
    for axis in ["_x", "_y"]
]

ref = reference[columns].to_numpy(dtype=float)
ref = ref.reshape(-1, len(points), 2)


def evaluate(filename):

    detected = pd.read_csv(filename)

    if len(detected) != len(reference):
        raise ValueError(f"Incorrect number of frames: {filename}")

    if "Frame" in detected.columns:
        if not np.array_equal(detected["Frame"], np.arange(len(reference))):
            raise ValueError(f"Incorrect frame order: {filename}")

    pred = detected[columns].to_numpy(dtype=float)
    pred = pred.reshape(-1, len(points), 2)

    # Euclidean distances converted from pixels to mm
    distances = np.linalg.norm(pred - ref, axis=2)
    distances *= MM_PER_PIXEL

    results = {"Fichier": filename.stem}

    # Mean error for each body region
    for group, members in groups.items():

        indices = [points.index(p) for p in members]

        values = distances[:, indices]
        results[group + " (mm)"] = np.nanmean(values)

    # Frames containing at least one missing coordinate
    incomplete = np.isnan(pred).any(axis=(1, 2))

    results["Images incompletes"] = incomplete.sum()
    results["Donnees manquantes (%)"] = incomplete.mean() * 100

    return results


# Evaluate every model output
all_results = []

for file in sorted(Path("results").glob("*.csv")):
    all_results.append(evaluate(file))

table = pd.DataFrame(all_results)

print(table.round(2).to_string(index=False))

table.to_csv("evaluation.csv", index=False)

print("\nResults saved to evaluation.csv")