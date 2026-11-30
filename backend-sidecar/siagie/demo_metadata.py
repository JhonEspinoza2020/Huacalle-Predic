"""Identidades sintéticas fuera de la matriz predictora y del entrenamiento."""
import io,json
from . import v3,demo120

def identities_from_book(data):
    from openpyxl import load_workbook
    book=load_workbook(io.BytesIO(data),read_only=True,data_only=False)
    try:
        if 'Identidades_DEMO' not in book.sheetnames:return {}
        sheet=book['Identidades_DEMO'];sheet.reset_dimensions();it=sheet.iter_rows(values_only=True)
        headers=[str(x or '').strip() for x in next(it,())]
        required={'id_estudiante','nombres_apellidos_ficticios','grado','seccion','anio','modo_demostracion'}
        if not required.issubset(headers):raise ValueError('Identidades_DEMO: faltan columnas de identidad ficticia.')
        result={}
        for values in it:
            if not any(v is not None for v in values):continue
            r=dict(zip(headers,values));key=str(r['id_estudiante'] or '').strip()
            if not key or key in result:raise ValueError('Identidades_DEMO: identificador vacío o duplicado.')
            if str(r['modo_demostracion']).upper() not in ('SI','SÍ','TRUE','1'):raise ValueError('Identidades_DEMO debe contener sólo identidades ficticias.')
            name=str(r['nombres_apellidos_ficticios'] or '').strip()
            if not name or len(name)>200:raise ValueError('Identidades_DEMO: nombre requerido, máximo 200 caracteres.')
            result[key]={'nombre':name,'grado':int(r['grado']),'seccion':str(r['seccion']).strip(),'anio':int(r['anio']),'ficticia':True}
        return result
    finally:book.close()

def enrich(raw,metadata,data=None):
    rows=v3.validate(raw)
    if any(r['errores'] or r['faltantes'] for r in rows):return raw,metadata
    path=demo120.RESOURCE/'dataset.json'
    known=json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    cohort=demo120.fingerprint(rows)
    identities=identities_from_book(data) if data is not None else {r['id_estudiante']:r['_demo_identity'] for r in raw if r.get('_demo_identity')}
    if cohort==known.get('dataset_id') and not identities:identities=known['identities']
    for source,row in zip(raw,rows):
        key=row['id_estudiante'];person=identities.get(key)
        if person:
            if not row['modo_demostracion']:raise ValueError('Las identidades ficticias no se pueden vincular a datos institucionales.')
            if (person['anio'],person['grado'])!=(row['anio'],row['grado']):raise ValueError('Identidades_DEMO: año o grado no coincide con los registros.')
            source['_demo_identity']=person;source.setdefault('seccion',person['seccion'])
        elif identities:raise ValueError('Falta la identidad ficticia de un estudiante del archivo.')
        if cohort==known.get('dataset_id'):
            source['_dataset_id']=cohort
            source.setdefault('nivel_educativo','secundaria')
            if not row['modo_demostracion']:raise ValueError('El dataset del curso es exclusivamente sintético.')
    return raw,{**metadata,'identidades':sum(bool(r.get('_demo_identity')) for r in raw),'dataset_id':cohort if cohort==known.get('dataset_id') else None}
