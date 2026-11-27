"""Contrato V3 y reglas independientes. Sin etiquetas futuras en inferencia."""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import subprocess
from .parser import MAX_BYTES

FEATURES = ['grado','faltas_bimestre','faltas_acumuladas','faltas_consecutivas_max',
            'dias_clase_registrados','tardanzas_acumuladas','competencias_AD','competencias_A',
            'competencias_B','competencias_C','repitio_anio_anterior']
ROOT = Path(__file__).resolve().parents[2]
RULES = {'porcentaje_faltas': .20, 'consecutivas': 5, 'proporcion_C': .25}
RANGES = [(0,10,'C'),(11,14,'B'),(15,17,'A'),(18,20,'AD')]


def normalize_grade(value, ranges=None):
    if str(value).upper() in ('AD','A','B','C'):
        return {'original':value,'escala':'literal','categoria':str(value).upper(),'version_normalizacion':'literal-v1'}
    n = float(value)
    if not math.isfinite(n) or not 0 <= n <= 20 or not n.is_integer():
        raise ValueError('Nota vigesimal entera entre 0 y 20 requerida.')
    matches = [label for low, high, label in (ranges or RANGES) if low <= n <= high]
    if len(matches) != 1:
        raise ValueError('Rangos de escala ambiguos o incompletos.')
    return {'original':value,'escala':'vigesimal_provisional','categoria':matches[0],'version_normalizacion':'rangos-provisionales-v1'}


class ExcelImportError(ValueError):
    """Error de archivo con clasificación segura para la vista de revisión."""
    def __init__(self,code,message,**details):
        super().__init__(message)
        self.code=code
        self.details=details


def read_excel(data,with_metadata=False):
    import zipfile
    from xml.etree.ElementTree import ParseError
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise ExcelImportError('XLSX_READER_UNAVAILABLE','El lector XLSX no está instalado en el backend. Contacte con administración.') from None
    if not data or len(data) > MAX_BYTES:
        raise ExcelImportError('XLSX_SIZE_LIMIT','Archivo vacío o mayor de 10 MB.')
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(e.file_size for e in z.infolist()) > 50*1024*1024:
                raise ExcelImportError('XLSX_EXPANSION_LIMIT','El libro expandido supera 50 MB.')
            if '[Content_Types].xml' not in z.namelist():
                raise ExcelImportError('XLSX_INVALID_CONTAINER','El archivo ZIP no contiene un documento XLSX válido.')
        book = load_workbook(io.BytesIO(data),read_only=True,data_only=False)
        try:
            sheet = book['Registro_Estudiantes'] if 'Registro_Estudiantes' in book.sheetnames else book.active
            if sheet is None:
                raise ExcelImportError('XLSX_SCHEMA_MISMATCH','XLSX válido, pero sin una hoja de cálculo seleccionable.')
            # Las dimensiones son metadatos opcionales o pueden ser inexactas.
            # No comparar max_row=None ni usar límites declarados para truncar datos.
            sheet.reset_dimensions()
            matrix=sheet.iter_rows(values_only=True)
            first=next(matrix,())
            headers=[str(v if v is not None else '').strip() for v in first]
            named=[h for h in headers if h]
            if not named:
                raise ExcelImportError('XLSX_SCHEMA_MISMATCH','XLSX válido, pero la fila 1 no contiene encabezados. Use la plantilla V3.',hoja=sheet.title,fila=1)
            if len(set(named))!=len(named):
                raise ExcelImportError('XLSX_DUPLICATE_HEADERS','XLSX válido, pero hay encabezados duplicados en la fila 1.',hoja=sheet.title,fila=1)
            required = {'id_estudiante','anio','bimestre',*FEATURES} - {'faltas_acumuladas'}
            if 'notas_vigesimales' in headers:
                required -= {'competencias_'+c for c in ['AD','A','B','C']}
            if required-set(headers):
                missing=sorted(required-set(headers))
                raise ExcelImportError('XLSX_MISSING_COLUMNS','XLSX válido, pero la hoja seleccionada no tiene la estructura V3. Columnas obligatorias ausentes: '+', '.join(missing),hoja=sheet.title,fila=1,columnas_faltantes=missing)
            # Lista permitida: las etiquetas nunca salen de este lector hacia inferencia/BD.
            allowed = {'id_estudiante','anio','bimestre','escala','notas_vigesimales','modo_demostracion','seccion','nivel_educativo','turno',*FEATURES}
            rows=[];blank=0
            empty=lambda value:value is None or (isinstance(value,str) and not value.strip())
            for i,row in enumerate(matrix,2):
                if i>5001:
                    raise ExcelImportError('XLSX_ROW_LIMIT','Máximo 5000 filas de datos por hoja.',hoja=sheet.title,fila=i)
                if all(empty(v) for v in row):
                    blank+=1
                    continue
                for column,value in enumerate(row):
                    if not empty(value) and (column>=len(headers) or not headers[column]):
                        raise ExcelImportError('XLSX_UNNAMED_COLUMN','XLSX válido, pero hay datos en una columna sin encabezado.',hoja=sheet.title,fila=i,columna=column+1)
                rows.append({**{k:row[c] if c<len(row) else None for c,k in enumerate(headers) if k in allowed},'_fila':i})
            if not rows:
                raise ExcelImportError('XLSX_NO_RECORDS','XLSX válido con encabezados V3, pero sin registros para previsualizar.',hoja=sheet.title)
            metadata={'hoja':sheet.title,'columnas':[name for name in named if name in allowed],'filas_vacias_omitidas':blank}
            return (rows,metadata) if with_metadata else rows
        finally:
            book.close()
    except ExcelImportError:
        raise
    except zipfile.BadZipFile:
        raise ExcelImportError('XLSX_INVALID_CONTAINER','No se puede abrir el contenedor XLSX. Puede estar dañado, cifrado o tener una extensión incorrecta.') from None
    except (ParseError,SyntaxError,EOFError):
        raise ExcelImportError('XLSX_DAMAGED_XML','El contenido XML del XLSX está dañado o incompleto. Exporte una copia nueva desde Excel.') from None
    except Exception:
        raise ExcelImportError('XLSX_READER_ERROR','El lector no pudo interpretar este libro. No se puede concluir que esté corrupto; exporte una copia XLSX compatible o contacte con administración.') from None


def validate(rows,ranges=None):
    output=[]; seen=set(); groups={}
    for raw in rows:
        r={k:raw.get(k) for k in ['id_estudiante','anio','bimestre','escala',*FEATURES]}
        r['fila']=raw['_fila']; r['errores']=[]; r['faltantes']=[]
        demo=str(raw.get('modo_demostracion') or '').strip().upper()
        r['modo_demostracion']=demo in ('SI','SÍ','1','TRUE')
        if demo not in ('','SI','SÍ','1','TRUE','NO','0','FALSE'):
            r['errores'].append('modo_demostracion: use SI o NO.')
        if raw.get('notas_vigesimales') is not None:
            try:
                grades=[normalize_grade(v.strip(),ranges) for v in str(raw['notas_vigesimales']).split(';')]
                r['notas_originales']=grades; r['escala']='vigesimal_provisional'
                for cat in ['AD','A','B','C']: r['competencias_'+cat]=sum(g['categoria']==cat for g in grades)
            except (ValueError,TypeError): r['errores'].append('notas_vigesimales: valores inválidos o rangos incompletos.')
        if not r['id_estudiante'] or len(str(r['id_estudiante']))>100:
            r['errores'].append('id_estudiante: identificador requerido (máximo 100 caracteres).')
        else:
            r['id_estudiante']=str(r['id_estudiante'])
        for col in ['anio','bimestre',*FEATURES]:
            v=r[col]
            if v is None or v=='':
                r[col]=None; r['faltantes'].append(col); continue
            try:
                if isinstance(v,str) and v.startswith('='):
                    r['errores'].append(col+': contiene una fórmula. Importe valores calculados, no fórmulas.')
                    r[col]=None
                    continue
                n=float(v)
                if not math.isfinite(n) or not n.is_integer() or n<0:
                    raise ValueError()
                r[col]=int(n)
            except (ValueError,TypeError):
                r['errores'].append(col+': se requiere entero no negativo.'); r[col]=None
        for col,low,high in [('anio',2000,2100),('bimestre',1,4),('grado',1,5),('repitio_anio_anterior',0,1)]:
            if r[col] is None or not low<=r[col]<=high:
                r['errores'].append(col+': ausente o fuera de rango.')
        if r['dias_clase_registrados']==0:
            r['errores'].append('dias_clase_registrados: debe ser mayor de cero.')
        if all(r[c] is not None for c in ('faltas_bimestre','dias_clase_registrados')) and r['faltas_bimestre']>r['dias_clase_registrados']:
            r['errores'].append('faltas_bimestre: supera días registrados del bimestre.')
        if all(r[c] is not None for c in ('faltas_consecutivas_max','faltas_bimestre')) and r['faltas_consecutivas_max']>r['faltas_bimestre']:
            r['errores'].append('faltas_consecutivas_max: supera faltas del bimestre.')
        identity=(r['id_estudiante'],r['anio'],r['bimestre'])
        if identity in seen: r['errores'].append('id_estudiante/anio/bimestre: duplicado.')
        seen.add(identity)
        groups.setdefault((r['id_estudiante'],r['anio']),[]).append(r); output.append(r)
    for group in groups.values():
        prior=[]
        for r in sorted(group,key=lambda r:r['bimestre'] or 0):
            b=r['bimestre']; sequence=prior+[r]
            complete=b and [v['bimestre'] for v in sequence]==list(range(1,b+1)) and all(v['faltas_bimestre'] is not None and v['dias_clase_registrados'] is not None for v in sequence)
            if complete:
                total=sum(v['faltas_bimestre'] for v in sequence)
                if r['faltas_acumuladas'] is None:
                    r['faltas_acumuladas']=total
                    r['faltantes']=[v for v in r['faltantes'] if v!='faltas_acumuladas']
                elif r['faltas_acumuladas']!=total:
                    r['errores'].append('faltas_acumuladas: contradice secuencia completa.')
            if r['faltas_acumuladas'] is not None and r['faltas_bimestre'] is not None and r['faltas_acumuladas']<r['faltas_bimestre']:
                r['errores'].append('faltas_acumuladas: inferior a faltas del bimestre.')
            prior.append(r)
    return output


def rules(r, config=None):
    cfg={**RULES,**(config or {})}; missing=[k for k in FEATURES if r.get(k) is None]
    notes=sum(r.get('competencias_'+c) or 0 for c in ['AD','A','B','C'])
    if not notes: missing.append('competencias: sin observaciones')
    if not r.get('dias_clase_registrados'): missing.append('dias_clase_registrados: sin denominador válido')
    if missing:
        return {'nivel':'INFORMACIÓN INSUFICIENTE','motivos':['Falta '+v for v in missing]}
    low=r['competencias_C']/notes>=cfg['proporcion_C']
    prolonged=(r['faltas_bimestre']/r['dias_clase_registrados']>=cfg['porcentaje_faltas'] or r['faltas_consecutivas_max']>=cfg['consecutivas'])
    return {'nivel':'ALTO' if low and prolonged else 'MEDIO' if low or prolonged else 'BAJO',
            'motivos':(['Competencias en C por encima del umbral.'] if low else [])+
                      (['Inasistencias prolongadas según porcentaje o secuencia registrada.'] if prolonged else [])}


def predict(rows):
    python=Path(os.environ.get('SIAGIE_V3_PYTHON',ROOT/'.venv-v3'/'Scripts'/'python.exe'))
    model=Path(os.environ.get('SIAGIE_V3_MODEL',ROOT/'backend-sidecar'/'private'/'v3'/'model.joblib'))
    try:
        manifest=json.loads(model.with_suffix('.json').read_text(encoding='utf-8'))
        if manifest['sha256']!=hashlib.sha256(model.read_bytes()).hexdigest() or manifest['features']!=FEATURES:
            raise ValueError()
        request={'matrix':[[r[k] for k in FEATURES] for r in rows]}
        result=subprocess.run([str(python),str(Path(__file__).with_name('v3_worker.py')),str(model)],
                              input=json.dumps(request),text=True,capture_output=True,timeout=45,check=True)
        scores=json.loads(result.stdout)['scores']
        if len(scores)!=len(rows) or any(not isinstance(s,(float,int)) or not math.isfinite(s) or not 0<=s<=1 for s in scores):
            raise ValueError()
        return scores
    except Exception:
        raise ValueError('Modelo V3 no disponible, incompatible o corrupto. Revise el entorno local y el manifiesto.') from None


def evaluate(rows,config=None):
    results=[]; ready=[]; indices=[]
    for r in rows:
        school=rules(r,config)
        result={**r,'reglas':school,'rf':{'disponible':False,'version':'V3-B1','umbral':.4},
                'nivel_final':school['nivel'],'recomendacion':'Revisar evidencias y acordar seguimiento escolar.'}
        if r['bimestre']!=1: result['rf']['motivo']='V3 validado experimentalmente solo para B1.'
        elif r.get('escala') not in (None,'','literal'): result['rf']['motivo']='Escala nueva no validada para Random Forest.'
        elif school['nivel']=='INFORMACIÓN INSUFICIENTE': result['rf']['motivo']='Información insuficiente.'
        elif not r.get('errores'):
            ready.append(r); indices.append(len(results))
        results.append(result)
    if ready:
        try:
            scores=predict(ready)
            for index,score in zip(indices,scores):
                result=results[index]; result['rf'].update(disponible=True,puntuacion=score,clasificacion='ALERTA' if score>=.4 else 'CONTINUIDAD')
                if score>=.4: result['nivel_final']='ALTO'
        except ValueError as e:
            for index in indices: results[index]['rf']['motivo']=str(e)
    for result in results:
        model_alert=result['rf'].get('clasificacion')=='ALERTA'
        rule_alert=result['reglas']['nivel'] in ('ALTO','MEDIO')
        result['origen_alerta']='ambos' if model_alert and rule_alert else 'modelo' if model_alert else 'reglas' if rule_alert else 'ninguno'
        result['version_reglas']='seguimiento-bimestral-v1'
        result['score_random_forest']=result['rf'].get('puntuacion')
        result['prediccion_random_forest']=result['rf'].get('clasificacion')
        result['alerta_reglas']=result['reglas']['nivel']
        result['alerta_final']=result['nivel_final']
        result['motivos_alerta']=result['reglas']['motivos']+(['Puntuación RF supera el umbral experimental.'] if model_alert else [])
    return results
