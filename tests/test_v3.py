import io
import socket
from pathlib import Path
import pytest
from openpyxl import Workbook
from app_loader import load_app_module
from siagie import v3


def row(**overrides):
    return {**dict.fromkeys(v3.FEATURES,0),'id_estudiante':'FIXTURE-V3','anio':2026,'grado':1,
            'bimestre':1,'dias_clase_registrados':40,'competencias_A':10,'_fila':2,**overrides}


def excel(rows):
    book=Workbook();sheet=book.active;sheet.title='Registro_Estudiantes'
    keys=list(rows[0]);sheet.append(keys)
    for r in rows:sheet.append([r.get(k) for k in keys])
    out=io.BytesIO();book.save(out);out.seek(0);return out


def test_contract_drops_future_fields():
    r=row(desercion_posterior=1,mes_desercion=9,estado_verificacion='Confirmado',reincorporacion_posterior=1)
    records=v3.read_excel(excel([r]).getvalue())
    assert not {'desercion_posterior','mes_desercion','estado_verificacion','reincorporacion_posterior'}&records[0].keys()


def test_training_rejects_positive_before_prediction_cutoff():
    from ml_models.reproduce_v3 import prepare
    with pytest.raises(ValueError,match='posterior al corte'):
        prepare([row(desercion_posterior=1,estado_verificacion='Confirmado',mes_desercion='Marzo')])


def test_missing_is_not_zero_and_sequence_complete_only():
    r=v3.validate([row(faltas_acumuladas=None,faltas_bimestre=4)])[0]
    assert r['faltas_acumuladas']==4
    r=v3.validate([row(bimestre=2,faltas_acumuladas=None)])[0]
    assert r['faltas_acumuladas'] is None
    assert v3.evaluate([r])[0]['nivel_final']=='INFORMACIÓN INSUFICIENTE'


@pytest.mark.parametrize('change',[{'faltas_bimestre':41},{'faltas_consecutivas_max':5},
                                  {'faltas_acumuladas':4},{'grado':2.5},{'dias_clase_registrados':0}])
def test_invalid_counts(change):
    assert v3.validate([row(**change)])[0]['errores']


def test_duplicates_and_missing_features():
    assert v3.validate([row(),row()])[1]['errores']
    r=v3.validate([row(tardanzas_acumuladas=None)])[0]
    assert v3.rules(r)['nivel']=='INFORMACIÓN INSUFICIENTE'


@pytest.mark.parametrize('absence,poor,expected',[(10,5,'ALTO'),(0,5,'MEDIO'),(10,0,'MEDIO'),(0,0,'BAJO')])
def test_independent_rules(absence,poor,expected):
    assert v3.rules(row(faltas_bimestre=absence,competencias_C=poor))['nivel']==expected


def test_hybrid_never_removes_strong_rule(monkeypatch):
    monkeypatch.setattr(v3,'predict',lambda rows:[.01]*len(rows))
    r=v3.validate([row(faltas_bimestre=10,faltas_acumuladas=10,competencias_C=5)])[0]
    result=v3.evaluate([r])[0]
    assert result['rf']['clasificacion']=='CONTINUIDAD'
    assert result['nivel_final']=='ALTO'
    assert not v3.evaluate([{**r,'bimestre':2}])[0]['rf']['disponible']


@pytest.mark.parametrize('value,expected',[(0,'C'),(10,'C'),(11,'B'),(14,'B'),(15,'A'),(17,'A'),(18,'AD'),(20,'AD'),('A','A')])
def test_grade_scales(value,expected):
    assert v3.normalize_grade(value)['categoria']==expected
    assert v3.normalize_grade(value)['original']==value


def test_new_scale_blocks_rf_and_preserves_originals():
    r=v3.validate([row(notas_vigesimales='9;15;18')])[0]
    assert [g['original'] for g in r['notas_originales']]==['9','15','18']
    result=v3.evaluate([r])[0]
    assert not result['rf']['disponible'] and 'Escala nueva' in result['rf']['motivo']


def test_real_artifact_offline(monkeypatch):
    artifact = v3.ROOT / 'backend-sidecar/private/v3/model.joblib'
    if not artifact.is_file():
        pytest.skip('Instale artefacto privado V3')
    monkeypatch.setenv('SIAGIE_V3_MODEL', str(artifact))
    def blocked(*a,**kw): raise AssertionError('No usar red')
    monkeypatch.setattr(socket.socket,'connect',blocked)
    monkeypatch.setattr(socket,'create_connection',blocked)
    result=v3.evaluate(v3.validate([row()]))[0]
    assert result['rf']['disponible'],result['rf']
    assert 0<=result['rf']['puntuacion']<=1


def test_corrupt_model_and_wrong_features(tmp_path,monkeypatch):
    monkeypatch.setenv('SIAGIE_V3_MODEL',str(tmp_path/'bad.joblib'))
    result=v3.evaluate(v3.validate([row()]))[0]
    assert not result['rf']['disponible'] and 'corrupto' in result['rf']['motivo']


def test_api_preview_confirm_and_visibility(isolated_db,tmp_path,monkeypatch):
    app=load_app_module().app;app.config['SIAGIE_PRIVATE_DIR']=str(tmp_path/'files')
    client=app.test_client();s=next(s for s in client.get('/api/siagie/opciones').json['secciones'] if s['nivel_educativo']=='secundaria')
    response=client.post('/api/siagie/v3/preview',data={'seccion_id':str(s['id']),'file':(excel([row(anio=s['anio'],grado=s['grado'],desercion_posterior=1)]),'fixture.xlsx')})
    assert response.status_code==200,response.json
    assert 'desercion_posterior' not in str(response.json)
    identifier=response.json['id']
    assert client.post(f'/api/siagie/v3/{identifier}/confirm',json={}).status_code==200
    assert client.post(f'/api/siagie/v3/{identifier}/confirm',json={}).json['estado']=='ya_confirmado'
    data=client.get('/api/siagie/v3/resultados').json
    assert data['total']==1 and data['registros'][0]['rf']['disponible']
    assert client.get('/api/siagie/v3/reporte').status_code==200
    import auth_guard,siagie.v3_routes as routes
    user={'id':99,'rol':'docente','docente_id':999}
    monkeypatch.setattr(auth_guard,'get_current_user',lambda:user)
    monkeypatch.setattr(routes,'get_current_user',lambda:user)
    assert client.get('/api/siagie/v3/resultados').json['total']==0
    user['rol']='lectura'
    assert client.get('/api/siagie/v3/resultados').status_code==403
