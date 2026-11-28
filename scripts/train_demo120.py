"""Entrenamiento reproducible, únicamente sintético; no lee Referencias_Tesis."""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import sys
import joblib
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix,precision_score,recall_score,f1_score
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend-sidecar'))
from siagie import v3,demo120
PARAMS={'n_estimators':300,'max_depth':5,'min_samples_leaf':3,'class_weight':'balanced_subsample','random_state':20261128,'n_jobs':1}


def train(source,out,report):
    def blocked(*a,**k):raise RuntimeError('Entrenamiento local sin red')
    socket.socket.connect=blocked;socket.create_connection=blocked
    if sklearn.__version__!='1.8.0':raise ValueError('Use .venv-v3 con sklearn 1.8.0.')
    book=load_workbook(source,read_only=True,data_only=False)
    sheet=book['Registro_Estudiantes'];sheet.reset_dimensions();iterator=sheet.iter_rows(values_only=True);headers=next(iterator)
    raw=[{**dict(zip(headers,values)),'_fila':i+2} for i,values in enumerate(iterator) if any(v is not None for v in values)]
    book.close();rows=v3.validate(raw)
    if len(rows)!=120 or len({r['id_estudiante'] for r in rows})!=120:raise ValueError('Se esperan 120 estudiantes únicos.')
    if any(r['errores'] or r['faltantes'] or not r['modo_demostracion'] or r['bimestre']!=1 for r in rows):raise ValueError('Dataset sintético incompatible.')
    labels=np.array([int(r['desercion_posterior']) for r in raw]);ids=[r['id_estudiante'] for r in rows]
    if set(labels)!={0,1}:raise ValueError('Se requieren ambas clases de evaluación.')
    matrix=np.array([[r[k] for k in v3.FEATURES] for r in rows],dtype=float)
    train_idx,test_idx=train_test_split(np.arange(len(rows)),test_size=.25,random_state=20261128,stratify=labels)
    assert not set(ids[i] for i in train_idx)&set(ids[i] for i in test_idx)
    model=RandomForestClassifier(**PARAMS);model.fit(matrix[train_idx],labels[train_idx])
    scores=model.predict_proba(matrix[test_idx])[:,list(model.classes_).index(1)];prediction=(scores>=demo120.THRESHOLD).astype(int)
    tn,fp,fn,tp=confusion_matrix(labels[test_idx],prediction,labels=[0,1]).ravel()
    metrics={'n':len(test_idx),'TP':int(tp),'TN':int(tn),'FP':int(fp),'FN':int(fn),
             'recall':recall_score(labels[test_idx],prediction,zero_division=0),'precision':precision_score(labels[test_idx],prediction,zero_division=0),
             'f1':f1_score(labels[test_idx],prediction,zero_division=0),'matriz_confusion':[[int(tn),int(fp)],[int(fn),int(tp)]]}
    out.parent.mkdir(parents=True,exist_ok=True);joblib.dump(model,out)
    meta={'version':demo120.VERSION,'threshold':demo120.THRESHOLD,'features':v3.FEATURES,'parameters':PARAMS,'sklearn':sklearn.__version__,
          'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'dataset_id':demo120.fingerprint(rows),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),
          'train_ids':[ids[i] for i in train_idx],'test_ids':[ids[i] for i in test_idx],'train_n':len(train_idx),'test_n':len(test_idx),'evaluation':metrics,
          'limitations':'Evaluación reservada de 30 estudiantes sintéticos; etiquetas ficticias sin fecha de desenlace, sin validación temporal, institucional ni calibración. Las predicciones del panel incluyen los 90 casos de entrenamiento y los 30 de evaluación.',
          'future_predictors':[],'references_used_for_training':False}
    out.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    report.parent.mkdir(parents=True,exist_ok=True);report.write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'modelo':meta['version'],'entrenamiento':len(train_idx),'evaluacion':metrics,'dataset_id':meta['dataset_id']},ensure_ascii=True,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,default=demo120.MODEL);p.add_argument('--report',type=Path,default=ROOT/'docs/demo_academica/modelo_demostracion.json')
    a=p.parse_args();train(a.source,a.out,a.report)
