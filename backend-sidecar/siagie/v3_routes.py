import hashlib
import os
import json
from datetime import datetime,timezone
from uuid import uuid4
from flask import Blueprint,jsonify,request,current_app,send_file
from auth_guard import require_roles,get_current_user
from database.repository import get_connection
from . import v3,store,v3_import,demo120,followup_store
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
        existing=c.execute('SELECT section_id,payload FROM siagie_v3_records WHERE institution=? AND pseudonym=? AND year=?',
                           (institution(),r['id_estudiante'],r['anio'])).fetchone()
        if existing and existing['section_id']!=section: r['errores'].append('Identificador ya registrado en otra sección; requiere conciliación.')
        if existing and bool(json.loads(existing['payload']).get('modo_demostracion'))!=bool(r.get('modo_demostracion')):
            r['errores'].append('El identificador pertenece a otro conjunto de datos. No se puede sobrescribir entre demostración e institucional.')
    return rows


@bp.post('/preview')
@require_roles('director','docente')
def preview():
    f=request.files.get('file')
    if not f or not (f.filename or '').lower().endswith(('.xlsx','.zip','.csv')): raise ValueError('Seleccione Excel, CSV UTF-8 o ZIP compatible.')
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
        from pathlib import Path
        suffix=Path(f.filename).suffix.lower()
        (private_dir()/(identifier+suffix)).write_bytes(data)
        c.execute('INSERT INTO siagie_imports(id,owner_id,institution,sha256,extension,defaults_json,rows_json) VALUES(?,?,?,?,?,?,?)',
                  (identifier,user['id'],institution(),hashlib.sha256(data).hexdigest(),suffix,store.dumps({'v3':True,'section_id':section,'section_map':targets}),store.dumps(raw)))
        store.audit(c,user,'v3_preview',identifier)
        labels={s['id']:f"{s['anio']} · {s['grado']}° {s['seccion']} · {s['nivel_educativo']}" for s in store.sections(c,user)}
    return jsonify(id=identifier,registros=[{**row,'nombre':source.get('_demo_identity',{}).get('nombre'),'seccion_detectada':labels.get(target,'Sin resolver'),'archivo':source.get('_archivo','')} for row,target,source in zip(rows,targets,raw)],total=len(rows),omitidos=omitidos,errores=sum(bool(r['errores']) for r in rows),**metadata)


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
        is_course=bool(raw and raw[0].get('_dataset_id'))
        external_demo = (
            not is_course and bool(rows)
            and (current_app.config.get('SIAGIE_PORTABLE_DEMO')
                 or user.get('username', '') == os.environ.get('SIAGIE_LIVE_DEMO_USER', ' '))
            and all(row['modo_demostracion'] for row in rows)
        )
        if external_demo:
            _, manifest = demo120.manifest()
            reserved = set(manifest['train_ids']) | set(manifest['test_ids'])
            if any(row['id_estudiante'] in reserved for row in rows):
                raise ValueError('Use códigos nuevos. Los códigos del curso están reservados.')
        evaluated=demo120.evaluate(rows) if is_course or external_demo else v3.evaluate(rows,current_app.config.get('SIAGIE_V3_RULES'))
        for r,target,source in zip(evaluated,targets,raw):
            if source.get('_demo_identity'):r['identidad_demo']=source['_demo_identity']
            if source.get('_dataset_id'):r['dataset_id']=source['_dataset_id']
            old=c.execute('SELECT * FROM siagie_v3_records WHERE institution=? AND pseudonym=? AND year=? AND period=?',
                          (institution(),r['id_estudiante'],r['anio'],r['bimestre'])).fetchone()
            payload=store.dumps(r)
            reactivated = False
            if old and old['payload']==payload: continue
            if old:
                previous=json.loads(old['payload'])
                archived = previous.pop('archivado_en', None)
                previous.pop('analizado_en',None)
                previous.setdefault('modo_demostracion',False)
                if previous == r:
                    if not archived: continue
                    reactivated = external_demo
            if old and not reason and not reactivated: raise ValueError('Justifique la actualización de registros existentes.')
            r['analizado_en']=datetime.now(timezone.utc).isoformat()
            payload=store.dumps(r)
            history=json.loads(old['history']) if old else []
            history.append({'actor':user['id'],'import_id':identifier,'reason':reason or ('Reimportación de lote archivado' if reactivated else 'Importación inicial'),'payload':r})
            c.execute('''INSERT INTO siagie_v3_records(institution,pseudonym,year,period,section_id,payload,history,import_id)
              VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(institution,pseudonym,year,period) DO UPDATE SET payload=excluded.payload,
              history=excluded.history,import_id=excluded.import_id''',
              (institution(),r['id_estudiante'],r['anio'],r['bimestre'],target,payload,store.dumps(history),identifier))
        c.execute("UPDATE siagie_imports SET state='confirmed',confirmed_at=datetime('now') WHERE id=?",(identifier,))
        store.audit(c,user,'v3_evaluate_confirm',identifier)
    return jsonify(estado='confirmado',registros=evaluated)


@bp.post('/reiniciar-lote')
@require_roles('docente')
def reset_live_batch():
    user = get_current_user()
    live_username = os.environ.get('SIAGIE_LIVE_DEMO_USER')
    if not live_username or user.get('username') != live_username or user['rol'] != 'docente':
        return jsonify(error='Disponible sólo en la cuenta de demostración en vivo.'), 403
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        sections = {s['id'] for s in store.sections(c, user)}
        records = c.execute('''SELECT r.* FROM siagie_v3_records r
            JOIN siagie_imports i ON i.id=r.import_id
            WHERE r.institution=? AND i.institution=? AND i.owner_id=? AND i.state='confirmed'
            ORDER BY i.confirmed_at DESC, i.rowid DESC, r.id''',
            (institution(), institution(), user['id'])).fetchall()
        batch = None
        count = 0
        timestamp = datetime.now(timezone.utc).isoformat()
        for record in records:
            if record['section_id'] not in sections:
                continue
            payload = json.loads(record['payload'])
            if (not payload.get('modo_demostracion') or payload.get('dataset_id')
                    or payload.get('archivado_en') or payload.get('rf', {}).get('version') != demo120.VERSION
                    or payload['rf'].get('particion') != 'externo'):
                continue
            if batch is None:
                batch = record['import_id']
            if record['import_id'] != batch:
                break
            payload['archivado_en'] = timestamp
            history = json.loads(record['history'])
            history.append({'actor': user['id'], 'import_id': batch,
                            'reason': 'Reinicio de lote en vivo', 'payload': payload})
            c.execute('UPDATE siagie_v3_records SET payload=?, history=? WHERE id=?',
                      (store.dumps(payload), store.dumps(history), record['id']))
            count += 1
        if batch:
            store.audit(c, user, 'v3_reset_live_batch', batch)
    return jsonify(archivados=count)


def visible(c,user):
    sections={s['id']:s for s in store.sections(c,user)}
    rows=[{**json.loads(r['payload']),'record_id':r['id'],'seccion':sections[r['section_id']]['seccion']} for r in c.execute('SELECT * FROM siagie_v3_records WHERE institution=? ORDER BY year,period',(institution(),)) if r['section_id'] in sections]
    kind=request.args.get('tipo_datos','institucional')
    if kind not in ('institucional','demostracion'):raise ValueError('Seleccione registros institucionales o demostración, sin mezclarlos.')
    rows=[r for r in rows if not r.get('archivado_en') and bool(r.get('modo_demostracion'))==(kind=='demostracion')]
    if kind=='demostracion':
        cohorts=[r for r in rows if r.get('dataset_id')]
        def is_external_demo(record):
            return record.get('rf', {}).get('version') == demo120.VERSION and record['rf'].get('particion') == 'externo'
        if request.args.get('conjunto')=='anteriores':rows=[r for r in rows if not r.get('dataset_id') and not is_external_demo(r)]
        elif cohorts:
            active=max(cohorts,key=lambda r:r.get('analizado_en',''))['dataset_id']
            rows=[r for r in rows if r.get('dataset_id')==active or is_external_demo(r)]
    for field in ('anio','grado','bimestre'):
        if request.args.get(field): rows=[r for r in rows if str(r[field])==request.args[field]]
    return rows


def counts(records):
    high=[r for r in records if r['nivel_final']=='ALTO']
    return {'estudiante_anio':len(records),'identificadores_unicos':len({r['id_estudiante'] for r in records}),
            'altas_por_origen':{origin:sum(r.get('origen_alerta')==origin for r in high) for origin in ('modelo','reglas','ambos')}}


def identity(c,user,record):
    if record.get('modo_demostracion') and record.get('identidad_demo'):
        return {**record['identidad_demo'],'id':None}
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
        followups={}
        for f in c.execute('SELECT record_id,status FROM siagie_v3_followups ORDER BY id'):
            followups[f['record_id']]=f['status']
    latest={}
    for r in rows: latest[(r['id_estudiante'],r['anio'])]=r
    records=list(latest.values())
    if request.args.get('nivel_final'): records=[r for r in records if r['nivel_final']==request.args['nivel_final']]
    unique={}
    for r in sorted(records,key=lambda r:(r['anio'],r['bimestre'])):unique[r['id_estudiante']]=r
    return jsonify(registros=[{**r,'identidad':identities.get((r['id_estudiante'],r['anio'])),'estado_seguimiento':followups.get(r['record_id'],'sin_atender')} for r in records],historial=rows,total=len(records),conteos=counts(records),
                   resumen_estudiantes={level:sum(r['nivel_final']==level for r in unique.values()) for level in ['ALTO','MEDIO','BAJO','INFORMACIÓN INSUFICIENTE']},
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
            kind,note,responsible,action_date,status=followup_store.validate(body,user)
            record=c.execute('SELECT * FROM siagie_v3_records WHERE institution=? AND pseudonym=? AND year=? AND period=?',
                             (institution(),body.get('id_estudiante'),body.get('anio'),body.get('bimestre'))).fetchone()
            if not record or record['section_id'] not in allowed:return jsonify(error='Registro no disponible para seguimiento.'),404
            identifier=c.execute('INSERT INTO siagie_v3_followups(record_id,actor_id,kind,note,responsible,action_date,status) VALUES(?,?,?,?,?,?,?)',
                                 (record['id'],user['id'],kind,note,responsible,action_date,status)).lastrowid
            store.audit(c,user,'v3_followup',identifier)
            return jsonify(id=identifier,estado='guardado'),201
        records=[]
        visible_ids={r['record_id'] for r in visible(c,user)}
        for item in c.execute('''SELECT f.*,v.payload,v.section_id FROM siagie_v3_followups f
                JOIN siagie_v3_records v ON v.id=f.record_id WHERE v.institution=? ORDER BY f.id DESC''',(institution(),)):
            if item['section_id'] not in allowed or item['record_id'] not in visible_ids:continue
            r=json.loads(item['payload'])
            demo=bool(r.get('modo_demostracion'));scope=request.args.get('tipo_datos','institucional')
            if scope not in ('institucional','demostracion'):raise ValueError('Tipo de datos inválido.')
            if demo!=(scope=='demostracion'):continue
            text=followup_store.display_text(item['note'])
            records.append({'id':item['id'],'tipo':item['kind'],'nota':text,'nota_original':item['note'] if text!=item['note'] else None,'fecha':item['action_date'] or item['created_at'][:10],
                            'responsable':item['responsible'] or 'Registro anterior','estado':item['status'],'version':item['version'],'historial':json.loads(item['history']),
                            'nombre':r.get('identidad_demo',{}).get('nombre',r['id_estudiante']),
                            'id_estudiante':r['id_estudiante'],'anio':r['anio'],'bimestre':r['bimestre'],'nivel_final':r['nivel_final'],'modo_demostracion':demo})
        return jsonify(acciones=records,total=len(records))


@bp.patch('/seguimiento/<int:identifier>')
@require_roles('director','docente')
def update_followup(identifier):
    user=get_current_user();body=request.get_json(silent=True) or {}
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        old=c.execute('''SELECT f.*,v.section_id FROM siagie_v3_followups f JOIN siagie_v3_records v ON v.id=f.record_id WHERE f.id=? AND v.institution=?''',(identifier,institution())).fetchone()
        if not old or old['section_id'] not in {s['id'] for s in store.sections(c,user)}:return jsonify(error='Acción no disponible.'),404
        if body.get('version')!=old['version']:return jsonify(error='La acción cambió. Recargue antes de actualizar.'),409
        kind,note,responsible,action_date,status=followup_store.validate(body,user)
        history=json.loads(old['history']);history.append({'version':old['version'],'tipo':old['kind'],'nota':old['note'],'responsable':old['responsible'],'fecha':old['action_date'],'estado':old['status'],'modificado_por':user['id'],'modificado_en':datetime.now(timezone.utc).isoformat()})
        c.execute('UPDATE siagie_v3_followups SET kind=?,note=?,responsible=?,action_date=?,status=?,history=?,version=version+1 WHERE id=?',
                  (kind,note,responsible,action_date,status,store.dumps(history),identifier))
        store.audit(c,user,'v3_followup_update',identifier)
    return jsonify(estado='actualizado')


@bp.get('/evaluacion-demo')
@require_roles('director','docente')
def demo_evaluation():
    _,meta=demo120.manifest()
    return jsonify(modelo=meta['version'],entrenamiento=meta['train_n'],evaluacion=meta['evaluation'],limitaciones=meta['limitations'],umbral=meta['threshold'],
                   escenario_tesis={'naturaleza':'Escenario simulado de la tesis; no son resultados de este modelo.','TP':34,'TN':72,'FP':8,'FN':6,'recall':.85,'precision':.8095,'f1':.8293,'distribucion':{'BAJO':54,'MEDIO':42,'ALTO':24}})


@bp.get('/estado-modelo')
@require_roles('director','docente')
def model_status():
    if request.args.get('tipo_datos')=='demostracion':
        try:
            _,meta=demo120.manifest()
            return jsonify(estado='disponible',version=meta['version'],umbral=meta['threshold'],corte='B1',experimental=True)
        except ValueError as e:return jsonify(estado='no_disponible',motivo=str(e))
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
    if kind=='curso':return send_file(demo120.RESOURCE/'Dataset_Simulado_120.xlsx',as_attachment=True,download_name='Dataset_Simulado_120.xlsx')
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
        limitation='Demostración sintética; evaluación reservada en 30 casos; no demuestra validez institucional ni calibración.' if r['rf']['version']==demo120.VERSION else 'Experimental B1; puntuación sin calibración demostrada; evaluación original: 6 registros 2025, un positivo y cuatro falsos positivos; requiere revisión humana.'
        values={k:r.get(k) for k in fields};values.update(modelo=r['rf']['version'],puntuacion=r['rf'].get('puntuacion'),umbral=r['rf']['umbral'],reglas=r['reglas']['nivel'],limitaciones_modelo=limitation)
        writer.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for k,v in values.items()})
    return send_file(BytesIO(out.getvalue().encode('utf-8-sig')),mimetype='text/csv',as_attachment=True,download_name='seguimiento_v3.csv')

FEATURE_EXPORT=v3.FEATURES[1:]
