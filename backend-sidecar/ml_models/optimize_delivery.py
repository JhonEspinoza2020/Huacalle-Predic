"""Auditoría y búsqueda temporal acotada. Resultados privados, sin promoción automática."""
import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import joblib
import numpy as np
from openpyxl import load_workbook
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (confusion_matrix,precision_score,recall_score,f1_score,
                            accuracy_score,balanced_accuracy_score,roc_auc_score,average_precision_score)
from sklearn.model_selection import ParameterSampler
from sklearn.pipeline import Pipeline

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from siagie.v3 import FEATURES,validate,rules
from siagie.features import B1Features

THRESHOLDS=[.10,.15,.20,.25,.30,.35,.40,.45,.50]
MONTHS={'enero':1,'febrero':2,'marzo':3,'abril':4,'mayo':5,'junio':6,'julio':7,'agosto':8,
        'septiembre':9,'setiembre':9,'octubre':10,'noviembre':11,'diciembre':12}


def load(path):
    book=load_workbook(path,read_only=True,data_only=True)
    try:
        values=list(book['Registro_Estudiantes'].values)
        return [{**dict(zip(values[0],row)),'_fila':i} for i,row in enumerate(values[1:],2) if row[0] is not None]
    finally: book.close()


def audit(rows):
    groups=defaultdict(list)
    for r in rows: groups[(r['id_estudiante'],r['anio'])].append(r)
    positive={k for k,g in groups.items() if any(r['desercion_posterior']==1 for r in g)}
    checked=validate(rows)
    conflicts=[k for k,g in groups.items() if len({r['desercion_posterior'] for r in g})>1 or
               len({r['mes_desercion'] for r in g if r['desercion_posterior']==1})>1]
    return {'rows':len(rows),'students':len({r['id_estudiante'] for r in rows}),
            'student_years':len(groups),'positive_student_years':len(positive),
            'positive_rows':sum(r['desercion_posterior']==1 for r in rows),
            'by_year':dict(Counter(str(r['anio']) for r in rows)),
            'missing':{k:sum(r.get(k) is None for r in rows) for k in rows[0] if k!='_fila'},
            'verification':dict(Counter(r['estado_verificacion'] for r in rows)),
            'duplicates':len(rows)-len({(r['id_estudiante'],r['anio'],r['bimestre']) for r in rows}),
            'conflicting_student_years':len(conflicts),'invalid_rows':sum(bool(r['errores']) for r in checked),
            'invalid_details':[{'fila':r['fila'],'errors':r['errores']} for r in checked if r['errores']],
            'outcome_limitations':['La columna Confirmado no acredita por sí sola actas ni un evento independiente.',
                'Sin fechas diarias ni estado de matrícula/traslado: esas distinciones no son verificables en este Excel.',
                'Eventos contabilizados por estudiante-año; no se puede descartar un evento repetido entre años sin documentación.']}


def eligible(rows):
    out=[]; excluded=[]
    checked={r['fila']:r for r in validate(rows)}
    for r in rows:
        reason=[]
        if r['bimestre']!=1: reason.append('Horizonte B1 uniforme; otros cortes no usados para entrenamiento')
        if r['estado_verificacion']!='Confirmado' or r['desercion_posterior'] not in (0,1): reason.append('Sin etiqueta confirmada binaria')
        if checked[r['_fila']]['errores']: reason.append('Inconsistencia de entrada')
        if r['desercion_posterior']==1 and MONTHS.get(str(r.get('mes_desercion')).strip().lower(),0)<=5:
            reason.append('Evento no verificablemente posterior al corte B1 conservador de mayo')
        if reason: excluded.append({'fila':r['_fila'],'motivos':reason})
        else: out.append(r)
    return out,excluded


def partitions(rows):
    test=[r for r in rows if r['anio']==2025]; test_ids={r['id_estudiante'] for r in test}
    train=[r for r in rows if r['anio']==2023 and r['id_estudiante'] not in test_ids]
    train_ids={r['id_estudiante'] for r in train}
    val=[r for r in rows if r['anio']==2024 and r['id_estudiante'] not in train_ids|test_ids]
    if any(not group or len({r['desercion_posterior'] for r in group})<2 for group in (train,val)):
        raise ValueError('Entrenamiento/validación sin ambas clases; no optimizar.')
    assert not ({r['id_estudiante'] for r in val}&(train_ids|test_ids))
    assert not train_ids&test_ids
    return train,val,test


def matrix(rows):
    return np.array([[float(r[k]) if r.get(k) is not None else np.nan for k in FEATURES] for r in rows]),np.array([r['desercion_posterior'] for r in rows])


def metrics(y,scores,threshold):
    pred=np.asarray(scores)>=threshold;tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return {**{k:int(v) for k,v in zip(['TN','FP','FN','TP'],[tn,fp,fn,tp])},'n':len(y),'positives':int(sum(y)),
        'recall':float(recall_score(y,pred,zero_division=0)) if sum(y) else None,
        'precision':float(precision_score(y,pred,zero_division=0)),'f1':float(f1_score(y,pred,zero_division=0)),
        'accuracy':float(accuracy_score(y,pred)),'balanced_accuracy':float(balanced_accuracy_score(y,pred)),
        'specificity':float(tn/(tn+fp)) if tn+fp else None,'fpr':float(fp/(tn+fp)) if tn+fp else None,
        'false_discovery_rate':float(fp/(tp+fp)) if tp+fp else None,
        'roc_auc':float(roc_auc_score(y,scores)) if len(set(y))==2 else None,
        'average_precision':float(average_precision_score(y,scores)) if len(set(y))==2 else None,
        'alerts':int(sum(pred)),'threshold':threshold,'confusion_matrix':[[int(tn),int(fp)],[int(fn),int(tp)]]}


def create_model(params):
    return Pipeline([('corte_B1',B1Features()),('imputar',SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True)),
                     ('rf',RandomForestClassifier(**params,random_state=2026,n_jobs=1))])


def choose(experiments,max_fpr,max_alerts=None):
    valid=[r for r in experiments if r['metrics']['fpr'] is not None and r['metrics']['fpr']<=max_fpr and
           (max_alerts is None or r['metrics']['alerts']<=max_alerts)]
    if not valid:return None
    return sorted(valid,key=lambda r:(-r['metrics']['recall'],-r['metrics']['precision'],
                 r['params']['n_estimators'],r['params']['max_depth'] or 999,r['id'],-r['threshold']))[0]


def run(source,out,base_model,max_fpr=None,max_alerts=None):
    start=time.perf_counter();rows=load(source);report=audit(rows); valid,excluded=eligible(rows)
    train,val,test=partitions(valid);X,y=matrix(train);XV,yv=matrix(val);XT,yt=matrix(test)
    base_params=dict(n_estimators=300,max_depth=4,min_samples_leaf=2,class_weight='balanced_subsample',max_features='sqrt',bootstrap=True,min_samples_split=2)
    candidates=[base_params,{**base_params,'class_weight':None},{**base_params,'class_weight':'balanced'}]
    space={'n_estimators':[100,200,300,500],'max_depth':[3,5,8,12,None],'min_samples_split':[2,5,10],
           'min_samples_leaf':[1,2,3,5],'max_features':['sqrt','log2'],
           'class_weight':[None,'balanced','balanced_subsample'],'bootstrap':[True,False]}
    candidates+=list(ParameterSampler(space,n_iter=15,random_state=2026));experiments=[]
    for index,params in enumerate(candidates):
        model=create_model(params);model.fit(X,y);scores=model.predict_proba(XV)[:,list(model.classes_).index(1)]
        for threshold in THRESHOLDS: experiments.append({'id':index,'params':params,'threshold':threshold,'metrics':metrics(yv,scores,threshold)})
    # Elección fijada SOLO con validación; cada escenario tiene presupuesto exploratorio, no institucional.
    scenarios={str(limit):choose(experiments,limit,max_alerts) for limit in [.10,.20,.30,.50]}
    if max_fpr is not None: scenarios['configured']=choose(experiments,max_fpr,max_alerts)
    final_train=[r for r in valid if r['anio'] in (2023,2024) and r['id_estudiante'] not in {r['id_estudiante'] for r in test}]
    XF,yf=matrix(final_train);results={};out=Path(out);out.mkdir(parents=True,exist_ok=True)
    for name,selected in scenarios.items():
        if selected is None:results[name]={'status':'no_valid_candidate'};continue
        model=create_model(selected['params']);model.fit(XF,yf);scores=model.predict_proba(XT)[:,list(model.classes_).index(1)]
        threshold=selected['threshold'];school=np.array([rules(r)['nivel']=='ALTO' for r in test])
        hybrid=np.maximum(scores>=threshold,school).astype(float)
        path=out/('candidate_'+name+'.joblib');joblib.dump({'pipeline':model,'features':FEATURES,'umbral':threshold,'corte':'B1','version':'RF-2026-11-27-'+name},path)
        results[name]={'selection':selected,'retrospective_2025_rf':metrics(yt,scores,threshold),
            'retrospective_2025_hybrid_high':metrics(yt,hybrid,.5),'artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'false_negatives':[{'id_estudiante':r['id_estudiante'],'anio':r['anio'],'grado':r['grado'],'cutoff':'B1: cierre no posterior a mayo',
                               'features':{k:r.get(k) for k in FEATURES},'score':float(s),'threshold':threshold,'outcome':1,
                               'missing':[k for k in FEATURES if r.get(k) is None],
                               'interpretation':'No atribuir causalidad; patrón no detectado en muestra pequeña.'}
                              for r,s in zip(test,scores) if r['desercion_posterior']==1 and s<threshold]}
    old=joblib.load(base_model);old_scores=old['pipeline'].predict_proba(XT)[:,1]
    school_high=np.array([rules(r)['nivel']=='ALTO' for r in test])
    report.update(source_sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest(),features=FEATURES,
        derived_features=['proporcion_C','proporcion_BC','proporcion_inasistencias','cantidad_ausentes'],excluded=excluded,
        eligible_B1=len(valid),partitions={name:{'n':len(group),'positive':sum(r['desercion_posterior'] for r in group)} for name,group in [('train_2023',train),('validation_2024',val),('retrospective_2025',test),('final_train',final_train)]},
        scenarios=results,validation_experiments=experiments,base_v3_on_v2=metrics(yt,old_scores,old['umbral']),
        base_v3_hybrid_on_v2=metrics(yt,np.maximum(old_scores>=old['umbral'],school_high).astype(float),.5),
        rules_only_on_v2=metrics(yt,school_high.astype(float),.5),
        versions={'python':platform.python_version(),'sklearn':sklearn.__version__,'numpy':np.__version__,'joblib':joblib.__version__},seed=2026,
        generalization='Nuevas personas: particiones temporales disjuntas por ID; 2025 ya examinado, evaluación retrospectiva exploratoria.',
        operational_decision='KEEP_V3: sin presupuesto institucional acordado ni prueba final independiente; candidatos privados no promovidos.',
        elapsed_seconds=time.perf_counter()-start,created_at=datetime.now(timezone.utc).isoformat())
    (out/'audit_search.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['rows','students','student_years','positive_student_years','invalid_rows','partitions','base_v3_on_v2','operational_decision','elapsed_seconds']},indent=2))
    print(json.dumps({name:r.get('retrospective_2025_rf',r) for name,r in results.items()},indent=2))
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--base-model',type=Path,required=True);p.add_argument('--max-fpr',type=float);p.add_argument('--max-alerts',type=int)
    a=p.parse_args();run(a.data,a.out,a.base_model,a.max_fpr,a.max_alerts)
