import hashlib
import json
import os
from pathlib import Path
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request, send_file
from auth_guard import get_current_user, require_roles
from database.repository import get_connection
from risk_engine import evaluar_seguimiento
from . import parser, store
from .reports import export

bp = Blueprint('siagie', __name__, url_prefix='/api/siagie')


def institution():
    # Una base institucional por instalación. Nunca se acepta desde el cliente.
    return os.environ.get('SIAGIE_INSTITUTION', '32857')


def private_dir():
    path = Path(current_app.config.get('SIAGIE_PRIVATE_DIR') or os.environ.get('SIAGIE_PRIVATE_DIR') or
                Path(__file__).resolve().parents[1] / 'private' / 'siagie')
    path.mkdir(parents=True, exist_ok=True)
    return path


@bp.errorhandler(ValueError)
def invalid(error):
    return jsonify(error=str(error)), 400


@bp.after_request
def private_response(response):
    response.headers['Cache-Control'] = 'no-store, private'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response


def preview(raw, defaults, user, c):
    normalized = [parser.normalize(r, {**defaults, 'institucion': institution()}) for r in raw]
    return store.validate(c, normalized, user, institution())


def review_payload(identifier, rows):
    return {'id': identifier, 'registros': rows, 'total': len(rows),
            'validos': sum(not r['errores'] for r in rows),
            'con_errores': sum(bool(r['errores']) for r in rows),
            'notas_faltantes': sum(len(r['advertencias']) for r in rows),
            'sin_identificador': sum(not (r['codigo'] or r['dni']) for r in rows),
            'periodos': sorted({r.get('periodo', 'sin_reconocer') for r in rows})}


@bp.get('/opciones')
@require_roles('director', 'docente')
def options():
    with get_connection() as c:
        return jsonify(secciones=store.sections(c, get_current_user()), institucion=institution(),
                       ml={'habilitado': False, 'motivo': 'Sin modelo validado para uso operativo. Se utilizan indicadores pedagógicos.'})


@bp.post('/preview')
@require_roles('director', 'docente')
def upload():
    f = request.files.get('file')
    if not f or not f.filename:
        raise ValueError('Seleccione un archivo SIAGIE.')
    data = f.read(parser.MAX_BYTES + 1)
    raw = parser.extract(data, f.filename)
    defaults = {k: request.form.get(k, '') for k in ('anio', 'grado', 'seccion', 'periodo')}
    user = get_current_user()
    identifier = uuid4().hex
    extension = Path(f.filename).suffix.lower()
    with get_connection() as c:
        rows = preview(raw, defaults, user, c)
        # Archivo privado con identificador aleatorio; no se conserva nombre con PII.
        target = private_dir() / (identifier + extension)
        with target.open('xb') as original:
            original.write(data)
        try:
            c.execute('''INSERT INTO siagie_imports(id,owner_id,institution,sha256,extension,defaults_json,rows_json)
                          VALUES(?,?,?,?,?,?,?)''', (identifier, user['id'], institution(), hashlib.sha256(data).hexdigest(),
                                                   extension, store.dumps(defaults), store.dumps(raw)))
            store.audit(c, user, 'preview', identifier)
        except Exception:
            target.unlink(missing_ok=True)
            raise
    return jsonify(review_payload(identifier, rows))


@bp.post('/<identifier>/confirm')
@require_roles('director', 'docente')
def confirm(identifier):
    body = request.get_json(silent=True) or {}
    user = get_current_user()
    with get_connection() as c:
        c.execute('BEGIN IMMEDIATE')
        batch = c.execute('SELECT * FROM siagie_imports WHERE id=? AND owner_id=? AND institution=?',
                          (identifier, user['id'], institution())).fetchone()
        if not batch:
            return jsonify(error='Importación no disponible.'), 404
        if batch['state'] == 'confirmed':
            return jsonify(estado='ya_confirmado')
        raw = json.loads(batch['rows_json'])
        corrections = body.get('correcciones', {})
        reason = str(body.get('justificacion', '')).strip()
        if not isinstance(corrections, dict) or len(reason) > 1000:
            raise ValueError('Correcciones o justificación inválidas.')
        if corrections and not reason:
            raise ValueError('Las correcciones requieren una justificación.')
        for index, correction in corrections.items():
            if not str(index).isdigit() or int(index) >= len(raw) or not isinstance(correction, dict):
                raise ValueError('Índice de corrección inválido.')
            allowed = {'codigo', 'dni', 'nombre', 'matematica', 'comunicacion', 'situacion', 'asistencia'}
            if set(correction) - allowed:
                raise ValueError('Campo de corrección no permitido.')
            raw[int(index)].update(correction)
        rows = preview(raw, json.loads(batch['defaults_json']), user, c)
        if any(r['errores'] for r in rows):
            return jsonify({**review_payload(identifier, rows), 'error': 'Corrija los errores antes de confirmar.'}), 422
        result = store.commit(c, rows, user, identifier, reason)
        # Preserva original y versión corregida auditada.
        c.execute('UPDATE siagie_imports SET rows_json=? WHERE id=?', (store.dumps(raw), identifier))
    return jsonify(estado='confirmado', **result)


def evaluated(c, user):
    records = store.records(c, user, institution())
    grouped = {}
    for r in records:
        history = grouped.setdefault(r['student_id'], [])
        r.update(evaluar_seguimiento(r, history, current_app.config.get('SIAGIE_RULES')))
        history.append(r)
    return records


def filtered(rows):
    fields = {'anio': 'year', 'grado': 'grado', 'seccion': 'seccion', 'periodo': 'period'}
    for param, field in fields.items():
        value = request.args.get(param)
        if value:
            rows = [r for r in rows if str(r[field]) == value]
    # Un estudiante por contexto; al no elegir periodo se presenta el último disponible.
    latest = {}
    for r in rows:
        latest[(r['student_id'], r['year'])] = r
    rows = list(latest.values())
    for field in ('nivel_atencion', 'estado_evaluacion'):
        if request.args.get(field):
            rows = [r for r in rows if r[field] == request.args[field]]
    priority = {'prioritaria': 0, 'seguimiento': 1, 'incompleto': 2, 'sin_alerta': 3}
    return sorted(rows, key=lambda r: (priority[r['nivel_atencion']], r['nombre']))


@bp.get('/resultados')
@require_roles('director', 'docente')
def results():
    with get_connection() as c:
        rows = filtered(evaluated(c, get_current_user()))
        store.audit(c, get_current_user(), 'evaluate', len(rows))
    summary = {k: sum(r['nivel_atencion'] == k for r in rows) for k in ('prioritaria', 'seguimiento', 'sin_alerta', 'incompleto')}
    summary['registros_incompletos'] = sum(r['estado_evaluacion'] == 'incompleto' for r in rows)
    return jsonify(registros=rows, resumen=summary, total=len(rows), ml_habilitado=False)


@bp.get('/estudiantes/<int:student_id>')
@require_roles('director', 'docente')
def detail(student_id):
    user = get_current_user()
    with get_connection() as c:
        history = [r for r in evaluated(c, user) if r['student_id'] == student_id]
        if not history:
            return jsonify(error='Estudiante no disponible.'), 404
        # Las intervenciones se limitan a los años con matrícula autorizada.
        interventions = [dict(r) for r in c.execute('SELECT * FROM intervenciones WHERE estudiante_id=?',
                                                   (student_id,)).fetchall()
                         if user['rol'] in ('admin', 'director') or r['docente_id'] == user.get('docente_id')]
        revisions = [dict(r) for r in c.execute('''SELECT v.version,v.reason,v.created_at,v.import_id,v.record_id
            FROM siagie_revisions v JOIN siagie_records r ON r.id=v.record_id WHERE r.student_id=?''', (student_id,))
                     if r['record_id'] in {h['id'] for h in history}]
        store.audit(c, user, 'detail', student_id)
    return jsonify(historial=history, intervenciones=interventions, revisiones=revisions, ml_habilitado=False)


@bp.get('/reportes/<fmt>')
@require_roles('director', 'docente')
def report(fmt):
    with get_connection() as c:
        rows = filtered(evaluated(c, get_current_user()))
        output, mime = export(rows, fmt)
        store.audit(c, get_current_user(), 'export_' + fmt, len(rows))
    return send_file(output, mimetype=mime, as_attachment=True, download_name='seguimiento_siagie.' + fmt)
