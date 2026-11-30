"""Prepara sólo contexto y datos sintéticos mediante el importador autenticado."""
import argparse,io,json,os,re,sqlite3,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend-sidecar'))

def prepare(database,credentials,do_import,*,account=None):
    database=database.resolve();os.environ['PREDICTEDU_DB_PATH']=str(database);os.environ['PREDICTEDU_AUTH']='1'
    private=(ROOT/'backend-sidecar/private').resolve()
    if not database.is_relative_to(private):raise ValueError('La base de demostración debe estar en el directorio privado.')
    backup=private/'backups/curso-2026-11-28';backup.mkdir(parents=True,exist_ok=True)
    if database.exists() and not (backup/'antes.db').exists():
        with sqlite3.connect(database) as source,sqlite3.connect(backup/'antes.db') as target:source.backup(target)
    if account is None:
        text=credentials.read_text(encoding='utf-8');username=re.search(r'^Usuario:\s*(.+)$',text,re.M)[1].strip();password=re.search(r'^Contraseña:\s*(.+)$',text,re.M)[1].strip()
    else:
        username, password = account
    from database.repository import init_database,get_connection
    init_database(seed=False)
    from siagie import demo120
    data=json.loads((demo120.RESOURCE/'dataset.json').read_text(encoding='utf-8'))
    with get_connection() as c:
        user=c.execute('SELECT id,docente_id,rol FROM usuarios_sistema WHERE username=?',(username,)).fetchone()
        if not user or user['rol'] not in ('director','admin'):raise ValueError('La preparación requiere una cuenta local autorizada.')
        for person in data['identities'].values():
            c.execute('INSERT OR IGNORE INTO configuracion_anio_escolar(anio) VALUES(?)',(person['anio'],))
            year=c.execute('SELECT id FROM configuracion_anio_escolar WHERE anio=?',(person['anio'],)).fetchone()[0]
            c.execute("INSERT INTO secciones(anio_escolar_id,nivel_educativo,grado,seccion,tutor_id) SELECT ?,'secundaria',?,?,? WHERE NOT EXISTS(SELECT 1 FROM secciones WHERE anio_escolar_id=? AND nivel_educativo='secundaria' AND grado=? AND seccion=?)",
                      (year,person['grado'],person['seccion'],user['docente_id'],year,person['grado'],person['seccion']))
    if do_import:
        from app import app
        client=app.test_client();session=client.post('/api/auth/login',json={'username':username,'password':password})
        if session.status_code!=200:raise ValueError('No se pudo autenticar la preparación.')
        headers={'Authorization':'Bearer '+session.json['token']}
        path=demo120.RESOURCE/'Dataset_Simulado_120.xlsx'
        preview=client.post('/api/siagie/v3/preview',headers=headers,data={'file':(io.BytesIO(path.read_bytes()),path.name)})
        if preview.status_code!=200 or preview.json.get('errores'):raise ValueError('Previsualización del curso no válida: '+str(preview.json))
        result=client.post('/api/siagie/v3/'+preview.json['id']+'/confirm',headers=headers,json={})
        if result.status_code!=200:raise ValueError('No se pudo confirmar: '+str(result.json))
        visible=client.get('/api/siagie/v3/resultados?tipo_datos=demostracion',headers=headers).json
        if visible['conteos']['identificadores_unicos']!=120:raise ValueError('El conjunto activo no contiene 120 estudiantes.')
        print(json.dumps({'estado':'preparado','estudiantes':120,'riesgos':visible['resumen'],'modelo':'RF-DEMO-120-B1'},ensure_ascii=True))
    else:print('Contexto local del curso preparado. Importe el Excel desde la aplicación.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--database',type=Path,required=True);p.add_argument('--credentials',type=Path,required=True);p.add_argument('--import',dest='do_import',action='store_true')
    a=p.parse_args();prepare(a.database,a.credentials,a.do_import)
