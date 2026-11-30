"""Auditoría privada del artefacto original y evaluación RF/híbrido, sin redes."""
import importlib.util
import json
import sys
from pathlib import Path
import socket

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend-sidecar'))
from siagie.v3 import FEATURES,validate,evaluate

def main(source,package,output):
    # Todas las conexiones nuevas están bloqueadas durante esta verificación.
    def offline(*args,**kwargs): raise RuntimeError('Red bloqueada durante prueba offline')
    socket.socket.connect=offline; socket.create_connection=offline
    spec=importlib.util.spec_from_file_location('reproduce',root/'backend-sidecar/ml_models/reproduce_v3.py')
    experiment=importlib.util.module_from_spec(spec);spec.loader.exec_module(experiment)
    records=experiment.load(source); valid,_=experiment.prepare(records)
    test=[r for r in valid if r['anio']==2025]
    sanitized=[{**{k:r.get(k) for k in ['id_estudiante','anio','bimestre',*FEATURES]},'_fila':i} for i,r in enumerate(test,2)]
    result=evaluate(validate(sanitized))
    if not all(r['rf']['disponible'] for r in result): raise ValueError('Modelo original no disponible')
    import numpy as np
    y=np.array([int(r['desercion_posterior']) for r in test])
    scores=np.array([r['rf']['puntuacion'] for r in result])
    hybrid=np.array([int(r['nivel_final']=='ALTO') for r in result])
    rule=np.array([int(r['reglas']['nivel']=='ALTO') for r in result])
    original=json.loads((Path(package)/'resumen.json').read_text(encoding='utf-8'))
    reproduced=json.loads((Path(output)/'resumen.json').read_text(encoding='utf-8'))
    import csv
    saved=list(csv.DictReader((Path(package)/'predicciones_test_2025.csv').open(encoding='utf-8-sig')))
    same_predictions=all(abs(float(row['probabilidad_rf'])-s)<.000011 for row,s in zip(saved,scores)) and len(saved)==len(scores)
    ids=lambda year:{r['id_estudiante'] for r in valid if r['anio']==year}
    report={'offline_socket_blocked':True,'original_metrics_reproduced':original['metrics']==reproduced['metrics'],
            'original_artifact_scores_match':same_predictions,'RF':experiment.score(y,scores,.4),
            'hybrid_high':experiment.score(y,hybrid,.5),'rules_high':experiment.score(y,rule,.5),
            'initial_2023_test_id_overlap':len(ids(2023)&ids(2025)),
            'reincorporated_positive_records':sum(r.get('desercion_posterior')==1 and r.get('reincorporacion_posterior')==1 for r in valid),
            'warning':'Solo seis registros de prueba y un positivo. Evaluación experimental, no garantía.'}
    Path(output,'verificacion_integracion.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(report,indent=2,ensure_ascii=False))

if __name__=='__main__': main(*sys.argv[1:])
