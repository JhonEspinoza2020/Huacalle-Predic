"""Experimento anual reproducible con etiquetas individuales verificables."""
import argparse
import hashlib
import json
import platform
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

NUMERIC = ['grado', 'nota_letras_AD', 'nota_letras_A', 'nota_letras_B', 'nota_letras_C',
           'cantidad_notas_numericas', 'promedio_notas_numericas']
FEATURES = NUMERIC + ['situacion_final']
POSITIVE = 'DIRECTOR_CONFIRMADO_Y_FILA_ACTA_IDENTIFICADA'
NEGATIVE = 'CONTINUIDAD_CON_ACTA_FINAL_ANIO_SIGUIENTE'


def verified(df):
    required = {'estudiante_id', 'anio', 'etiqueta_rf', 'origen_etiqueta', 'estado_etiqueta',
                'identificacion_extraccion', *FEATURES}
    if required - set(df):
        raise ValueError('Dataset sin columnas de evidencia requeridas.')
    if df.duplicated(['estudiante_id', 'anio']).any() or df['estudiante_id'].isna().any():
        raise ValueError('Identificadores ausentes o duplicados estudiante/año.')
    df = df.copy()
    for col in ['anio', *NUMERIC]:
        df[col] = pd.to_numeric(df[col], errors='raise')
    target = pd.to_numeric(df['etiqueta_rf'], errors='coerce')
    positive = (target == 1) & (df['origen_etiqueta'] == POSITIVE)
    negative = ((target == 0) & (df['origen_etiqueta'] == NEGATIVE) &
                (df['estado_etiqueta'] == 'CONTINUIDAD_FINAL_DOCUMENTADA'))
    eligible = ((positive | negative) & df['grado'].between(1, 4) &
                (df['identificacion_extraccion'] == 'codigo_validado') &
                ~df['situacion_final'].isin(['T']) &
                ~df['estado_etiqueta'].isin(['TRANSFERENCIA_O_SITUACION_ESPECIAL', 'EGRESADO']))
    out = df.loc[eligible].copy()
    out['target'] = target[eligible].astype(int)
    if not out[NUMERIC[1:-1]].ge(0).all().all():
        raise ValueError('Conteos académicos inválidos.')
    if not out['promedio_notas_numericas'].dropna().between(0, 20).all():
        raise ValueError('Promedio numérico fuera de escala.')
    return out


def pipeline(classifier):
    return Pipeline([('features', ColumnTransformer([
        ('numeric', SimpleImputer(strategy='median', add_indicator=True, keep_empty_features=True), NUMERIC),
        ('status', OneHotEncoder(handle_unknown='ignore'), ['situacion_final'])])), ('classifier', classifier)])


def metrics(y, probability):
    predicted = (probability >= .5).astype(int)
    both = len(set(y)) == 2
    return {'n': len(y), 'positive': int(sum(y)), 'negative': int(len(y) - sum(y)),
            'precision': float(precision_score(y, predicted, zero_division=0)),
            'recall': float(recall_score(y, predicted, zero_division=0)) if sum(y) else None,
            'f1': float(f1_score(y, predicted, zero_division=0)) if sum(y) else None,
            'pr_auc': float(average_precision_score(y, probability)) if both else None,
            'confusion_matrix_labels_0_1': confusion_matrix(y, predicted, labels=[0, 1]).tolist()}


def train(data, output, test_year=2023, links=None):
    df = pd.read_csv(data, dtype={'estudiante_id': str})
    selected = verified(df)
    if links is None:
        raise ValueError('Se requiere el archivo de vinculaciones individuales como evidencia.')
    evidence = pd.read_csv(links, dtype=str).fillna('')
    required = {'estudiante_id', 'anio_base', 'grado_base', 'fila_acta', 'estado_preliminar'}
    if required - set(evidence) or 'fila_acta' not in selected:
        raise ValueError('Vinculaciones sin campos de evidencia requeridos.')
    def evidence_key(r, year, grade):
        return str(r['estudiante_id']), int(float(r[year])), int(float(r[grade])), int(float(r['fila_acta']))
    linked = {evidence_key(r, 'anio_base', 'grado_base') for _, r in evidence.iterrows()
              if r['estado_preliminar'] == 'DESERCION_REPORTADA'}
    positives = {evidence_key(r, 'anio', 'grado') for _, r in selected[selected.target == 1].iterrows()}
    if not positives.issubset(linked):
        raise ValueError('Etiqueta positiva sin vinculación individual verificable.')
    train_df = selected[selected.anio < test_year]
    test_df = selected[selected.anio == test_year]
    # Corte temporal global: ningún registro futuro entra en entrenamiento.
    if train_df.empty or test_df.empty or set(train_df.target) != {0, 1}:
        raise ValueError('Partición temporal sin ambas clases de entrenamiento o prueba vacía.')
    classifiers = {'random_forest': RandomForestClassifier(n_estimators=300, max_depth=5, min_samples_leaf=3,
                    class_weight='balanced', random_state=42, n_jobs=1),
                   'baseline': DummyClassifier(strategy='prior', random_state=42)}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    report = {'version': 'siagie-annual-v1', 'horizon': 'annual_next_year', 'operational': False,
              'python': platform.python_version(), 'sklearn_version': sklearn.__version__,
              'pandas_version': pd.__version__, 'joblib_version': joblib.__version__, 'numpy_version': np.__version__,
              'created_at': datetime.now(timezone.utc).isoformat(),
              'input_sha256': hashlib.sha256(Path(data).read_bytes()).hexdigest(),
              'individual_links_sha256': hashlib.sha256(Path(links).read_bytes()).hexdigest(),
              'seed': 42, 'features': FEATURES, 'test_year': test_year,
              'input_records': len(df), 'eligible_records': len(selected), 'excluded_records': len(df)-len(selected),
              'eligible_positive': int(selected.target.sum()), 'eligible_negative': int((selected.target == 0).sum()),
              'training_n': len(train_df), 'training_positive': int(train_df.target.sum()),
              'training_negative': int((train_df.target == 0).sum()),
              'label_sources': dict(Counter(selected.origen_etiqueta)),
              'student_overlap': len(set(train_df.estudiante_id) & set(test_df.estudiante_id)),
              'limitations': ['Sin validación prospectiva institucional ni calibración.',
                             'Etiquetas agregadas o pendientes de revisión excluidas.',
                             'Sin históricos bimestrales etiquetados en el paquete.',
                             'Situación final disponible solo para horizonte del siguiente año.'], 'metrics': {}}
    if len(set(test_df.target)) < 2:
        report['limitations'].append('Prueba sin ambas clases: sensibilidad y PR-AUC no estimables.')
    for name, clf in classifiers.items():
        model = pipeline(clf)
        model.fit(train_df[FEATURES], train_df.target)
        probabilities = model.predict_proba(test_df[FEATURES])[:, list(model.classes_).index(1)]
        report['metrics'][name] = metrics(test_df.target.to_numpy(), probabilities)
        if name == 'random_forest':
            artifact = output / 'experimental.joblib'
            joblib.dump(model, artifact)
            report['artifact_sha256'] = hashlib.sha256(artifact.read_bytes()).hexdigest()
    report['release_decision'] = 'BLOCKED_REQUIRES_INDIVIDUAL_LABELS_AND_INDEPENDENT_VALIDATION'
    (output / 'experimental.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--datos', type=Path, required=True)
    p.add_argument('--salida', type=Path, required=True)
    p.add_argument('--test-year', type=int, default=2023)
    p.add_argument('--vinculos', type=Path, required=True)
    args = p.parse_args()
    report = train(args.datos, args.salida, args.test_year, args.vinculos)
    print(json.dumps({k: report[k] for k in ['eligible_records', 'eligible_positive', 'eligible_negative', 'metrics', 'release_decision']}, indent=2))


if __name__ == '__main__':
    main()
