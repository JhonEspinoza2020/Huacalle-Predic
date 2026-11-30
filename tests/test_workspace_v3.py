import io
import json
import zipfile
from pathlib import Path
import pytest
from app_loader import load_app_module
from database.repository import get_connection
from siagie import v3
from test_v3 import row,excel


@pytest.fixture
def workspace(isolated_db,tmp_path):
    app=load_app_module().app
    app.config['SIAGIE_PRIVATE_DIR']=str(tmp_path/'uploads')
    with get_connection() as c:
        for year in (2023,2024):
            c.execute('INSERT OR IGNORE INTO configuracion_anio_escolar(anio) VALUES(?)',(year,))
            y=c.execute('SELECT id FROM configuracion_anio_escolar WHERE anio=?',(year,)).fetchone()[0]
            c.execute("INSERT INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion,tutor_id) VALUES(?,'secundaria',2,'Z',1)",(y,))
    return app.test_client()


def preview(client,rows,**data):
    return client.post('/api/siagie/v3/preview',data={'file':(excel(rows),'fixture.xlsx'),**data})


def confirm(client,pre):
    assert pre.status_code==200,pre.json
    assert pre.json['errores']==0,pre.json
    result=client.post('/api/siagie/v3/'+pre.json['id']+'/confirm',json={})
    assert result.status_code==200,result.json
    return result


def test_autodetect_multiple_years_without_selecting_grade(workspace):
    response=preview(workspace,[row(anio=2023,grado=2),row(anio=2024,grado=2)])
    assert response.json['errores']==0
    assert all('2° Z' in r['seccion_detectada'] for r in response.json['registros'])
    confirmed=confirm(workspace,response)
    assert all(r['rf']['disponible'] for r in confirmed.json['registros'])
    result=workspace.get('/api/siagie/v3/resultados?tipo_datos=institucional').json
    assert result['total']==2
    assert result['conteos']['estudiante_anio']==2
    assert result['conteos']['identificadores_unicos']==1
    with get_connection() as c:
        assert len({r['section_id'] for r in c.execute('SELECT section_id FROM siagie_v3_records')})==2


def test_ambiguous_section_requires_explicit_context(workspace):
    with get_connection() as c:
        y=c.execute('SELECT id FROM configuracion_anio_escolar WHERE anio=2023').fetchone()[0]
        c.execute("INSERT INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion) VALUES(?,'secundaria',2,'Y')",(y,))
    response=preview(workspace,[row(anio=2023,grado=2)])
    assert response.json['errores']==1 and 'ambigua' in str(response.json)
    denied=workspace.post('/api/siagie/v3/'+response.json['id']+'/confirm',json={})
    assert denied.status_code==422
    confirm(workspace,preview(workspace,[row(anio=2023,grado=2,seccion='Z',nivel_educativo='secundaria')]))


def test_zip_preview_confirm_and_duplicate_across_files(workspace):
    def archive(rows):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            for i,r in enumerate(rows):z.writestr(f'carpeta/libro{i}.xlsx',excel([r]).getvalue())
        out.seek(0)
        return workspace.post('/api/siagie/v3/preview',data={'file':(out,'fixture.zip')})
    first=row(anio=2023,grado=2)
    response=archive([first,row(anio=2024,grado=2)])
    assert response.json['archivos']==2
    confirm(workspace,response)
    response=archive([first,first])
    assert response.json['errores']>0 and 'duplicado' in str(response.json)
    assert workspace.post('/api/siagie/v3/'+response.json['id']+'/confirm',json={}).status_code==422


def test_incompatible_zip_does_not_execute_or_import(workspace):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:z.writestr('ejecutable.py','raise Exception()')
    out.seek(0)
    response=workspace.post('/api/siagie/v3/preview',data={'file':(out,'fixture.zip')})
    assert response.status_code==400 and 'ZIP incompatible' in response.json['error']


def test_demo_is_separate_and_mixed_batches_rejected(workspace):
    real=row(anio=2023,grado=2,modo_demostracion='NO')
    demo=row(anio=2023,grado=2,id_estudiante='DEMO-SEPARADO',modo_demostracion='SI')
    assert preview(workspace,[real,demo]).status_code==400
    confirm(workspace,preview(workspace,[real]))
    confirm(workspace,preview(workspace,[demo]))
    for scope,identifier in [('institucional','FIXTURE-V3'),('demostracion','DEMO-SEPARADO')]:
        result=workspace.get('/api/siagie/v3/resultados?tipo_datos='+scope).json
        assert result['total']==1 and result['registros'][0]['id_estudiante']==identifier
        assert len(result['historial'])==1
        report=workspace.get('/api/siagie/v3/reporte?tipo_datos='+scope)
        assert b'limitaciones_modelo' in report.data and b'Experimental B1' in report.data


def test_followup_persistence_permission_revocation_and_identity(workspace,monkeypatch):
    confirm(workspace,preview(workspace,[row(anio=2023,grado=2)]))
    with get_connection() as c:
        section=c.execute('SELECT section_id FROM siagie_v3_records').fetchone()[0]
        year=c.execute('SELECT anio_escolar_id FROM secciones WHERE id=?',(section,)).fetchone()[0]
        student=c.execute("INSERT INTO estudiantes(nombres,apellido_paterno,apellido_materno,codigo_estudiante) VALUES('Persona','Ficticia','Prueba','FIXTURE-V3')").lastrowid
        c.execute('INSERT INTO matriculas(estudiante_id,seccion_id,anio_escolar_id) VALUES(?,?,?)',(student,section,year))
    assert workspace.get('/api/siagie/v3/resultados').json['registros'][0]['identidad']['nombre']=='Persona Ficticia Prueba'
    body={'id_estudiante':'FIXTURE-V3','anio':2023,'bimestre':1,'tipo':'intervencion','nota':'Contacto ficticio para prueba de seguimiento.'}
    assert workspace.post('/api/siagie/v3/seguimiento',json=body).status_code==201
    another=load_app_module().app.test_client()
    assert another.get('/api/siagie/v3/seguimiento').json['total']==1
    import auth_guard,siagie.v3_routes as routes
    user={'id':99,'rol':'docente','docente_id':999}
    monkeypatch.setattr(auth_guard,'get_current_user',lambda:user)
    monkeypatch.setattr(routes,'get_current_user',lambda:user)
    assert workspace.get('/api/siagie/v3/resultados').json['total']==0
    assert workspace.get('/api/siagie/v3/seguimiento').json['total']==0
    assert workspace.post('/api/siagie/v3/seguimiento',json=body).status_code==404
    user['rol']='lectura'
    assert workspace.get('/api/siagie/v3/seguimiento').status_code==403


def test_saved_section_permission_is_rechecked_at_confirmation(workspace,monkeypatch):
    response=preview(workspace,[row(anio=2023,grado=2)])
    import auth_guard,siagie.v3_routes as routes
    user={'id':0,'rol':'docente','docente_id':999}
    monkeypatch.setattr(auth_guard,'get_current_user',lambda:user)
    monkeypatch.setattr(routes,'get_current_user',lambda:user)
    denied=workspace.post('/api/siagie/v3/'+response.json['id']+'/confirm',json={})
    assert denied.status_code==400 and 'no autorizada' in denied.json['error']


def test_high_origins_are_mutually_exclusive_and_model_not_changed(workspace):
    # Usa el bosque real para confirmar el ejemplo comprobado; los grupos deben sumar ALTO.
    for suffix,change in [('RF',{'competencias_C':5,'faltas_bimestre':15,'faltas_acumuladas':15}),('RULE',{'competencias_C':5,'faltas_bimestre':10,'faltas_acumuladas':10}),('LOW',{})]:
        confirm(workspace,preview(workspace,[row(anio=2023,grado=2,id_estudiante=suffix,**change)]))
    result=workspace.get('/api/siagie/v3/resultados').json
    assert sum(result['conteos']['altas_por_origen'].values())==result['resumen']['ALTO']
    for r in result['registros']:
        assert r['rf']['disponible'] and r['rf']['umbral']==.4
