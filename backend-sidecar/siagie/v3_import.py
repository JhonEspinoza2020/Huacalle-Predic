"""Contenedores y contexto institucional; no modifica variables ni inferencia V3."""
import io
import zipfile
from pathlib import PurePosixPath
from . import v3, store


def read_upload(data, filename):
    if len(data)>v3.MAX_BYTES:
        raise ValueError('Archivo mayor de 10 MB.')
    if filename.lower().endswith('.xlsx'):
        return v3.read_excel(data, with_metadata=True)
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
                part,meta=v3.read_excel(content, with_metadata=True)
                for row in part:row['_archivo']=PurePosixPath(member.filename).name
                rows.extend(part);sheets.append(meta['hoja'])
                if len(rows)>5000:raise ValueError('Máximo 5000 registros por importación ZIP.')
            return rows,{'hoja':', '.join(sheets),'archivos':len(members)}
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
    for row,source,target in zip(rows,raw,targets):
        if target is None:
            row['errores'].append('Sección inexistente, ambigua o no autorizada. Complete sección/nivel/turno en el archivo o seleccione una sección de destino.')
        else:authorize(c,[row],user,target)
    if len({row['modo_demostracion'] for row in rows})>1:
        raise ValueError('Separe los datos ficticios y los institucionales en importaciones diferentes.')
    return rows
