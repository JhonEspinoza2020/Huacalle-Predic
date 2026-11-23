"""Fixtures ficticios exclusivamente de pruebas; nunca se instalan en la aplicación."""
import hashlib
import io
import json
from pathlib import Path

import pandas as pd
import pytest
from app_loader import load_app_module
from database.repository import get_connection
from siagie import parser, inference
from risk_engine import evaluar_seguimiento


@pytest.fixture
def client(isolated_db, tmp_path):
    module = load_app_module()
    module.app.config.update(TESTING=True, SIAGIE_PRIVATE_DIR=str(tmp_path / 'private'))
    return module.app.test_client()


def context(client):
    s = next(s for s in client.get('/api/siagie/opciones').json['secciones'] if s['nivel_educativo'] == 'secundaria')
    return {'anio': str(s['anio']), 'grado': str(s['grado']), 'seccion': s['seccion'], 'periodo': '1'}


def upload(client, period='1', rows=None, extension='csv'):
    ctx = {**context(client), 'periodo': period}
    rows = rows or [{'codigo': 'TEST001', 'dni': '90000001', 'nombre': 'Fixture Institucional', 'matematica': 'C', 'comunicacion': 'B'}]
    buf = io.BytesIO()
    if extension == 'xlsx':
        pd.DataFrame(rows).to_excel(buf, index=False)
        buf.seek(0)
    else:
        buf.write(pd.DataFrame(rows).to_csv(index=False).encode('utf-8'))
        buf.seek(0)
    return client.post('/api/siagie/preview', data={**ctx, 'file': (buf, 'test.' + extension)})


def confirm(client, response, **body):
    assert response.status_code == 200, response.json
    return client.post('/api/siagie/' + response.json['id'] + '/confirm', json=body)


@pytest.mark.parametrize('extension', ['csv', 'xlsx'])
def test_preview_confirm_exact_grades_and_real_identity(client, extension):
    response = upload(client, extension=extension)
    assert response.json['validos'] == 1
    r = response.json['registros'][0]
    assert r['notas']['matematica'] == {'valor': 'C', 'escala': 'literal'}
    assert r['asistencia'] is None
    assert not client.get('/api/siagie/resultados').json['registros']
    assert confirm(client, response).json['creados'] == 1
    row = client.get('/api/siagie/resultados').json['registros'][0]
    assert row['nivel_atencion'] == 'seguimiento'
    assert row['probabilidad_ml'] is None
    assert row['nombre'] == 'Fixture Institucional'


def test_four_periods_final_idempotence_and_audit(client):
    for period in ['1', '2', '3', '4', 'FINAL']:
        response = upload(client, period)
        assert confirm(client, response).status_code == 200
        assert confirm(client, response).json['estado'] == 'ya_confirmado'
    assert confirm(client, upload(client, '2')).json['sin_cambios'] == 1
    row = client.get('/api/siagie/resultados').json['registros'][0]
    detail = client.get(f"/api/siagie/estudiantes/{row['student_id']}").json
    assert len(detail['historial']) == 5
    assert len(detail['revisiones']) == 5
    assert detail['historial'][-1]['period'] == 'FINAL'
    assert any('persistentes' in f for f in detail['historial'][1]['indicadores'])
    with get_connection() as c:
        assert c.execute('SELECT COUNT(*) FROM estudiantes WHERE codigo_estudiante=?', ('TEST001',)).fetchone()[0] == 1


def test_duplicate_invalid_missing_and_correction(client):
    rows = [{'codigo': '', 'nombre': 'Fixture', 'matematica': 'ERROR', 'comunicacion': ''}]
    response = upload(client, rows=rows)
    assert response.json['con_errores'] == 1
    assert response.json['notas_faltantes'] == 2
    assert confirm(client, response).status_code == 422
    corrected = confirm(client, response, correcciones={'0': {'codigo': 'TEST002', 'matematica': 'A'}}, justificacion='Contraste con original')
    assert corrected.status_code == 200
    record = client.get('/api/siagie/resultados').json['registros'][0]
    assert record['estado_evaluacion'] == 'incompleto'
    assert record['nivel_atencion'] == 'incompleto'
    dup = upload(client, rows=[{'codigo':'DUP','nombre':'Fixture','matematica':'A'}, {'codigo':'DUP','nombre':'Fixture','matematica':'B'}])
    assert dup.json['con_errores'] == 1
    assert confirm(client, dup).status_code == 422


def test_updates_require_reason_and_preserve_revisions(client):
    assert confirm(client, upload(client)).status_code == 200
    response = upload(client, rows=[{'codigo':'TEST001','nombre':'Fixture Institucional','matematica':'A','comunicacion':'A'}])
    assert confirm(client, response).status_code == 400
    assert confirm(client, response, justificacion='Acta rectificada').json['actualizados'] == 1
    with get_connection() as c:
        revisions = c.execute('SELECT payload FROM siagie_revisions ORDER BY version').fetchall()
        assert len(revisions) == 2
        assert json.loads(revisions[0][0])['notas']['matematica']['valor'] == 'C'


def test_controlled_exports_detail_and_filtering(client):
    confirm(client, upload(client))
    for fmt in ('xlsx', 'pdf'):
        result = client.get('/api/siagie/reportes/' + fmt)
        assert result.status_code == 200
        assert 'no-store' in result.headers['Cache-Control']
        assert result.data.startswith(b'%PDF-' if fmt == 'pdf' else b'PK')
    assert client.get('/api/siagie/resultados?periodo=4').json['total'] == 0
    assert client.get('/api/siagie/estudiantes/999999').status_code == 404


def test_role_and_section_scope(client, monkeypatch):
    import auth_guard
    import siagie.routes as routes
    confirm(client, upload(client))
    for role in ('lectura', 'docente'):
        user = {'id':999, 'rol':role, 'docente_id':999}
        monkeypatch.setattr(auth_guard, 'get_current_user', lambda: user)
        monkeypatch.setattr(routes, 'get_current_user', lambda: user)
        response = client.get('/api/siagie/resultados')
        if role == 'lectura':
            assert response.status_code == 403
        else:
            assert response.json['total'] == 0
            assert client.get('/api/siagie/opciones').json['secciones'] == []
            assert client.get('/api/siagie/estudiantes/1').status_code == 404
    monkeypatch.setattr(auth_guard, 'get_current_user', lambda: None)
    assert client.get('/api/siagie/resultados').status_code == 401


def test_import_owner_and_permission_recheck(client, monkeypatch):
    response = upload(client)
    import auth_guard
    import siagie.routes as routes
    user = {'id':999, 'rol':'director', 'docente_id':None}
    monkeypatch.setattr(auth_guard, 'get_current_user', lambda: user)
    monkeypatch.setattr(routes, 'get_current_user', lambda: user)
    assert confirm(client, response).status_code == 404


def test_pdf_rejects_unreliable_and_accepts_repeated_headers():
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, PageBreak
    from reportlab.lib import colors
    buf = io.BytesIO()
    table = lambda: Table([['codigo','nombre','matematica','comunicacion'], ['TEST003','Fixture','AD','C']], style=TableStyle([('GRID',(0,0),(-1,-1),1,colors.black)]))
    SimpleDocTemplate(buf).build([table(), PageBreak(), table()])
    rows = parser.extract(buf.getvalue(), 'test.pdf')
    assert len(rows) == 2 and rows[0]['matematica'] == 'AD'
    with pytest.raises(ValueError):
        parser.extract(b'%PDF-invalid', 'bad.pdf')


@pytest.mark.parametrize('value,scale', [('AD','literal'), ('13','numerica_0_20'), ('0','numerica_0_20')])
def test_scales_not_mixed(value, scale):
    assert parser.grade(value)['escala'] == scale


def test_trends_do_not_use_future_or_mix_scales():
    current = {'year':2026,'period':'1','notas':{'matematica':parser.grade('A'),'comunicacion':parser.grade('B')}}
    future = {**current,'period':'FINAL','notas':{'matematica':parser.grade('C')}}
    assert evaluar_seguimiento(current, [future])['indicadores'] == []
    second = {**current,'period':'2','notas':{'matematica':parser.grade('B'),'comunicacion':parser.grade('14')}}
    factors = evaluar_seguimiento(second, [current])['indicadores']
    assert len(factors) == 1 and 'Descenso' in factors[0]


def test_models_blocked_before_deserialization(tmp_path, monkeypatch):
    p = tmp_path / 'model.joblib'
    p.write_bytes(b'untrusted')
    monkeypatch.setattr(inference.joblib, 'load', lambda _: pytest.fail('No deserializar'))
    assert inference.load_validated_model(p, 'bimester_1') is None
    p.with_suffix('.json').write_text(json.dumps({'operational':False}))
    assert inference.load_validated_model(p, 'bimester_1') is None
    with pytest.raises(ValueError, match='incompatibles'):
        inference.infer(p, {'wrong':1}, 'bimester_1', ['grade'])


def test_formula_and_file_validation():
    from openpyxl import Workbook
    book = Workbook(); sheet = book.active
    sheet.append(['codigo','matematica']); sheet.append(['T', '=1+1'])
    out = io.BytesIO(); book.save(out)
    with pytest.raises(ValueError, match='fórmulas'):
        parser.extract(out.getvalue(), 'test.xlsx')
    with pytest.raises(ValueError): parser.extract(b'bad', 'test.exe')


def test_real_label_policy_without_real_student_data():
    from ml_models.train_historical import verified, FEATURES, POSITIVE, NEGATIVE
    base = {c:0 for c in FEATURES}
    base.update(grado=2, situacion_final='PRO', anio=2020, estudiante_id='fixture',
                identificacion_extraccion='codigo_validado',estado_etiqueta='PENDIENTE_VERIFICACION_INSTITUCIONAL')
    rows = [{**base,'estudiante_id':str(i),'etiqueta_rf':1,'origen_etiqueta':source} for i,source in enumerate([POSITIVE,'DIRECTOR_CONFIRMADO_Y_UNICA_CORRESPONDENCIA_COHORTE_A_REVISAR'])]
    rows += [{**base,'estudiante_id':'grad','grado':5,'etiqueta_rf':1,'origen_etiqueta':POSITIVE},
             {**base,'estudiante_id':'transfer','situacion_final':'T','etiqueta_rf':1,'origen_etiqueta':POSITIVE},
             {**base,'estudiante_id':'neg','etiqueta_rf':0,'origen_etiqueta':NEGATIVE,'estado_etiqueta':'CONTINUIDAD_FINAL_DOCUMENTADA'}]
    result = verified(pd.DataFrame(rows))
    assert list(result.estudiante_id) == ['0','neg']


def test_years_do_not_overwrite_and_identity_conflicts(client):
    confirm(client, upload(client))
    ctx = context(client)
    next_year = int(ctx['anio']) + 1
    with get_connection() as c:
        year_id = c.execute('INSERT INTO configuracion_anio_escolar(anio) VALUES(?)', (next_year,)).lastrowid
        c.execute("INSERT INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion) VALUES(?,'secundaria',?,?)", (year_id, int(ctx['grado']), ctx['seccion']))
    source = io.BytesIO(f"codigo,nombre,anio,grado,seccion,periodo,matematica,comunicacion\nTEST001,Fixture Institucional,{next_year},{ctx['grado']},{ctx['seccion']},1,A,A\n".encode())
    response = client.post('/api/siagie/preview', data={'file': (source,'test.csv')})
    assert confirm(client, response).status_code == 200
    assert client.get('/api/siagie/resultados').json['total'] == 2
    conflict = upload(client, rows=[{'codigo':'TEST001','nombre':'Nombre Contradictorio','matematica':'A','comunicacion':'A'}])
    assert conflict.json['con_errores'] == 1
    assert confirm(client, conflict).status_code == 422


def test_current_attention_filter_does_not_resurrect_old_alert(client):
    confirm(client, upload(client))
    confirm(client, upload(client, '2', [{'codigo':'TEST001','nombre':'Fixture Institucional','matematica':'A','comunicacion':'A'}]))
    assert client.get('/api/siagie/resultados?nivel_atencion=seguimiento').json['total'] == 0
    assert client.get('/api/siagie/resultados?periodo=1&nivel_atencion=seguimiento').json['total'] == 1


def test_numeric_final_and_original_status_preserved(client):
    response = upload(client, 'FINAL', [{'codigo':'NUMERIC','nombre':'Fixture Numerico','matematica':'10','comunicacion':'14','situacion':'RR'}])
    assert confirm(client, response).status_code == 200
    row = client.get('/api/siagie/resultados').json['registros'][0]
    assert row['notas']['matematica'] == {'escala':'numerica_0_20','valor':10.0}
    assert row['situacion'] == 'RR'
    assert row['nivel_atencion'] == 'seguimiento'


def test_inference_versions_horizon_hash_and_schema(tmp_path, monkeypatch):
    import sklearn
    path = tmp_path / 'model.joblib'; path.write_bytes(b'fixture')
    meta = {'operational':True,'horizon':'annual_next_year','features':['grade'],
            'sklearn_version':sklearn.__version__,'validation_approved_by':'fixture-reviewer',
            'validation_report_sha256':'test-only','artifact_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    sentinel = object()
    monkeypatch.setattr(inference.joblib,'load',lambda _: sentinel)
    for bad in [{'sklearn_version':'1.8.0'},{'artifact_sha256':'wrong'},{'features':['attendance']},{'horizon':'bimester_1'}]:
        path.with_suffix('.json').write_text(json.dumps({**meta,**bad}))
        assert inference.load_validated_model(path,'annual_next_year',['grade']) is None
    path.with_suffix('.json').write_text(json.dumps(meta))
    assert inference.load_validated_model(path,'annual_next_year',['grade']) is sentinel


def test_export_neutralizes_formula_names():
    from siagie.reports import export
    from openpyxl import load_workbook
    row = {'nombre':'=SUM(1,2)','year':2026,'grado':1,'seccion':'A','period':'1','notas':{},
           'nivel_atencion':'incompleto','indicadores':[]}
    output, _ = export([row],'xlsx')
    cell = load_workbook(output).active['A2']
    assert cell.data_type == 's' and cell.value.startswith("'=")


def test_teacher_imports_only_assigned_section(client, monkeypatch):
    import auth_guard
    import siagie.routes as routes
    options = client.get('/api/siagie/opciones').json['secciones']
    section = next(s for s in options if s['nivel_educativo'] == 'secundaria')
    user = {'id':7,'rol':'docente','docente_id':section['tutor_id']}
    monkeypatch.setattr(auth_guard,'get_current_user',lambda:user)
    monkeypatch.setattr(routes,'get_current_user',lambda:user)
    response = upload(client)
    assert confirm(client,response).status_code == 200
    with get_connection() as c:
        c.execute('UPDATE secciones SET tutor_id=NULL WHERE id=?',(section['id'],))
    assert client.get('/api/siagie/resultados').json['total'] == 0
    assert client.get('/api/siagie/reportes/xlsx').status_code == 200


def test_reproducible_experiment_and_no_future_features(tmp_path):
    from ml_models.train_historical import train, FEATURES, POSITIVE, NEGATIVE
    rows=[]; links=[]
    for year in [2020,2023,2025]:
        for index in range(6):
            target = index % 2
            r = {c:0 for c in FEATURES}
            r.update(grado=2,situacion_final='PRO',anio=year,estudiante_id=f'fixture-{year}-{index}',
                     fila_acta=index+1,identificacion_extraccion='codigo_validado',etiqueta_rf=target,
                     origen_etiqueta=POSITIVE if target else NEGATIVE,
                     estado_etiqueta='PENDIENTE' if target else 'CONTINUIDAD_FINAL_DOCUMENTADA')
            rows.append(r)
            if target:
                links.append({'estudiante_id':r['estudiante_id'],'anio_base':year,'grado_base':2,
                              'fila_acta':index+1,'estado_preliminar':'DESERCION_REPORTADA'})
    dataset=tmp_path/'fixture.csv'; evidence=tmp_path/'links.csv'
    pd.DataFrame(rows).to_csv(dataset,index=False); pd.DataFrame(links).to_csv(evidence,index=False)
    first=train(dataset,tmp_path/'one',links=evidence)
    second=train(dataset,tmp_path/'two',links=evidence)
    assert first['metrics'] == second['metrics']
    assert first['training_n'] == 6 and first['metrics']['random_forest']['n'] == 6
    assert first['operational'] is False
    assert not {'anio','estudiante_id','etiqueta_rf'} & set(first['features'])
    assert inference.load_validated_model(tmp_path/'one'/'experimental.joblib','annual_next_year') is None


def test_provision_has_no_demo_students(isolated_db):
    from provision_siagie import provision
    provision('fixture_director','Fixture Director','fixture-strong-password',2024,3,'C')
    with get_connection() as c:
        assert c.execute('SELECT COUNT(*) FROM estudiantes').fetchone()[0] == 0
        assert c.execute("SELECT rol FROM usuarios_sistema WHERE username='fixture_director'").fetchone()[0] == 'director'
