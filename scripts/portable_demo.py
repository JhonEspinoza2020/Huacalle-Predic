"""Launch the portable Windows demonstration with a new local database."""

from functools import partial
from getpass import getpass
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from secrets import token_urlsafe
import sys
from threading import Thread
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend-sidecar'
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(ROOT / 'scripts'))
DATABASE = BACKEND / 'private' / 'demostracion.db'
USERNAME = 'demo_huacalle'
LIVE_USERNAME = 'demo_en_vivo'


def main():
    os.environ.update(
        PREDICTEDU_DB_PATH=str(DATABASE),
        PREDICTEDU_AUTH='1',
        SIAGIE_V3_PYTHON=str(ROOT / 'python-v3' / 'python.exe'),
        SIAGIE_LIVE_DEMO_USER=LIVE_USERNAME,
    )
    for key in ('HUACALLE_DEMO_MODEL', 'SIAGIE_V3_MODEL', 'SIAGIE_PRIVATE_DIR', 'PREDICTEDU_SECRET_KEY'):
        os.environ.pop(key, None)
    if '--prepare-only' in sys.argv:
        os.environ['PREDICTEDU_SECRET_KEY'] = token_urlsafe(48)
    from database.repository import get_connection, init_database
    from provision_siagie import provision_with_hash
    from prepare_academic_demo import prepare

    init_database(seed=False)
    with get_connection() as connection:
        ready = connection.execute('SELECT 1 FROM siagie_v3_records LIMIT 1').fetchone()
        account = connection.execute('SELECT 1 FROM usuarios_sistema WHERE username=?', (USERNAME,)).fetchone()
    if not ready:
        print(f'Usuario de la demostración: {USERNAME}')
        password = os.environ.pop('HUACALLE_PACKAGE_DEMO_PASSWORD', None)
        if password is None:
            password = getpass('Contraseña de demostración: ')
            if password != getpass('Confirma la contraseña: '):
                raise SystemExit('Las contraseñas no coinciden.')
        if len(password) < 7:
            raise SystemExit('La contraseña de demostración debe tener al menos siete caracteres.')
        if not account:
            from werkzeug.security import generate_password_hash
            course_hash = generate_password_hash(password)
            live_hash = generate_password_hash(password)
            provision_with_hash(USERNAME, 'Responsable de demostración', course_hash, 2026, 1, 'A')
            for grade in range(1, 6):
                provision_with_hash(LIVE_USERNAME, 'Docente de demostración en vivo', live_hash, 2026, grade, 'V', role='docente')
        prepare(DATABASE, None, True, account=(USERNAME, password))

    if '--prepare-only' in sys.argv:
        return

    with ThreadingHTTPServer(('127.0.0.1', 1420), partial(SimpleHTTPRequestHandler, directory=ROOT / 'dist')) as frontend:
        from werkzeug.serving import make_server
        from app import app
        with make_server('127.0.0.1', 5000, app, threaded=True) as backend:
            Thread(target=backend.serve_forever, daemon=True).start()
            print('Huacalle-Predic: http://127.0.0.1:1420/')
            if '--no-browser' not in sys.argv:
                webbrowser.open('http://127.0.0.1:1420/')
            try:
                frontend.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                backend.shutdown()


if __name__ == '__main__':
    main()
