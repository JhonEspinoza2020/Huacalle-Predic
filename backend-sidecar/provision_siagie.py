"""Provisionamiento local explícito, sin alumnos ni credenciales de demostración."""
import argparse
from getpass import getpass
from werkzeug.security import generate_password_hash
from database.repository import init_database, get_connection


def provision(username, name, password, year, grade, section, level='secundaria', role='director'):
    if len(password) < 12:
        raise ValueError('Utilice una contraseña de al menos 12 caracteres.')
    provision_with_hash(username, name, generate_password_hash(password), year, grade, section, level, role)


def provision_with_hash(username, name, password_hash, year, grade, section, level='secundaria', role='director'):
    if not 2000 <= year <= 2100 or not 1 <= grade <= (5 if level == 'secundaria' else 6):
        raise ValueError('Año o grado fuera de rango.')
    if not username.strip() or not name.strip() or not section.isalnum() or len(section) > 8:
        raise ValueError('Usuario, nombre o sección inválidos.')
    init_database(seed=False)
    with get_connection() as c:
        existing = c.execute('SELECT * FROM usuarios_sistema WHERE username=?', (username,)).fetchone()
        if existing:
            # No cambia roles ni contraseñas de cuentas existentes de forma implícita.
            if existing['rol'] != role:
                raise ValueError('La cuenta ya existe con otro rol.')
            teacher_id = existing['docente_id']
        else:
            teacher_id = c.execute('INSERT INTO docentes(nombres,cargo) VALUES(?,?)', (name, 'director' if role == 'director' else 'docente')).lastrowid
            c.execute('INSERT INTO usuarios_sistema(docente_id,username,password_hash,rol) VALUES(?,?,?,?)',
                      (teacher_id, username, password_hash, role))
        active = c.execute('SELECT 1 FROM configuracion_anio_escolar WHERE activo=1').fetchone()
        c.execute('INSERT OR IGNORE INTO configuracion_anio_escolar(anio,activo) VALUES(?,?)', (year, 0 if active else 1))
        year_id = c.execute('SELECT id FROM configuracion_anio_escolar WHERE anio=?', (year,)).fetchone()[0]
        c.execute('INSERT OR IGNORE INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion,tutor_id) VALUES(?,?,?,?,?)',
                  (year_id, level, grade, section.upper(), teacher_id))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--usuario', required=True); p.add_argument('--nombre', required=True)
    p.add_argument('--anio', type=int, required=True); p.add_argument('--grado', type=int, required=True)
    p.add_argument('--seccion', required=True); p.add_argument('--nivel', choices=['primaria','secundaria'], default='secundaria')
    p.add_argument('--rol', choices=['director','docente'], default='director')
    a = p.parse_args()
    password = getpass('Contraseña institucional (12 caracteres como mínimo): ')
    if password != getpass('Repita la contraseña: '):
        raise SystemExit('Las contraseñas no coinciden.')
    provision(a.usuario, a.nombre, password, a.anio, a.grado, a.seccion, a.nivel, a.rol)
    print('Cuenta y sección verificadas. No se añadieron estudiantes.')
