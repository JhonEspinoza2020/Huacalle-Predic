import numpy as np
import pytest
from ml_models.optimize_delivery import partitions,choose,eligible
from siagie.features import B1Features
from siagie import v3
from test_v3 import row,excel
from app_loader import load_app_module


def labeled(identifier,year,target):
    return row(id_estudiante=identifier,anio=year,desercion_posterior=target,
               estado_verificacion='Confirmado',mes_desercion='Agosto' if target else None)


def test_temporal_split_excludes_future_and_repeated_people():
    rows=[labeled('t0',2023,0),labeled('t1',2023,1),labeled('v0',2024,0),labeled('v1',2024,1),
          labeled('future',2025,1),labeled('future',2023,0),labeled('t1',2024,1)]
    train,val,test=partitions(rows)
    ids=lambda g:{r['id_estudiante'] for r in g}
    assert not ids(train)&ids(test) and not ids(train)&ids(val) and not ids(val)&ids(test)
    assert all(r['anio']==2023 for r in train) and all(r['anio']==2024 for r in val)


def test_budget_selection_refuses_excessive_false_alerts():
    params={'n_estimators':100,'max_depth':3}
    experiments=[{'id':0,'params':params,'threshold':.1,'metrics':{'fpr':1.,'alerts':19,'recall':1.,'precision':.1}},
                 {'id':1,'params':params,'threshold':.5,'metrics':{'fpr':.1,'alerts':2,'recall':.5,'precision':.5}}]
    assert choose(experiments,.2,3)['id']==1
    assert choose(experiments,.05,1) is None


def test_training_rejects_unknown_outcome_and_incompatible_cutoff():
    rows=[labeled('one',2023,1),labeled('two',2024,1),labeled('three',2025,0)]
    rows[1]['mes_desercion']='Marzo';rows[2]['estado_verificacion']='Pendiente'
    valid,excluded=eligible(rows)
    assert len(valid)==1 and valid[0]['id_estudiante']=='one'
    assert len(excluded)==2


def test_feature_ratios_preserve_missing_not_failure_grade():
    raw=np.array([[1,0,0,0,40,0,0,10,0,0,0],[1,np.nan,np.nan,0,0,0,0,0,0,0,0]],float)
    derived=B1Features().fit_transform(raw)
    assert derived[0,-4]==0 and derived[0,-2]==0
    assert np.isnan(derived[1,-4]) and np.isnan(derived[1,-2])
    assert derived[1,-1]==2


def test_hybrid_aliases_and_provenance_preserve_rules(monkeypatch):
    monkeypatch.setattr(v3,'predict',lambda rows:[.1])
    result=v3.evaluate(v3.validate([row(faltas_bimestre=10,faltas_acumuladas=10,competencias_C=5)]))[0]
    assert result['alerta_final']=='ALTO' and result['prediccion_random_forest']=='CONTINUIDAD'
    assert result['origen_alerta']=='reglas' and result['score_random_forest']==.1
    assert result['version_reglas']=='seguimiento-bimestral-v1'


def test_fresh_import_same_values_keeps_analysis_timestamp(isolated_db,tmp_path):
    app=load_app_module().app;app.config['SIAGIE_PRIVATE_DIR']=str(tmp_path/'files');client=app.test_client()
    section=next(s for s in client.get('/api/siagie/opciones').json['secciones'] if s['nivel_educativo']=='secundaria')
    source=row(anio=section['anio'],grado=section['grado'])
    for _ in range(2):
        p=client.post('/api/siagie/v3/preview',data={'seccion_id':str(section['id']),'file':(excel([source]),'fixture.xlsx')})
        confirmed=client.post('/api/siagie/v3/'+p.json['id']+'/confirm',json={})
        assert confirmed.status_code==200
        r=client.get('/api/siagie/v3/resultados').json['registros'][0]
        if _==0: timestamp=r['analizado_en']
        else: assert r['analizado_en']==timestamp
