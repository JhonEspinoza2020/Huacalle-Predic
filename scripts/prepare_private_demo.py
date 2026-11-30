"""Prepara una demo privada derivada del Excel autorizado, sin desenlaces futuros."""
import argparse
import os
from pathlib import Path
import sys
from getpass import getpass
from openpyxl import Workbook

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend-sidecar'))
from siagie.v3 import FEATURES
from ml_models.optimize_delivery import load

def prepare(data,folder):
    folder=Path(folder).resolve()
    private=(ROOT/'backend-sidecar/private').resolve()
    if private not in folder.parents:raise ValueError('La demo debe quedar dentro de backend-sidecar/private/.')
    folder.mkdir(parents=True,exist_ok=True)
    db=folder/'demo.db'
    if db.exists():raise ValueError('La base demo ya existe; no se sobrescribe.')
    os.environ['PREDICTEDU_DB_PATH']=str(db)
    from provision_siagie import provision
    rows=[r for r in load(data) if r['bimestre']==1]
    password=getpass('Contraseña de la nueva cuenta demo (mínimo 12 caracteres): ')
    for year,grade in sorted({(r['anio'],r['grado']) for r in rows}):
        provision('demo_huacalle','Cuenta de demostración autorizada',password,year,grade,'A')
    for year,grade in sorted({(r['anio'],r['grado']) for r in rows}):
        workbook=Workbook();sheet=workbook.active;sheet.title='Registro_Estudiantes'
        columns=['id_estudiante','anio','bimestre',*FEATURES];sheet.append(columns)
        for row in rows:
            if (row['anio'],row['grado'])==(year,grade):sheet.append([row.get(k) for k in columns])
        workbook.save(folder/f'demo_{year}_{grade}.xlsx')
    print('Demo privada creada. Configure PREDICTEDU_DB_PATH con:',str(db))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--folder',type=Path,required=True)
    a=p.parse_args();prepare(a.data,a.folder)
