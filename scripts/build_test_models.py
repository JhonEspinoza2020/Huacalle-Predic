"""Genera artefactos sintéticos efímeros para pruebas; nunca reemplaza modelos privados."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend-sidecar"))

from siagie import v3
from train_demo120 import train as train_demo


def build_v3(path: Path) -> None:
    rows = []
    labels = []
    for index in range(60):
        absences = index % 16
        low_competencies = index % 7
        rows.append([
            1 + index % 5, absences, absences, min(absences, 5), 40,
            index % 6, 0, 10 - low_competencies, 0, low_competencies,
            int(index % 9 == 0),
        ])
        labels.append(int(absences >= 9 or low_competencies >= 5))
    model = RandomForestClassifier(n_estimators=40, random_state=20261130, n_jobs=1)
    model.fit(np.asarray(rows, dtype=float), np.asarray(labels, dtype=int))
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"features": v3.FEATURES, "corte": "B1", "umbral": 0.4, "pipeline": model}, path)
    path.with_suffix(".json").write_text(
        json.dumps({"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "features": v3.FEATURES}),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    destination = args.directory.resolve()
    v3_path = destination / "v3-test.joblib"
    demo_path = destination / "demo120-test.joblib"
    build_v3(v3_path)
    train_demo(
        ROOT / "backend-sidecar/resources/demo120/Dataset_Simulado_120.xlsx",
        demo_path,
        destination / "demo120-test.json",
    )
    print(json.dumps({"v3": str(v3_path), "demo": str(demo_path)}))


if __name__ == "__main__":
    main()
