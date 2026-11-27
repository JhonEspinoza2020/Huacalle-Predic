import io
import re
import zipfile
from pathlib import Path
import pytest
from openpyxl import Workbook
from siagie import v3
from test_v3 import row,excel
from app_loader import load_app_module
from database.repository import get_connection


def without_dimensions(data,wrong=False):
    result=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as source,zipfile.ZipFile(result,'w') as target:
        for file in source.infolist():
            value=source.read(file.filename)
            if file.filename.startswith('xl/worksheets/sheet'):
                value=re.sub(rb'<dimension\b[^>]*/>',b'<dimension ref="A1"/>' if wrong else b'',value)
            target.writestr(file,value)
    return result.getvalue()


@pytest.mark.parametrize('wrong',[False,True])
def test_valid_xlsx_without_or_with_wrong_dimensions(wrong):
    data=without_dimensions(excel([row(),row(id_estudiante='OTHER')]).getvalue(),wrong)
    records=v3.read_excel(data)
    assert len(records)==2 and records[1]['id_estudiante']=='OTHER'
    assert not any(r['errores'] for r in v3.validate(records))


def test_structure_errors_are_not_corruption():
    book=Workbook();book.active.append(['DNI','Nombre']);book.active.append(['FICTICIO','Ejemplo'])
    buf=io.BytesIO();book.save(buf)
    with pytest.raises(v3.ExcelImportError) as captured:v3.read_excel(buf.getvalue())
    assert captured.value.code=='XLSX_MISSING_COLUMNS'
    assert 'XLSX válido' in str(captured.value)
    assert 'id_estudiante' in captured.value.details['columnas_faltantes']


def test_damaged_container_and_xml_are_specific():
    with pytest.raises(v3.ExcelImportError,match='contenedor') as caught:v3.read_excel(b'not a zip')
    assert caught.value.code=='XLSX_INVALID_CONTAINER'
    source=excel([row()]).getvalue();out=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(source)) as archive,zipfile.ZipFile(out,'w') as target:
        for f in archive.infolist():target.writestr(f, b'<worksheet><broken>' if f.filename=='xl/worksheets/sheet1.xml' else archive.read(f))
    with pytest.raises(v3.ExcelImportError) as caught:v3.read_excel(out.getvalue())
    assert caught.value.code=='XLSX_DAMAGED_XML'


def test_blank_rows_preserve_original_row_numbers():
    book=Workbook();sheet=book.active;sheet.append(['id_estudiante','anio','bimestre',*v3.FEATURES])
    r=row();sheet.append([r.get(c.value) for c in sheet[1]])
    sheet.cell(3,1,' ');sheet.cell(4,1,'')
    sheet.append(['OTHER',2026,1,*[r[k] for k in v3.FEATURES]])
    buffer=io.BytesIO();book.save(buffer)
    records,meta=v3.read_excel(buffer.getvalue(),True)
    assert len(records)==2 and records[1]['_fila']==5
    assert meta['filas_vacias_omitidas']==2


def test_sheet_preference_and_active_fallback():
    book=Workbook();book.active.title='Ayuda';book.active.append(['Instrucciones'])
    sheet=book.create_sheet('Registro_Estudiantes');headers=['id_estudiante','anio','bimestre',*v3.FEATURES];sheet.append(headers)
    r=row();sheet.append([r[k] for k in headers]);buffer=io.BytesIO();book.save(buffer)
    assert v3.read_excel(buffer.getvalue(),True)[1]['hoja']=='Registro_Estudiantes'


def test_formula_is_row_validation_error():
    r=row(faltas_acumuladas='=SUM(E2)');records=v3.validate(v3.read_excel(excel([r]).getvalue()))
    assert any('faltas_acumuladas: contiene una fórmula' in e for e in records[0]['errores'])


def test_official_demo_preview_confirm_shared_views_and_idempotence(isolated_db,tmp_path):
    app=load_app_module().app;app.config['SIAGIE_PRIVATE_DIR']=str(tmp_path/'uploads');client=app.test_client()
    with get_connection() as c:
        c.execute('INSERT OR IGNORE INTO configuracion_anio_escolar(anio) VALUES(2023)')
        year=c.execute('SELECT id FROM configuracion_anio_escolar WHERE anio=2023').fetchone()[0]
        section=c.execute("INSERT INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion) VALUES(?,'secundaria',1,'Z')",(year,)).lastrowid
    asset=Path(__file__).resolve().parents[1]/'backend-sidecar/resources/v3/Demostracion_Ficticia_V3.xlsx'
    def preview():return client.post('/api/siagie/v3/preview',data={'seccion_id':str(section),'file':(io.BytesIO(asset.read_bytes()),asset.name)})
    previewed=preview();assert previewed.status_code==200,previewed.json
    assert previewed.json['total']==6 and previewed.json['errores']==0
    assert previewed.json['hoja']=='Registro_Estudiantes'
    for response in [previewed,preview()]:
        confirmed=client.post('/api/siagie/v3/'+response.json['id']+'/confirm',json={})
        assert confirmed.status_code==200,confirmed.json
    assert client.get('/api/siagie/v3/resultados').json['total']==0
    result=client.get('/api/siagie/v3/resultados?tipo_datos=demostracion').json
    assert result['total']==6 and len(result['historial'])==6
    assert result['registros_demostracion']==6
    assert all(r['rf']['disponible'] for r in result['registros'])
    assert set(result['resumen'])=={'ALTO','MEDIO','BAJO','INFORMACIÓN INSUFICIENTE'}
    assert result['resumen']['ALTO'] and result['resumen']['MEDIO'] and result['resumen']['BAJO']
    assert client.get('/api/siagie/v3/plantilla/oficial').status_code==200
    assert client.get('/api/siagie/v3/plantilla/demostracion').status_code==200
    with get_connection() as c:
        assert c.execute('SELECT COUNT(*) FROM siagie_v3_records').fetchone()[0]==6
        assert all(len(__import__('json').loads(r['history']))==1 for r in c.execute('SELECT history FROM siagie_v3_records'))
    incompatible=client.post('/api/siagie/v3/preview',data={'seccion_id':str(section),'file':(io.BytesIO(b'bad'),'bad.xlsx')})
    assert incompatible.status_code==400 and incompatible.json['codigo']=='XLSX_INVALID_CONTAINER'
