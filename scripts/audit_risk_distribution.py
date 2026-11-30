"""Auditoría agregada de sólo lectura. No exporta códigos, nombres ni etiquetas."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend-sidecar'))
from siagie import v3


def audit(database):
    database=Path(database).resolve();before=hashlib.sha256(database.read_bytes()).hexdigest()
    with sqlite3.connect('file:'+database.as_posix()+'?mode=ro',uri=True) as c:
        rows=[json.loads(r[0]) for r in c.execute('SELECT payload FROM siagie_v3_records ORDER BY year,period')]
    result={}
    for name,demo in [('institucional',False),('demostracion',True)]:
        group=[r for r in rows if bool(r.get('modo_demostracion'))==demo]
        latest={(r['id_estudiante'],r['anio']):r for r in group};records=list(latest.values())
        high=[r for r in records if r['nivel_final']=='ALTO']
        discrepancies=[]
        for r in records:
            expected=v3.rules(r)['nivel']
            rf=r['rf'].get('disponible') and r['rf'].get('puntuacion',0)>=.4
            final='ALTO' if rf else expected
            if expected!=r['reglas']['nivel'] or final!=r['nivel_final']:discrepancies.append(1)
        result[name]={
            'registros_bimestrales':len(group),'registros_estudiante_anio':len(records),
            'identificadores_unicos':len({r['id_estudiante'] for r in records}),
            'nivel_final':dict(Counter(r['nivel_final'] for r in records)),
            'altas_por_origen':{k:sum(r['origen_alerta']==k for r in high) for k in ('modelo','reglas','ambos')},
            'altas_reglas_por_nivel':dict(Counter(r['reglas']['nivel'] for r in high)),
            'rf_positivo':sum(r['rf'].get('clasificacion')=='ALERTA' for r in records),
            'por_anio':dict(Counter(r['anio'] for r in records)),
            'discrepancias_con_criterios_vigentes':len(discrepancies)}
    assert hashlib.sha256(database.read_bytes()).hexdigest()==before,'La base cambió durante la auditoría.'
    result['criterios']={'rf_umbral':.4,'corte':'B1','proporcion_C':.25,'inasistencias_proporcion':.20,'faltas_consecutivas':5,
                        'ALTO':'RF positivo o ambas condiciones pedagógicas; orígenes mutuamente excluyentes.',
                        'ambos':'RF positivo y reglas MEDIO o ALTO.',
                        'unidad':'Último bimestre por identificador/año; un código repetido en años distintos cuenta varias veces.',
                        'datos_personales_exportados':False}
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--database',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=audit(args.database)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
