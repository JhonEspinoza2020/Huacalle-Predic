import hashlib
import json
from datetime import datetime,timezone
from uuid import uuid4
from flask import Blueprint,jsonify,request,current_app,send_file
from auth_guard import require_roles,get_current_user
from database.repository import get_connection
from . import v3,store,v3_import
from .routes import institution,private_dir,invalid,private_response

bp=Blueprint('siagie_v3',__name__,url_prefix='/api/siagie/v3')
bp.register_error_handler(ValueError,invalid)
bp.after_request(private_response)


@bp.errorhandler(v3.ExcelImportError)
def excel_error(error):
    status=503 if error.code=='XLSX_READER_UNAVAILABLE' else 400
    return jsonify(error=str(error),codigo=error.code,**error.details),status
SCHEMA='''CREATE TABLE IF NOT EXISTS siagie_v3_records(
 id INTEGER PRIMARY KEY, institution TEXT NOT NULL, pseudonym TEXT NOT NULL,
 year INTEGER NOT NULL, period INTEGER NOT NULL, section_id INTEGER NOT NULL REFERENCES secciones(id),
 payload TEXT NOT NULL, history TEXT NOT NULL, import_id TEXT NOT NULL,
 UNIQUE(institution,pseudonym,year,period));
CREATE TABLE IF NOT EXISTS siagie_v3_followups(
 id INTEGER PRIMARY KEY, record_id INTEGER NOT NULL REFERENCES siagie_v3_records(id),
 actor_id INTEGER NOT NULL, kind TEXT NOT NULL, note TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT (datetime('now')));
'''


def authorize(c,rows,user,section):
    authorized={s['id']:s for s in store.sections(c,user)}
    if section not in authorized: raise ValueError('Sección no autorizada.')
    s=authorized[section]
    for r in rows:
        if r['anio']!=s['anio'] or r['grado']!=s['grado']:
            r['errores'].append('anio/grado: no coincide con la sección seleccionada.')
        existing=c.execute('SELECT section_id FROM siagie_v3_records WHERE institution=? AND pseudonym=? AND year=?',
                           (institution(),r['id_estudiante'],r['anio'])).fetchone()
        if existing and existing['section_id']!=section: r['errores'].append('Identificador ya registrado en otra sección; requiere conciliación.')
    return rows


@bp.post('/preview')
@require_roles('director','docente')
def preview():
    f=request.files.get('file')
    if not f or not (f.filename or '').lower().endswith(('.xlsx','.zip')): raise ValueError('Seleccione un Excel .xlsx o ZIP compatible.')
    try: section=int(request.form['seccion_id']) if request.form.get('seccion_id') else None
    except ValueError: raise ValueError('Seleccione una sección institucional.')
    data=f.read(v3.MAX_BYTES+1); raw,metadata=v3_import.read_upload(data,f.filename); identifier=uuid4().hex; user=get_current_user()
    with get_connection() as c:
        omitidos=0
        if section is not None and request.form.get('filtrar_seccion')=='1':
            options={s['id']:s for s in store.sections(c,user)}
            if section not in options: raise ValueError('Sección no autorizada.')
            s=options[section]
            all_rows=raw
            raw=[r for r in raw if str(r.get('anio'))==str(s['anio']) and str(r.get('grado'))==str(s['grado'])]
            omitidos=len(all_rows)-len(raw)
        if not raw: raise ValueError('Sin filas para la sección seleccionada.')
        targets=v3_import.assign_sections(c,raw,user,section)
        rows=v3_import.checked_rows(c,raw,user,targets,authorize)
        suffix='.zip' if f.filename.lower().endswith('.zip') else '.xlsx'
        (private_dir()/(identifier+suffix)).write_bytes(data)
        c.execute('INSERT INTO siagie_imports(id,owner_id,institution,sha256,extension,defaults_json,rows_json) VALUES(?,?,?,?,?,?,?)',
                  (identifier,user['id'],institution(),hashlib.sha256(data).hexdigest(),suffix,store.dumps({'v3':True,'section_id':section,'section_map':targets}),store.dumps(raw)))
        store.audit(c,user,'v3_preview',identifier)
        labels={s['id']:f"{s['anio']} · {s['grado']}° {s['seccion']} · {s['nivel_educativo']}" for s in store.sections(c,user)}
    return jsonify(id=identifier,registros=[{**row,'seccion_detectada':labels.get(target,'Sin resolver'),'archivo':source.get('_archivo','')} for row,target,source in zip(rows,targets,raw)],total=len(rows),omitidos=omitidos,errores=sum(bool(r['errores']) for r in rows),**metadata)


@bp.post('/<identifier>/confirm')
@require_roles('director','docente')
def confirm(identifier):
    user=get_current_user(); reason=str((request.get_json(silent=True) or {}).get('justificacion','')).strip()
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        batch=c.execute('SELECT * FROM siagie_imports WHERE id=? AND owner_id=? AND institution=?',(identifier,user['id'],institution())).fetchone()
        if not batch: return jsonify(error='Importación no disponible.'),404
        defaults=json.loads(batch['defaults_json'])
        if not defaults.get('v3'): raise ValueError('Tipo de importación incorrecto.')
        raw=json.loads(batch['rows_json'])
        targets=defaults.get('section_map',[defaults.get('section_id')]*len(raw))
        rows=v3_import.checked_rows(c,raw,user,targets,authorize)
        if any(r['errores'] for r in rows): return jsonify(error='Corrija el archivo y vuelva a previsualizar.',registros=rows),422
        if batch['state']=='confirmed': return jsonify(estado='ya_confirmado')
        evaluated=v3.evaluate(rows,current_app.config.get('SIAGIE_V3_RULES'))
        for r,target in zip(evaluated,targets):
            old=c.execute('SELECT * FROM siagie_v3_records WHERE institution=? AND pseudonym=? AND year=? AND period=?',
                          (institution(),r['id_estudiante'],r['anio'],r['bimestre'])).fetchone()
            payload=store.dumps(r)
            if old and old['payload']==payload: continue
            if old:
                previous=json.loads(old['payload'])
                previous.pop('analizado_en',None)
                previous.setdefault('modo_demostracion',False)
                if previous==r: continue
            if old and not reason: raise ValueError('Justifique la actualización de registros existentes.')
            r['analizado_en']=datetime.now(timezone.utc).isoformat()
            payload=store.dumps(r)
            history=json.loads(old['history']) if old else []
            history.append({'actor':user['id'],'import_id':identifier,'reason':reason or 'Importación inicial','payload':r})
            c.execute('''INSERT INTO siagie_v3_records(institution,pseudonym,year,period,section_id,payload,history,import_id)
              VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(institution,pseudonym,year,period) DO UPDATE SET payload=excluded.payload,
              history=excluded.history,import_id=excluded.import_id''',
              (institution(),r['id_estudiante'],r['anio'],r['bimestre'],target,payload,store.dumps(history),identifier))
        c.execute("UPDATE siagie_imports SET state='confirmed',confirmed_at=datetime('now') WHERE id=?",(identifier,))
        store.audit(c,user,'v3_evaluate_confirm',identifier)
    return jsonify(estado='confirmado',registros=evaluated)


def visible(c,user):
    ids={s['id'] for s in store.sections(c,user)}
    rows=[json.loads(r['payload']) for r in c.execute('SELECT * FROM siagie_v3_records WHERE institution=? ORDER BY year,period',(institution(),)) if r['section_id'] in ids]
    for field in ('anio','grado','bimestre'):
        if request.args.get(field): rows=[r for r in rows if str(r[field])==request.args[field]]
    kind=request.args.get('tipo_datos','institucional')
    if kind not in ('institucional','demostracion'):raise ValueError('Seleccione registros institucionales o demostración, sin mezclarlos.')
    rows=[r for r in rows if bool(r.get('modo_demostracion'))==(kind=='demostracion')]
    return rows


def counts(records):
    high=[r for r in records if r['nivel_final']=='ALTO']
    return {'estudiante_anio':len(records),'identificadores_unicos':len({r['id_estudiante'] for r in records}),
            'altas_por_origen':{origin:sum(r.get('origen_alerta')==origin for r in high) for origin in ('modelo','reglas','ambos')}}


def identity(c,user,record):
    # Sólo vínculo exacto código institucional + matrícula autorizada. Nunca por nombre/DNI.
    allowed={s['id'] for s in store.sections(c,user)}
    match=c.execute('''SELECT e.id,trim(e.nombres||' '||e.apellido_paterno||' '||e.apellido_materno) nombre
        FROM estudiantes e JOIN matriculas m ON m.estudiante_id=e.id
        JOIN configuracion_anio_escolar a ON a.id=m.anio_escolar_id
        JOIN siagie_v3_records v ON v.pseudonym=e.codigo_estudiante AND v.year=a.anio AND v.section_id=m.seccion_id
        WHERE v.institution=? AND v.pseudonym=? AND v.year=? LIMIT 1''',
        (institution(),record['id_estudiante'],record['anio'])).fetchone()
    if not match:return None
    bound=c.execute('SELECT section_id FROM siagie_v3_records WHERE institution=? AND pseudonym=? AND year=?',
                    (institution(),record['id_estudiante'],record['anio'])).fetchone()
    return dict(match) if bound and bound['section_id'] in allowed and not record.get('modo_demostracion') else None


@bp.get('/resultados')
@require_roles('director','docente')
def results():
    user=get_current_user()
    with get_connection() as c:
        rows=visible(c,user)
        identities={(r['id_estudiante'],r['anio']):identity(c,user,r) for r in rows}
    latest={}
    for r in rows: latest[(r['id_estudiante'],r['anio'])]=r
    records=list(latest.values())
    if request.args.get('nivel_final'): records=[r for r in records if r['nivel_final']==request.args['nivel_final']]
    return jsonify(registros=[{**r,'identidad':identities.get((r['id_estudiante'],r['anio']))} for r in records],historial=rows,total=len(records),conteos=counts(records),
                   validos=sum(not r.get('errores') for r in records),
                   registros_demostracion=sum(bool(r.get('modo_demostracion')) for r in records),
                   resumen={level:sum(r['nivel_final']==level for r in records) for level in ['ALTO','MEDIO','BAJO','INFORMACIÓN INSUFICIENTE']})


@bp.route('/seguimiento',methods=['GET','POST'])
@require_roles('director','docente')
def followups():
    user=get_current_user()
    with get_connection() as c:
        allowed={s['id'] for s in store.sections(c,user)}
        if request.method=='POST':
            body=request.get_json(silent=True) or {}
            kind=body.get('tipo');note=str(body.get('nota','')).strip()
            if kind not in ('intervencion','contacto','reforzamiento','convivencia') or not 3<=len(note)<=2000:
                raise ValueError('Seleccione un tipo de acción y escriba una nota de 3 a 2000 caracteres.')
            record=c.execute('SELECT * FROM siagie_v3_records WHERE institution=? AND pseudonym=? AND year=? AND period=?',
                             (institution(),body.get('id_estudiante'),body.get('anio'),body.get('bimestre'))).fetchone()
            if not record or record['section_id'] not in allowed:return jsonify(error='Registro no disponible para seguimiento.'),404
            identifier=c.execute('INSERT INTO siagie_v3_followups(record_id,actor_id,kind,note) VALUES(?,?,?,?)',
                                 (record['id'],user['id'],kind,note)).lastrowid
            store.audit(c,user,'v3_followup',identifier)
            return jsonify(id=identifier,estado='guardado'),201
        records=[]
        for item in c.execute('''SELECT f.*,v.payload,v.section_id FROM siagie_v3_followups f
                JOIN siagie_v3_records v ON v.id=f.record_id WHERE v.institution=? ORDER BY f.id DESC''',(institution(),)):
            if item['section_id'] not in allowed:continue
            r=json.loads(item['payload'])
            demo=bool(r.get('modo_demostracion'));scope=request.args.get('tipo_datos','institucional')
            if scope not in ('institucional','demostracion'):raise ValueError('Tipo de datos inválido.')
            if demo!=(scope=='demostracion'):continue
            records.append({'id':item['id'],'tipo':item['kind'],'nota':item['note'],'fecha':item['created_at'],
                            'id_estudiante':r['id_estudiante'],'anio':r['anio'],'bimestre':r['bimestre'],'nivel_final':r['nivel_final'],'modo_demostracion':demo})
        return jsonify(acciones=records,total=len(records))


@bp.get('/estado-modelo')
@require_roles('director','docente')
def model_status():
    # Una inferencia real comprueba también entorno, hash y contrato, sin guardar alumnos.
    probe={key:0 for key in v3.FEATURES}
    probe.update(grado=1,dias_clase_registrados=40,competencias_A=1)
    try:
        v3.predict([probe])
        return jsonify(estado='disponible',version='V3-B1',umbral=.4,corte='B1',experimental=True)
    except ValueError as e:
        return jsonify(estado='no_disponible',version='V3-B1',motivo=str(e),experimental=True)


@bp.get('/plantilla/<kind>')
@require_roles('director','docente')
def template(kind):
    from pathlib import Path
    names={'oficial':'Plantilla_Importacion_V3.xlsx','demostracion':'Demostracion_Ficticia_V3.xlsx'}
    if kind not in names: return jsonify(error='Plantilla no disponible.'),404
    file=Path(__file__).resolve().parents[1]/'resources'/'v3'/names[kind]
    if not file.is_file():return jsonify(error='La plantilla no está instalada en esta versión.'),503
    with get_connection() as c:store.audit(c,get_current_user(),'v3_template_'+kind,names[kind])
    return send_file(file,as_attachment=True,download_name=names[kind])


@bp.get('/reporte')
@require_roles('director','docente')
def report():
    from io import BytesIO
    import csv
    with get_connection() as c:
        rows=visible(c,get_current_user()); store.audit(c,get_current_user(),'v3_export',len(rows))
    if request.args.get('nivel_final'): rows=[r for r in rows if r['nivel_final']==request.args['nivel_final']]
    from io import StringIO
    out=StringIO(); fields=['id_estudiante','anio','grado','bimestre',*FEATURE_EXPORT,'nivel_final','modelo','puntuacion','umbral','reglas','origen_alerta','modo_demostracion','limitaciones_modelo']
    writer=csv.DictWriter(out,fieldnames=fields);writer.writeheader()
    for r in rows:
        values={k:r.get(k) for k in fields};values.update(modelo='V3-B1',puntuacion=r['rf'].get('puntuacion'),umbral=.4,reglas=r['reglas']['nivel'],limitaciones_modelo='Experimental B1; puntuación sin calibración demostrada; evaluación original: 6 registros 2025, un positivo y cuatro falsos positivos; requiere revisión humana.')
        writer.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in values.items()})
    return send_file(BytesIO(out.getvalue().encode('utf-8-sig')),mimetype='text/csv',as_attachment=True,download_name='seguimiento_v3.csv')

FEATURE_EXPORT=v3.FEATURES[1:]
