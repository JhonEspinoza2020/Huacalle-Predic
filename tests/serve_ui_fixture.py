"""Servidor desechable para pruebas de navegador; nunca usa la base institucional."""
import sys
import tempfile
from pathlib import Path

if '--test-fixtures' not in sys.argv:
    raise SystemExit('Requiere --test-fixtures; no usar para operación institucional.')
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'backend-sidecar'))
(root / 'tmp').mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='siagie-ui-', dir=root / 'tmp') as folder:
    from database import db_setup, repository
    db_setup.get_db_path = lambda: str(Path(folder) / 'fixture.db')
    repository.get_db_path = db_setup.get_db_path
    repository.init_database(seed=True)
    from app import app
    app.config['SIAGIE_PRIVATE_DIR'] = str(Path(folder) / 'uploads')
    app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)
