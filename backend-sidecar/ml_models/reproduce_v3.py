#!/usr/bin/env python3
"""Huacalle-Predic: experimento B1, validación 2024 y test 2025, evitando estudiantes repetidos.
Uso: python reproduce_v3.py archivo.xlsx carpeta_salida_privada
Requiere: openpyxl, numpy, scikit-learn 1.8.0, joblib.
"""
import csv, json, sys, pathlib
from collections import Counter
import numpy as np
from openpyxl import load_workbook
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score, balanced_accuracy_score
import joblib

FEATURES=['grado','faltas_bimestre','faltas_acumuladas','faltas_consecutivas_max','dias_clase_registrados','tardanzas_acumuladas','competencias_AD','competencias_A','competencias_B','competencias_C','repitio_anio_anterior']
TARGET='desercion_posterior'

def load(path):
    book=load_workbook(path,read_only=True,data_only=True)
    try:
        matrix=list(book['Registro_Estudiantes'].values)
        return [dict(zip(matrix[0],row)) for row in matrix[1:] if row[0] is not None]
    finally:
        book.close()
def prepare(records):
    valid=[];excluded=[]
    for r in records:
        reasons=[]
        if r.get('estado_verificacion')!='Confirmado':reasons.append('desenlace no confirmado')
        if int(r['bimestre'])!=1:reasons.append('no es el corte uniforme B1')
        if r.get(TARGET) not in (0,1):reasons.append('etiqueta no binaria')
        if reasons:
            excluded.append((r, '; '.join(reasons)));continue
        if r[TARGET]==1:
            # Convención explícita de este experimento: corte B1 no posterior a mayo.
            # Sin fecha verificable posterior al corte no se incorpora un positivo.
            months={'junio':6,'julio':7,'agosto':8,'septiembre':9,'setiembre':9,'octubre':10,'noviembre':11,'diciembre':12}
            if str(r.get('mes_desercion','')).strip().lower() not in months:
                raise ValueError('Desenlace positivo sin fecha posterior al corte B1 verificable; revisar antes de entrenar.')
        valid.append(r)
    if len(set((r['id_estudiante'],r['anio']) for r in valid))!=len(valid):
        raise ValueError('duplicados estudiante-año B1')
    return valid,excluded

def matrix(records):
    X=np.array([[float(r[k]) if r.get(k) is not None else np.nan for k in FEATURES] for r in records],float)
    return X,np.array([int(r[TARGET]) for r in records],dtype=int)

def make_model(seed=2026):
    return Pipeline([('imputar',SimpleImputer(strategy='median',add_indicator=False)),('rf',RandomForestClassifier(n_estimators=300,max_depth=4,min_samples_leaf=2,class_weight='balanced_subsample',random_state=seed,n_jobs=1))])

def score(y,prob,threshold):
    pred=(prob>=threshold).astype(int)
    cm=confusion_matrix(y,pred,labels=[0,1]);tn,fp,fn,tp=cm.ravel()
    return dict(n=len(y),positivos=int(sum(y)),umbral=float(threshold),TN=int(tn),FP=int(fp),FN=int(fn),TP=int(tp),recall=float(recall_score(y,pred,zero_division=0)),precision=float(precision_score(y,pred,zero_division=0)),f1=float(f1_score(y,pred,zero_division=0)),balanced_accuracy=float(balanced_accuracy_score(y,pred)))

def write_csv(file,rows,headers=None):
    if not rows:return
    if headers is None:headers=list(rows[0])
    with open(file,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,headers,extrasaction='ignore');w.writeheader();w.writerows(rows)

def run(source,out):
    out.mkdir(parents=True,exist_ok=True)
    original=load(source);valid,exc=prepare(original)
    by_year={y:[r for r in valid if int(r['anio'])==y] for y in [2023,2024,2025]}
    test=by_year[2025]
    ids_test={r['id_estudiante'] for r in test}
    train=by_year[2023]
    ids_train={r['id_estudiante'] for r in train}
    # Elegir el umbral usando 2024 sin personas de entrenamiento ni de 2025.
    validation=[r for r in by_year[2024] if r['id_estudiante'] not in ids_train|ids_test]
    if len(train)<5 or len(validation)<3 or len(test)<3 or len(set(r[TARGET] for r in train))<2:
        raise ValueError('Muestra insuficiente para el experimento temporal especificado')
    X_train,y_train=matrix(train)
    model=make_model();model.fit(X_train,y_train)
    X_val,y_val=matrix(validation);p_val=model.predict_proba(X_val)[:,1]
    # Elegir umbral sin consultar el test: máxima F2 para priorizar recall, desempate menos FP.
    candidates=[0.05,0.10,0.15,0.20,0.25,0.30,0.35,0.40,0.45,0.50]
    def fbeta(y,p,t,beta=2):
        a=score(y,p,t);pr=a['precision'];rec=a['recall'];return (1+beta*beta)*pr*rec/(beta*beta*pr+rec) if pr+rec>0 else 0
    scored=[(t,score(y_val,p_val,t),fbeta(y_val,p_val,t)) for t in candidates]
    threshold=sorted(scored,key=lambda x:(-x[2],x[1]['FP'],-x[0]))[0][0]
    # Reentrenar con todos los casos elegibles 2023-24, excluyendo personas reservadas para test.
    final_train=[r for r in valid if r['anio'] in (2023,2024) and r['id_estudiante'] not in ids_test]
    X_final,y_final=matrix(final_train)
    final_model=make_model();final_model.fit(X_final,y_final)
    X_test,y_test=matrix(test);p_test=final_model.predict_proba(X_test)[:,1]
    results=[]
    for name,predprob,t,y in [('validation_rf_0_50',p_val,.5,y_val),('validation_rf_umbral_optimizado',p_val,threshold,y_val),('test_2025_rf_0_50',p_test,.5,y_test),('test_2025_rf_umbral_optimizado',p_test,threshold,y_test),('test_2025_siempre_alerta',np.ones(len(test)),.5,y_test),('test_2025_siempre_continua',np.zeros(len(test)),.5,y_test)]:
        results.append({'modelo':name,**score(y,predprob,t)})
    write_csv(out/'metricas.csv',results)
    decisions=[{'anio':r['anio'],'id_estudiante':r['id_estudiante'],'desercion_real':r[TARGET],'probabilidad_rf':round(float(p),5),'alerta_rf_umbral':int(p>=threshold),'alerta_rf_0_50':int(p>=.5)} for r,p in zip(test,p_test)]
    write_csv(out/'predicciones_test_2025.csv',decisions)
    write_csv(out/'validacion_umbral.csv',[{'umbral':t,'f2':round(f2,5),**stat} for t,stat,f2 in scored])
    write_csv(out/'dataset_b1_confirmado.csv',valid)
    summary={
      'archivo':source.name,'filas_originales':len(original),'estudiantes_unicos':len(set(r['id_estudiante'] for r in original)),
      'confirmados_b1':len(valid),'excluidos_por_estado':sum(r['estado_verificacion']!='Confirmado' for r in original),
      'train_2023':{'n':len(train),'positivos':int(y_train.sum())},
      'validation_2024_exclusiva':{'n':len(validation),'positivos':int(y_val.sum())},
      'train_final_2023_2024_sin_test':{'n':len(final_train),'positivos':int(y_final.sum())},
      'test_2025':{'n':len(test),'positivos':int(y_test.sum())},
      'umbral_elegido_en_validacion':threshold,
      'metrics':results,
      'excluded_2024_val_due_to_id_overlap':len(by_year[2024])-len(validation),
      'features':FEATURES
    }
    (out/'resumen.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    joblib.dump({'pipeline':final_model,'features':FEATURES,'umbral':threshold,'corte':'B1','objetivo':'desercion posterior al primer bimestre'},out/'modelo_random_forest_v3_B1.joblib')
    print(json.dumps(summary,indent=2,ensure_ascii=False))

if __name__=='__main__':
    source=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data/dataset_desercion_bimestral_ampliado(1).xlsx')
    out=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else '/mnt/data/Huacalle_Predic_Excel_Real_Experimento')
    run(source,out)
