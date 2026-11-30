import pytest

from app_loader import load_app_module


@pytest.mark.caja_blanca
def test_legacy_model_without_validation_is_not_deserialized(monkeypatch, tmp_path):
    app_module = load_app_module()

    fake_model_path = tmp_path / "modelo_rf.pkl"
    fake_model_path.write_text("fake", encoding="utf-8")

    sentinel_model = object()

    monkeypatch.setattr(app_module, "MODEL_PATH", fake_model_path)
    def forbidden(_):
        pytest.fail('No deserializar pickle sin validación')
    monkeypatch.setattr(app_module.joblib, "load", forbidden)

    loaded = app_module._load_model()
    assert loaded is None
