import io,json,hashlib
import zipfile
from pathlib import Path
import pytest
from openpyxl import load_workbook
from app_loader import load_app_module
from database.repository import get_connection
from siagie import v3,demo120,followup_store

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'backend-sidecar/resources/demo120/Dataset_Simulado_120.xlsx'

@pytest.fixture
def course(isolated_db,tmp_path):
    app=load_app_module().app;app.config['SIAGIE_PRIVATE_DIR']=str(tmp_path/'uploads')
    with get_connection() as c:
        c.execute('INSERT OR IGNORE INTO configuracion_anio_escolar(anio) VALUES(2026)')
        year=c.execute('SELECT id FROM configuracion_anio_escolar WHERE anio=2026').fetchone()[0]
        for grade in range(1,6):c.execute("INSERT INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion,tutor_id) SELECT ?,'secundaria',?,'A',1 WHERE NOT EXISTS(SELECT 1 FROM secciones WHERE anio_escolar_id=? AND nivel_educativo='secundaria' AND grado=? AND seccion='A')",(year,grade,year,grade))
    return app.test_client()

def import_course(client,extension='xlsx'):
    path=SOURCE if extension=='xlsx' else SOURCE.with_suffix('.csv')
    response=client.post('/api/siagie/v3/preview',data={'file':(io.BytesIO(path.read_bytes()),path.name)})
    assert response.status_code==200,response.json
    assert response.json['total']==120 and response.json['errores']==0,response.json
    assert response.json['identidades']==120
    assert response.json['registros'][0]['nombre']=='Lucía Renata Quispe Sánchez'
    assert 'desercion_posterior' not in str(response.json)
    confirmed=client.post('/api/siagie/v3/'+response.json['id']+'/confirm',json={})
    assert confirmed.status_code==200,confirmed.json
    return response,confirmed

def test_import_all_names_real_inference_and_no_duplicates(course):
    _,confirmed=import_course(course)
    assert all(r['rf']['version']==demo120.VERSION and r['rf']['disponible'] for r in confirmed.json['registros'])
    first=course.get('/api/siagie/v3/resultados?tipo_datos=demostracion').json
    assert first['total']==120 and first['conteos']['identificadores_unicos']==120
    assert all(r['identidad']['nombre'] and r['identidad']['ficticia'] for r in first['registros'])
    assert sum(first['resumen_estudiantes'].values())==120
    import_course(course,'csv')
    assert course.get('/api/siagie/v3/resultados?tipo_datos=demostracion').json==first
    assert course.get('/api/siagie/v3/resultados?tipo_datos=institucional').json['total']==0
    with get_connection() as c:
        assert c.execute('SELECT COUNT(*) FROM siagie_v3_records').fetchone()[0]==120
        assert all(len(json.loads(r['history']))==1 for r in c.execute('SELECT history FROM siagie_v3_records'))

def test_metrics_use_only_reserved_students_and_original_labels():
    _,meta=demo120.manifest()
    assert len(meta['train_ids'])==90 and len(meta['test_ids'])==30
    assert not set(meta['train_ids'])&set(meta['test_ids'])
    assert meta['features']==v3.FEATURES and not meta['references_used_for_training']
    rows=v3.validate(v3.read_excel(SOURCE.read_bytes()))
    selected=[r for r in rows if r['id_estudiante'] in meta['test_ids']]
    scores,_=demo120.predict(selected)
    book=load_workbook(SOURCE,read_only=True,data_only=True);s=book['Registro_Estudiantes'];s.reset_dimensions();it=s.iter_rows(values_only=True);headers=next(it)
    labels={r['id_estudiante']:int(r['desercion_posterior']) for r in (dict(zip(headers,row)) for row in it)};book.close()
    tp=fp=tn=fn=0
    for r,score in zip(selected,scores):
        y=labels[r['id_estudiante']];p=score>=.5
        tp+=bool(y and p);fp+=bool(not y and p);tn+=bool(not y and not p);fn+=bool(y and not p)
    assert {k:meta['evaluation'][k] for k in ['TP','FP','TN','FN']}=={'TP':tp,'FP':fp,'TN':tn,'FN':fn}
    assert meta['evaluation']['n']==30 and meta['threshold']==.5

def test_followup_utf8_updates_preserve_original_and_permissions(course,monkeypatch):
    import_course(course)
    body={'id_estudiante':'DEMO_001','anio':2026,'bimestre':1,'tipo':'contacto','nota':'Atención académica: Lucía y su familia.','responsable':'Docente de prueba','fecha':'2026-11-28','estado':'pendiente'}
    result=course.post('/api/siagie/v3/seguimiento',json=body);assert result.status_code==201
    scope='/api/siagie/v3/seguimiento?tipo_datos=demostracion'
    row=course.get(scope).json['acciones'][0]
    assert row['nota']==body['nota'] and row['estado']=='pendiente'
    response=course.patch('/api/siagie/v3/seguimiento/'+str(row['id']),json={**body,'nota':'Seguimiento realizado: conversación de orientación.','estado':'realizado','version':row['version']})
    assert response.status_code==200
    updated=course.get(scope).json['acciones'][0]
    assert updated['historial'][0]['nota']==body['nota'] and updated['version']==2
    assert course.patch('/api/siagie/v3/seguimiento/'+str(row['id']),json={**body,'version':1}).status_code==409
    assert followup_store.display_text('OrientaciÃ³n acadÃ©mica')=='Orientación académica'
    assert followup_store.display_text('¿Cómo está Lucía?')=='¿Cómo está Lucía?'
    import auth_guard,siagie.v3_routes as routes
    user={'id':99,'rol':'docente','docente_id':999}
    monkeypatch.setattr(auth_guard,'get_current_user',lambda:user);monkeypatch.setattr(routes,'get_current_user',lambda:user)
    assert course.get(scope).json['total']==0
    assert course.patch('/api/siagie/v3/seguimiento/'+str(row['id']),json={**body,'version':2}).status_code==404

def test_thesis_reference_does_not_replace_measured_metrics(course):
    response=course.get('/api/siagie/v3/evaluacion-demo');assert response.status_code==200
    assert response.json['evaluacion']['n']==30
    assert response.json['escenario_tesis']['TP']==34
    assert response.json['evaluacion']['TP']!=response.json['escenario_tesis']['TP']


def test_course_does_not_delete_previous_synthetic_records(course):
    from test_v3 import row,excel
    old=course.post('/api/siagie/v3/preview',data={'file':(excel([row(id_estudiante='ANTERIOR',anio=2026,grado=1,seccion='A',nivel_educativo='secundaria',modo_demostracion='SI')]),'anterior.xlsx')})
    assert old.status_code==200 and old.json['errores']==0
    assert course.post('/api/siagie/v3/'+old.json['id']+'/confirm',json={}).status_code==200
    import_course(course)
    assert course.get('/api/siagie/v3/resultados?tipo_datos=demostracion').json['total']==120
    archived=course.get('/api/siagie/v3/resultados?tipo_datos=demostracion&conjunto=anteriores').json
    assert archived['total']==1 and archived['registros'][0]['id_estudiante']=='ANTERIOR'
    with get_connection() as c:assert c.execute('SELECT COUNT(*) FROM siagie_v3_records').fetchone()[0]==121


def test_zip_cannot_route_two_cohorts_through_one_model(course):
    content=io.BytesIO()
    with zipfile.ZipFile(content,'w') as z:
        z.writestr('curso.xlsx',SOURCE.read_bytes())
        z.writestr('anterior.xlsx',(ROOT/'backend-sidecar/resources/v3/Demostracion_Ficticia_V3.xlsx').read_bytes())
    content.seek(0)
    response=course.post('/api/siagie/v3/preview',data={'file':(content,'mezcla.zip')})
    assert response.status_code==400 and 'modelos distintos' in response.json['error']
    with get_connection() as c:assert c.execute('SELECT COUNT(*) FROM siagie_v3_records').fetchone()[0]==0
