"""Proceso local aislado; recibe solo la matriz permitida, nunca identidades/etiquetas."""
import json
import sys
import joblib
import numpy as np
import sklearn

if __name__=='__main__':
    import socket
    def offline(*args,**kwargs): raise RuntimeError('Inferencia local sin red')
    socket.socket.connect=offline
    socket.create_connection=offline
    if sklearn.__version__!='1.8.0': raise SystemExit('Versión incompatible')
    bundle=joblib.load(sys.argv[1])
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from siagie.v3 import FEATURES
    if bundle['features']!=FEATURES or bundle['corte']!='B1' or bundle['umbral']!=.4:
        raise SystemExit('Contrato incompatible')
    matrix=np.asarray(json.load(sys.stdin)['matrix'],dtype=float)
    if matrix.ndim!=2 or matrix.shape[1]!=len(FEATURES) or not np.isfinite(matrix).all():
        raise SystemExit('Características incompatibles')
    model=bundle['pipeline']
    scores=model.predict_proba(matrix)[:,list(model.classes_).index(1)]
    print(json.dumps({'scores':scores.tolist()}))
