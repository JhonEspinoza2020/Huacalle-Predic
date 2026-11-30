"""PF-01..12 reales con Flask, SQLite reiniciada y artefacto original; base temporal."""
import io
import json
import os
from pathlib import Path
import socket
import secrets
import sys
import subprocess
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend-sidecar'))
from database import db_setup,repository
from openpyxl import Workbook
from siagie import v3


def workbook(rows):
    book=Workbook();sheet=book.active;header=list(rows[0]);sheet.append(header)
    for row in rows:sheet.append([row.get(k) for k in header])
    buf=io.BytesIO();book.save(buf);buf.seek(0);return buf


def run(out):
    def blocked(*args,**kwargs):raise RuntimeError('Red bloqueada durante PF')
    socket.socket.connect=blocked;socket.create_connection=blocked
    os.environ['PREDICTEDU_AUTH']='1'
    os.environ.setdefault('PREDICTEDU_TEST_ADMIN_PASSWORD',secrets.token_urlsafe(32))
    os.environ.setdefault('PREDICTEDU_TEST_TEACHER_PASSWORD',secrets.token_urlsafe(32))
    evidence=[]
    (ROOT/'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='delivery-PF-') as folder:
        path=str(Path(folder)/'test.db');db_setup.get_db_path=lambda:path;repository.get_db_path=lambda:path
        repository.init_database(seed=True)
        from app import app
        app.config['SIAGIE_PRIVATE_DIR']=str(Path(folder)/'originals');client=app.test_client()
        def record(identifier,objective,procedure,expected,observed,passed):
            evidence.append({'id':identifier,'objective':objective,'data':'Fixtures sintéticos solo en base temporal, artefacto RF original real',
                             'procedure':procedure,'expected':expected,'observed':observed,'status':'aprobado' if passed else 'fallido'})
        t=time.perf_counter();login=client.post('/api/auth/login',json={'username':'admin','password':os.environ['PREDICTEDU_TEST_ADMIN_PASSWORD']})
        headers={'Authorization':'Bearer '+login.json.get('token','')}
        record('PF-01','Inicio de sesión','POST login y acceso autenticado','200 y token',login.status_code,login.status_code==200 and bool(login.json.get('token')))
        s=next(s for s in client.get('/api/siagie/opciones',headers=headers).json['secciones'] if s['nivel_educativo']=='secundaria')
        base={**dict.fromkeys(v3.FEATURES,0),'id_estudiante':'PF-FIXTURE','anio':s['anio'],'grado':s['grado'],
              'bimestre':1,'dias_clase_registrados':40,'competencias_A':10}
        def preview(rows):return client.post('/api/siagie/v3/preview',headers=headers,data={'seccion_id':str(s['id']),'file':(workbook(rows),'pf.xlsx')})
        pre=preview([base]);record('PF-02','Importación','POST XLSX preview','Una fila válida',pre.status_code,pre.status_code==200 and pre.json['errores']==0)
        invalid=preview([base,base]);missing=preview([{**base,'tardanzas_acumuladas':None}]);bad=preview([{**base,'faltas_bimestre':41}])
        record('PF-03','Validación','Duplicado, vacío y faltas mayores que días','Error, faltante, error',
               {'duplicate_errors':invalid.json['errores'],'missing':missing.json['registros'][0]['faltantes'],'invalid_absences':bad.json['errores']},
               invalid.json['errores']>0 and 'tardanzas_acumuladas' in missing.json['registros'][0]['faltantes'] and bad.json['errores']>0)
        confirmed=client.post('/api/siagie/v3/'+pre.json['id']+'/confirm',json={},headers=headers);r=confirmed.json['registros'][0]
        record('PF-04','Procesamiento','Confirmación y conteos preservados','10 competencias A y cero faltas documentadas',r['competencias_A'],r['competencias_A']==10 and r['faltas_bimestre']==0)
        record('PF-05','RF real','Worker aislado sobre observación completa','Score finito 0..1',r['rf'],r['rf']['disponible'] and 0<=r['rf']['puntuacion']<=1)
        levels=[]
        for i,change in enumerate([{}, {'competencias_C':5}, {'competencias_C':5,'faltas_bimestre':10,'faltas_acumuladas':10}]):
            p=preview([{**base,'id_estudiante':'PF-LEVEL-'+str(i),'bimestre':2,**change}]);q=client.post('/api/siagie/v3/'+p.json['id']+'/confirm',json={},headers=headers)
            levels.append(q.json['registros'][0]['nivel_final'])
        record('PF-06','Alertas','Importar tres observaciones B2, reglas separadas de RF B1','BAJO, MEDIO, ALTO',levels,levels==['BAJO','MEDIO','ALTO'])
        detail=client.get('/api/siagie/v3/resultados',headers=headers).json
        reasons=[row['motivos_alerta'] for row in detail['registros'] if row['nivel_final']=='ALTO']
        record('PF-07','Explicación','Consultar motivos y origen en API','ALTO con motivos y origen',reasons,bool(reasons) and all(reasons))
        t_report=time.perf_counter();report=client.get('/api/siagie/v3/reporte',headers=headers);report_ms=(time.perf_counter()-t_report)*1000
        record('PF-08','Reporte','GET CSV autenticado','200 con datos',{'http':report.status_code,'bytes':len(report.data),'ms':report_ms},report.status_code==200 and b'PF-FIXTURE' in report.data)
        # Segundo cliente/arranque lógico, mismo archivo SQLite; no depender de memoria del cliente.
        restart_code="""import os,sys,json,socket
os.environ['PREDICTEDU_DB_PATH']=sys.argv[1]
os.environ['PREDICTEDU_AUTH']='1'
sys.path.insert(0,sys.argv[2])
def blocked(*a,**k):raise RuntimeError('Sin red')
socket.socket.connect=blocked
from app import app
headers=json.load(sys.stdin)
print(json.dumps(app.test_client().get('/api/siagie/v3/resultados',headers=headers).get_json()))
"""
        restarted=subprocess.run([sys.executable,'-c',restart_code,path,str(ROOT/'backend-sidecar')],input=json.dumps(headers),text=True,capture_output=True,check=True,timeout=30)
        count=json.loads(restarted.stdout)['total']
        record('PF-10','Persistencia','Arrancar Flask en un proceso Python nuevo sobre el mismo SQLite','4 registros conservados',count,count==4)
        new_client=app.test_client()
        denied=new_client.get('/api/siagie/v3/resultados')
        record('PF-11','Seguridad','GET sin token','401',denied.status_code,denied.status_code==401)
        corrupt=client.post('/api/siagie/v3/preview',headers=headers,data={'seccion_id':str(s['id']),'file':(io.BytesIO(b'invalid'),'bad.xlsx')})
        healthy=client.get('/api/siagie/v3/resultados',headers=headers)
        record('PF-12','Recuperación','XLSX corrupto seguido de consulta válida','400 controlado y servicio disponible',{'bad':corrupt.status_code,'healthy':healthy.status_code},corrupt.status_code==400 and healthy.status_code==200)
        physical=os.environ.get('HUACALLE_PHYSICAL_OFFLINE')=='1'
        record('PF-09','Offline','Todos los PF ejecutados con sockets bloqueados; prueba física requiere test_physical_offline.ps1 en sesión administradora',
               'Flujo real con conectividad física deshabilitada',{'elapsed_s':time.perf_counter()-t,'external_sockets_blocked':True,'physical_disconnect_verified':physical},
               physical and r['rf']['disponible'] and all(e['status']=='aprobado' for e in evidence))
        if not physical:evidence[-1]['status']='bloqueado'
    evidence.sort(key=lambda e:e['id']);Path(out).write_text(json.dumps(evidence,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(evidence,indent=2,ensure_ascii=False))
    if any(e['status']=='fallido' for e in evidence):raise SystemExit(1)
    if any(e['status']=='bloqueado' for e in evidence):raise SystemExit(2)

if __name__=='__main__':run(sys.argv[1])
