import os
import secrets
import subprocess
import sys
from pathlib import Path
import pytest

from paths import BACKEND_DIR, TESTS_DIR

pytest_plugins = ["fixtures_db"]

if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Desactiva login obligatorio en la suite de pytest (salvo tests que lo activen).
os.environ.setdefault("PREDICTEDU_AUTH", "0")
os.environ.setdefault("PREDICTEDU_TEST_ADMIN_PASSWORD", secrets.token_urlsafe(32))
os.environ.setdefault("PREDICTEDU_TEST_TEACHER_PASSWORD", secrets.token_urlsafe(32))


def _test_worker_python() -> Path | None:
    project = Path(__file__).resolve().parents[1]
    candidates = [
        project / ".venv-v3/Scripts/python.exe",
        project / ".venv-v3/bin/python",
    ]
    return next((candidate for candidate in candidates if candidate.is_file()), None)


@pytest.fixture(scope="session", autouse=True)
def configure_test_models(tmp_path_factory):
    worker = _test_worker_python()
    if not worker:
        raise RuntimeError("Falta .venv-v3 con scikit-learn 1.8.0 para ejecutar las pruebas de inferencia.")
    destination = tmp_path_factory.mktemp("huacalle-models")
    command = [str(worker), "scripts/build_test_models.py", "--directory", str(destination)]
    try:
        subprocess.run(command, cwd=Path(__file__).resolve().parents[1], check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"No se pudieron preparar los modelos temporales de prueba: {error.stderr}") from error
    with pytest.MonkeyPatch.context() as environment:
        environment.setenv("SIAGIE_V3_PYTHON", str(worker))
        environment.setenv("SIAGIE_V3_MODEL", str(destination / "v3-test.joblib"))
        environment.setenv("HUACALLE_DEMO_MODEL", str(destination / "demo120-test.joblib"))
        yield


@pytest.fixture(autouse=True)
def isolate_every_test(isolated_db):
    """También las pruebas heredadas usan una base temporal; no dejan alumnos ficticios."""
    return isolated_db


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "caja_negra: prueba de comportamiento externo (API, sin detalle de implementación)",
    )
    config.addinivalue_line(
        "markers",
        "caja_blanca: prueba con conocimiento de estructura interna (BD, módulos)",
    )
    config.addinivalue_line(
        "markers",
        "unitaria: prueba de función o módulo aislado",
    )
