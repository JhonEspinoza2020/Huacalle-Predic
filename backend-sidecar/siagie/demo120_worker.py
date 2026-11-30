"""Inferencia sintética aislada: sólo recibe las once variables permitidas."""
import hashlib,json,socket,sys
from pathlib import Path
import joblib
import numpy as np
import sklearn

def blocked(*a,**k):raise RuntimeError('Sin red')
socket.socket.connect=blocked;socket.create_connection=blocked
if sklearn.__version__!='1.8.0':raise SystemExit('Entorno incompatible')
path=Path(sys.argv[1]);meta=json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
if hashlib.sha256(path.read_bytes()).hexdigest()!=meta['sha256']:raise SystemExit('Artefacto incompatible')
matrix=np.asarray(json.load(sys.stdin)['matrix'],dtype=float)
if matrix.ndim!=2 or matrix.shape[1]!=11 or not np.isfinite(matrix).all():raise SystemExit('Matriz incompatible')
model=joblib.load(path)
scores=model.predict_proba(matrix)[:,list(model.classes_).index(1)]
print(json.dumps({'scores':scores.tolist()}))
