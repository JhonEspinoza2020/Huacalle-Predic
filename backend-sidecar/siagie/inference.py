"""Comprueba metadatos antes de deserializar un artefacto local confiable."""
import hashlib
import json
from pathlib import Path
import joblib
import sklearn


def load_validated_model(path, horizon, features=None):
    path = Path(path)
    metadata = path.with_suffix('.json')
    if not path.is_file() or not metadata.is_file():
        return None
    try:
        meta = json.loads(metadata.read_text(encoding='utf-8'))
        if (meta.get('operational') is not True or meta.get('horizon') != horizon or
                meta.get('sklearn_version') != sklearn.__version__ or
                not meta.get('validation_approved_by') or not meta.get('validation_report_sha256') or
                meta.get('artifact_sha256') != hashlib.sha256(path.read_bytes()).hexdigest()):
            return None
        if features is not None and meta.get('features') != list(features):
            return None
        return joblib.load(path)
    except (OSError, ValueError, KeyError):
        return None


def infer(path, values, horizon, features):
    if list(values) != list(features) or any(v is None for v in values.values()):
        raise ValueError('Características incompletas o incompatibles.')
    model = load_validated_model(path, horizon, features)
    if model is None:
        raise ValueError('Inferencia operativa bloqueada: modelo no validado o incompatible.')
    import pandas as pd
    return float(model.predict_proba(pd.DataFrame([values], columns=features))[0, list(model.classes_).index(1)])
