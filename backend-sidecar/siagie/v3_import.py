"""Contenedores y contexto institucional; no modifica variables ni inferencia V3."""
import io
import zipfile
import csv
from pathlib import PurePosixPath
from . import v3, store


def read_upload(data, filename):
    from .demo_metadata import enrich
    if len(data)>v3.MAX_BYTES:
        raise ValueError('Archivo mayor de 10 MB.')
    if filename.lower().endswith('.xlsx'):
        raw,meta=v3.read_excel(data, with_metadata=True)
        return enrich(raw,meta,data)
    if filename.lower().endswith('.csv'):
        try:content=data.decode('utf-8-sig')
        except UnicodeDecodeError:raise ValueError('CSV no legible: guárdelo con codificación UTF-8.') from None
        try:delimiter=csv.Sniffer().sniff(content[:4096],delimiters=',;\t').delimiter
        except csv.Error:delimiter=','
        reader=csv.DictReader(io.StringIO(content),delimiter=delimiter)
        headers=[h.strip() for h in reader.fieldnames or []]
        if len(set(headers))!=len(headers):raise ValueError('CSV: encabezados duplicados.')
        required={'id_estudiante','anio','bimestre',*v3.FEATURES}-{'faltas_acumuladas'}
        if not required.issubset(headers):raise ValueError('CSV incompatible con el registro bimestral: faltan columnas obligatorias.')
        allowed=required|{'faltas_acumuladas','modo_demostracion','seccion','nivel_educativo','turno','escala'}
        raw=[]
        for i,values in enumerate(reader,2):
            if i>5001:raise ValueError('Máximo 5000 filas por archivo.')
            if None in values:raise ValueError(f'CSV, fila {i}: número de columnas incorrecto.')
            if not any(str(v or '').strip() for v in values.values()):continue
            raw.append({**{k.strip():v if v!='' else None for k,v in values.items() if k.strip() in allowed},'_fila':i})
        if not raw:raise ValueError('CSV sin registros.')
        return enrich(raw,{'hoja':'Registro_Estudiantes (CSV)'})
    if not filename.lower().endswith('.zip'):
        raise ValueError('Seleccione un XLSX o un ZIP con libros XLSX compatibles con V3.')
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members=[f for f in archive.infolist() if not f.is_dir() and not f.filename.startswith('__MACOSX/')]
            if not members or len(members)>20 or any(not f.filename.lower().endswith('.xlsx') for f in members):
                raise ValueError('ZIP incompatible: debe contener entre 1 y 20 libros XLSX, sin otros tipos de archivo.')
            if sum(f.file_size for f in members)>50*1024*1024:
                raise ValueError('ZIP expandido mayor de 50 MB.')
            rows=[];sheets=[];expanded=0
            for member in members:
                if member.flag_bits&1:raise ValueError('ZIP cifrado: exporte una copia sin contraseña.')
                if member.file_size>v3.MAX_BYTES:raise ValueError('Un XLSX del ZIP supera 10 MB.')
                content=archive.read(member)
                with zipfile.ZipFile(io.BytesIO(content)) as book:
                    expanded+=sum(f.file_size for f in book.infolist())
                if expanded>50*1024*1024:raise ValueError('Los libros del ZIP expandidos superan 50 MB.')
                part,meta=read_upload(content,member.filename)
                for row in part:row['_archivo']=PurePosixPath(member.filename).name
                rows.extend(part);sheets.append(meta['hoja'])
                if len(rows)>5000:raise ValueError('Máximo 5000 registros por importación ZIP.')
            if len({r.get('_dataset_id') for r in rows})>1:
                raise ValueError('El archivo mezcla conjuntos con modelos distintos. Impórtelos por separado.')
            return enrich(rows,{'hoja':', '.join(sheets),'archivos':len(members)})
    except zipfile.BadZipFile:
        raise ValueError('Contenedor ZIP o XLSX interno dañado o con extensión incorrecta.') from None


def assign_sections(c,raw,user,selected=None):
    options=store.sections(c,user)
    selected_option=next((s for s in options if s['id']==selected),None)
    if selected is not None and selected_option is None:raise ValueError('Sección no autorizada.')
    targets=[]
    for row in raw:
        def same_number(field,value):
            try:return float(row.get(field))==value
            except (TypeError,ValueError):return False
        candidates=[s for s in options if same_number('anio',s['anio']) and same_number('grado',s['grado'])]
        for field in ('seccion','nivel_educativo','turno'):
            value=str(row.get(field) or '').strip().casefold()
            if value:candidates=[s for s in candidates if str(s.get(field) or '').strip().casefold()==value]
        if selected_option is not None:candidates=[s for s in candidates if s['id']==selected]
        targets.append(candidates[0]['id'] if len(candidates)==1 else None)
    return targets


def checked_rows(c,raw,user,targets,authorize):
    from flask import current_app
    rows=v3.validate(raw,current_app.config.get('SIAGIE_V3_RANGES'))
    if len({r.get('_dataset_id') for r in raw})>1:
        raise ValueError('El archivo mezcla conjuntos con modelos distintos. Impórtelos por separado.')
    for row,source,target in zip(rows,raw,targets):
        if target is None:
            row['errores'].append('Sección inexistente, ambigua o no autorizada. Complete sección/nivel/turno en el archivo o seleccione una sección de destino.')
        else:authorize(c,[row],user,target)
    if len({row['modo_demostracion'] for row in rows})>1:
        raise ValueError('Separe los datos ficticios y los institucionales en importaciones diferentes.')
    return rows
