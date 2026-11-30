"""Persistencia transaccional e historial inmutable por estudiante/año/periodo."""
import json

SCHEMA = '''
CREATE TABLE IF NOT EXISTS siagie_imports (
 id TEXT PRIMARY KEY, owner_id INTEGER NOT NULL, institution TEXT NOT NULL,
 sha256 TEXT NOT NULL, extension TEXT NOT NULL, defaults_json TEXT NOT NULL,
 rows_json TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'preview',
 created_at TEXT NOT NULL DEFAULT (datetime('now')), confirmed_at TEXT);
CREATE TABLE IF NOT EXISTS siagie_records (
 id INTEGER PRIMARY KEY, institution TEXT NOT NULL,
 student_id INTEGER NOT NULL REFERENCES estudiantes(id),
 year INTEGER NOT NULL, period TEXT NOT NULL, section_id INTEGER NOT NULL REFERENCES secciones(id),
 payload TEXT NOT NULL, import_id TEXT NOT NULL REFERENCES siagie_imports(id),
 version INTEGER NOT NULL DEFAULT 1,
 UNIQUE(institution,student_id,year,period));
CREATE TABLE IF NOT EXISTS siagie_revisions (
 id INTEGER PRIMARY KEY, record_id INTEGER NOT NULL REFERENCES siagie_records(id),
 version INTEGER NOT NULL, payload TEXT NOT NULL, import_id TEXT NOT NULL,
 actor_id INTEGER NOT NULL, reason TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT (datetime('now')), UNIQUE(record_id,version));
CREATE TABLE IF NOT EXISTS siagie_audit (
 id INTEGER PRIMARY KEY, actor_id INTEGER NOT NULL, action TEXT NOT NULL,
 reference TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now')));
'''


def dumps(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def audit(c, user, action, reference):
    c.execute('INSERT INTO siagie_audit(actor_id,action,reference) VALUES(?,?,?)',
              (user['id'], action, str(reference)))


def sections(c, user):
    rows = c.execute('''SELECT s.*, a.anio FROM secciones s JOIN configuracion_anio_escolar a
                        ON a.id=s.anio_escolar_id''').fetchall()
    return [dict(r) for r in rows if user['rol'] in ('admin', 'director') or
            (user.get('docente_id') and r['tutor_id'] == user['docente_id'])]


def resolve(c, r, user):
    options = [s for s in sections(c, user) if s['anio'] == r.get('anio') and
               s['grado'] == r.get('grado') and s['seccion'] == r.get('seccion')]
    # No inferimos nivel o turno cuando más de una sección coincide.
    if len(options) != 1:
        raise ValueError('Sección inexistente, ambigua o no autorizada para ese año/grado.')
    s = options[0]
    by_code = c.execute('SELECT * FROM estudiantes WHERE codigo_estudiante=?', (r['codigo'],)).fetchone() if r['codigo'] else None
    by_dni = c.execute('SELECT * FROM estudiantes WHERE dni=?', (r['dni'],)).fetchone() if r['dni'] else None
    if by_code and by_dni and by_code['id'] != by_dni['id']:
        raise ValueError('Identificadores contradictorios; revisar registro institucional.')
    student = by_code or by_dni
    if student:
        from .parser import key
        existing_name = ' '.join([student['nombres'], student['apellido_paterno'], student['apellido_materno']])
        if r['nombre'] and sorted(key(existing_name).split('_')) != sorted(key(r['nombre']).split('_')):
            raise ValueError('Nombre e identificador no coinciden; concilie con la matrícula.')
        if ((r['dni'] and student['dni'] and r['dni'] != student['dni']) or
            (r['codigo'] and student['codigo_estudiante'] and r['codigo'] != student['codigo_estudiante'])):
            raise ValueError('Identificador no coincide con el estudiante existente.')
        enrollment = c.execute('SELECT seccion_id FROM matriculas WHERE estudiante_id=? AND anio_escolar_id=?',
                               (student['id'], s['anio_escolar_id'])).fetchone()
        if enrollment and enrollment['seccion_id'] != s['id']:
            raise ValueError('Matrícula en otra sección; requiere conciliación institucional.')
        # Evita revelar una identidad ajena a docentes por consulta de identificadores.
        if user['rol'] == 'docente' and not enrollment:
            raise ValueError('Estudiante existente sin matrícula autorizada. Solicite conciliación al director.')
    elif not r['nombre']:
        raise ValueError('Estudiante nuevo sin nombre institucional.')
    return s, student


def validate(c, rows, user, institution):
    seen = set()
    for r in rows:
        if r.get('institucion') != institution:
            r['errores'].append('Institución no coincide con esta instalación.')
        if r['errores']:
            continue
        try:
            s, student = resolve(c, r, user)
            r['seccion_id'] = s['id']
            r['estudiante_id'] = student['id'] if student else None
            identity = ('id', student['id']) if student else ('codigo', r['codigo']) if r['codigo'] else ('dni', r['dni'])
            identities = [identity] + [('codigo', r['codigo'])] * bool(r['codigo']) + [('dni', r['dni'])] * bool(r['dni'])
            unique = {(i, r['anio'], r['periodo']) for i in identities}
            if unique & seen:
                raise ValueError('Registro duplicado en el archivo; corrija antes de confirmar.')
            seen.update(unique)
        except ValueError as e:
            r['errores'].append(str(e))
    return rows


def commit(c, rows, user, import_id, reason):
    counts = {'creados': 0, 'actualizados': 0, 'sin_cambios': 0}
    for r in rows:
        s, student = resolve(c, r, user)
        if not student:
            student_id = c.execute('INSERT INTO estudiantes(nombres,dni,codigo_estudiante) VALUES(?,?,?)',
                                   (r['nombre'], r['dni'] or None, r['codigo'] or None)).lastrowid
        else:
            student_id = student['id']
            # Completa solamente identificadores vacíos tras comprobar ambos identificadores.
            c.execute('UPDATE estudiantes SET dni=COALESCE(dni,?), codigo_estudiante=COALESCE(codigo_estudiante,?) WHERE id=?',
                      (r['dni'] or None, r['codigo'] or None, student_id))
        c.execute('INSERT OR IGNORE INTO matriculas(estudiante_id,seccion_id,anio_escolar_id) VALUES(?,?,?)',
                  (student_id, s['id'], s['anio_escolar_id']))
        payload = {k: r.get(k) for k in ('notas', 'situacion', 'asistencia', 'grado', 'seccion')}
        encoded = dumps(payload)
        old = c.execute('SELECT * FROM siagie_records WHERE institution=? AND student_id=? AND year=? AND period=?',
                        (r['institucion'], student_id, r['anio'], r['periodo'])).fetchone()
        if old and old['payload'] == encoded:
            counts['sin_cambios'] += 1
            continue
        version = old['version'] + 1 if old else 1
        if old:
            if not reason.strip():
                raise ValueError('Justifique la actualización de notas existentes.')
            record_id = old['id']
            c.execute('UPDATE siagie_records SET payload=?,import_id=?,version=? WHERE id=?',
                      (encoded, import_id, version, record_id))
            counts['actualizados'] += 1
        else:
            record_id = c.execute('''INSERT INTO siagie_records(institution,student_id,year,period,section_id,payload,import_id)
                VALUES(?,?,?,?,?,?,?)''', (r['institucion'], student_id, r['anio'], r['periodo'], s['id'], encoded, import_id)).lastrowid
            counts['creados'] += 1
        c.execute('INSERT INTO siagie_revisions(record_id,version,payload,import_id,actor_id,reason) VALUES(?,?,?,?,?,?)',
                  (record_id, version, encoded, import_id, user['id'], reason or 'Importación inicial'))
    c.execute("UPDATE siagie_imports SET state='confirmed',confirmed_at=datetime('now') WHERE id=?", (import_id,))
    audit(c, user, 'confirm', import_id)
    return counts


def records(c, user, institution):
    allowed = {s['id'] for s in sections(c, user)}
    rows = c.execute('''SELECT r.*, trim(e.nombres||' '||e.apellido_paterno||' '||e.apellido_materno) nombre
                        FROM siagie_records r JOIN estudiantes e ON e.id=r.student_id
                        WHERE institution=? ORDER BY year, CASE period WHEN 'FINAL' THEN 5 ELSE CAST(period AS INT) END''',
                     (institution,)).fetchall()
    return [{**dict(r), **json.loads(r['payload'])} for r in rows if r['section_id'] in allowed]
