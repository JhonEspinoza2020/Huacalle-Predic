"""Servidor desechable para pruebas de navegador; nunca usa la base institucional."""
import sys
import tempfile
import os
import zipfile
from pathlib import Path

if '--test-fixtures' not in sys.argv:
    raise SystemExit('Requiere --test-fixtures; no usar para operación institucional.')
if not os.environ.get('PREDICTEDU_TEST_ADMIN_PASSWORD') or not os.environ.get('PREDICTEDU_TEST_TEACHER_PASSWORD'):
    raise SystemExit('Configure las contraseñas efímeras PREDICTEDU_TEST_ADMIN_PASSWORD y PREDICTEDU_TEST_TEACHER_PASSWORD.')
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend-sidecar'))
(root / 'tmp').mkdir(exist_ok=True)
with zipfile.ZipFile(root/'tmp/v3-demo-fixture.zip','w',zipfile.ZIP_DEFLATED) as demo_zip:
    demo_zip.write(root/'backend-sidecar/resources/v3/Demostracion_Ficticia_V3.xlsx','B1/ejemplo.xlsx')
with zipfile.ZipFile(root/'tmp/course120.zip','w',zipfile.ZIP_DEFLATED) as demo_zip:
    demo_zip.write(root/'backend-sidecar/resources/demo120/Dataset_Simulado_120.xlsx','datos/curso.xlsx')
if '--offline' in sys.argv:
    import socket
    original_connect=socket.socket.connect
    def local_only(sock,address):
        if isinstance(address,tuple) and address[0] not in ('127.0.0.1','localhost','::1'):raise RuntimeError('Red externa bloqueada en la prueba offline.')
        return original_connect(sock,address)
    socket.socket.connect=local_only
with tempfile.TemporaryDirectory(prefix='siagie-ui-', dir=root / 'tmp') as folder:
    if os.environ.get('TEST_FIXTURE_DIR'):
        fixture_path=Path(os.environ['TEST_FIXTURE_DIR']).resolve()
        if not fixture_path.is_relative_to((root/'tmp').resolve()):
            raise SystemExit('La base desechable debe estar dentro de tmp del proyecto.')
        fixture_path.mkdir(parents=True,exist_ok=True)
        folder=str(fixture_path)
    from database import db_setup, repository
    db_setup.get_db_path = lambda: str(Path(folder) / 'fixture.db')
    repository.get_db_path = db_setup.get_db_path
    repository.init_database(seed=True)
    with repository.get_connection() as c:
        c.execute('INSERT OR IGNORE INTO configuracion_anio_escolar(anio) VALUES(2023)')
        year_id=c.execute('SELECT id FROM configuracion_anio_escolar WHERE anio=2023').fetchone()[0]
        c.execute("INSERT OR IGNORE INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion,tutor_id) VALUES(?,'secundaria',1,'A',2)",(year_id,))
        year_2026=c.execute('SELECT id FROM configuracion_anio_escolar WHERE anio=2026').fetchone()[0]
        for grade in (1,2,3,4,5):
            c.execute("INSERT INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion,tutor_id) SELECT ?,'secundaria',?,'A',2 WHERE NOT EXISTS(SELECT 1 FROM secciones WHERE anio_escolar_id=? AND nivel_educativo='secundaria' AND grado=? AND seccion='A')",(year_2026,grade,year_2026,grade))
        # Cuenta docente desechable para comprobar el mismo flujo con permisos limitados.
        from werkzeug.security import generate_password_hash
        c.execute("INSERT OR IGNORE INTO usuarios_sistema(docente_id,username,password_hash,rol,activo) VALUES(2,'v3docente',?,'docente',1)",(generate_password_hash(os.environ['PREDICTEDU_TEST_TEACHER_PASSWORD']),))
    from app import app
    app.config['SIAGIE_PRIVATE_DIR'] = str(Path(folder) / 'uploads')
    app.run(host='127.0.0.1', port=int(os.environ.get('TEST_PORT','5000')), debug=False, use_reloader=False)
