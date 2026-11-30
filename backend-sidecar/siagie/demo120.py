"""Modelo y cohorte exclusivamente sintéticos; V3 institucional permanece independiente."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
from . import v3

ROOT=Path(__file__).resolve().parents[2]
RESOURCE=ROOT/'backend-sidecar/resources/demo120'
MODEL=ROOT/'backend-sidecar/private/demo120/model.joblib'
VERSION='RF-DEMO-120-B1'
THRESHOLD=.5


def fingerprint(rows):
    fields=['id_estudiante','anio','bimestre',*v3.FEATURES]
    values=sorted([[r[k] for k in fields] for r in rows],key=lambda r:(r[0],r[1],r[2]))
    return hashlib.sha256(json.dumps(values,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def manifest():
    path=Path(os.environ.get('HUACALLE_DEMO_MODEL',MODEL))
    try:
        meta=json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
        if meta['features']!=v3.FEATURES or meta['version']!=VERSION or meta['threshold']!=THRESHOLD:
            raise ValueError()
        if hashlib.sha256(path.read_bytes()).hexdigest()!=meta['sha256']:raise ValueError()
        return path,meta
    except (OSError,KeyError,ValueError):
        raise ValueError('Modelo de demostración no preparado. Ejecute la preparación local del curso.') from None


def predict(rows):
    path,meta=manifest()
    python=Path(os.environ.get('SIAGIE_V3_PYTHON',ROOT/'.venv-v3/Scripts/python.exe'))
    payload={'matrix':[[r[k] for k in v3.FEATURES] for r in rows]}
    try:
        completed=subprocess.run([str(python),str(Path(__file__).with_name('demo120_worker.py')),str(path)],
                                 input=json.dumps(payload),text=True,capture_output=True,check=True,timeout=45)
        scores=json.loads(completed.stdout)['scores']
        if len(scores)!=len(rows) or any(not math.isfinite(v) or not 0<=v<=1 for v in scores):raise ValueError()
        return scores,meta
    except (OSError,subprocess.SubprocessError,KeyError,ValueError):
        raise ValueError('No se pudo ejecutar el modelo local de demostración.') from None


def evaluate(rows):
    if any(not r['modo_demostracion'] or r['bimestre']!=1 or r['faltantes'] or r['errores'] for r in rows):
        raise ValueError('El modelo de demostración requiere filas sintéticas completas de B1.')
    scores,meta=predict(rows);results=[]
    train=set(meta['train_ids']);test=set(meta['test_ids'])
    for row,score in zip(rows,scores):
        rules=v3.rules(row);positive=score>=THRESHOLD;rule_alert=rules['nivel'] in ('MEDIO','ALTO')
        origin='ambos' if positive and rule_alert else 'modelo' if positive else 'reglas' if rule_alert else 'ninguno'
        final='ALTO' if positive else rules['nivel']
        results.append({**row,'rf':{'disponible':True,'version':VERSION,'umbral':THRESHOLD,'puntuacion':score,'clasificacion':'ALERTA' if positive else 'CONTINUIDAD',
                                    'particion':'evaluacion' if row['id_estudiante'] in test else 'entrenamiento' if row['id_estudiante'] in train else 'externo'},
                        'reglas':rules,'nivel_final':final,'origen_alerta':origin,'version_reglas':'seguimiento-bimestral-v1',
                        'score_random_forest':score,'prediccion_random_forest':'ALERTA' if positive else 'CONTINUIDAD','alerta_reglas':rules['nivel'],
                        'alerta_final':final,'motivos_alerta':rules['motivos']+(['Random Forest identifica riesgo.'] if positive else []),
                        'recomendacion':'Revisar el caso y registrar el seguimiento que corresponda.'})
    return results
