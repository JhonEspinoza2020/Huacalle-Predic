"""Instala exclusivamente el artefacto privado del ZIP autorizado, sin entrenar."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend-sidecar'))
from siagie.v3 import FEATURES

if __name__=='__main__':
    target=root/'backend-sidecar/private/v3'
    with zipfile.ZipFile(sys.argv[1]) as archive:
        data=archive.read('modelo_random_forest_v3_B1.joblib')
        summary=json.loads(archive.read('resumen.json'))
    if summary['features']!=FEATURES or summary['umbral_elegido_en_validacion']!=.4:
        raise SystemExit('Paquete incompatible; no se instaló.')
    target.mkdir(parents=True,exist_ok=True)
    (target/'model.joblib').write_bytes(data)
    (target/'model.json').write_text(json.dumps({'sha256':hashlib.sha256(data).hexdigest(),'features':FEATURES,
                                               'sklearn':'1.8.0','experimental':True}),encoding='utf-8')
    print('Artefacto original instalado en backend-sidecar/private/v3/model.joblib')
