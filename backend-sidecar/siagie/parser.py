"""Extracción conservadora: nunca desplaza columnas ni completa calificaciones."""
import csv
import io
import re
import unicodedata
import zipfile
from pathlib import Path

MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 5000
STATUS = {'PRO', 'PG', 'PER', 'RR', 'PE', 'T', 'R'}
ALIASES = {
    'codigo': 'codigo', 'codigo_estudiante': 'codigo', 'codigo_siagie': 'codigo',
    'identificador_del_estudiante': 'codigo', 'dni': 'dni', 'documento': 'dni',
    'nombre': 'nombre', 'nombres_y_apellidos': 'nombre', 'apellidos_y_nombres': 'nombre',
    'nombre_completo': 'nombre', 'estudiante': 'nombre', 'ano': 'anio', 'ano_escolar': 'anio',
    'anio_academico': 'anio', 'anio_escolar': 'anio', 'anio': 'anio', 'grado': 'grado',
    'seccion': 'seccion', 'bimestre': 'periodo', 'periodo': 'periodo',
    'matematica': 'matematica', 'nota_matematica': 'matematica',
    'comunicacion': 'comunicacion', 'lenguaje': 'comunicacion', 'nota_lenguaje': 'comunicacion',
    'situacion': 'situacion', 'situacion_final': 'situacion', 'situacion_academica': 'situacion',
    'asistencias': 'asistencia', 'asistencia': 'asistencia', 'asistencia_porcentaje': 'asistencia',
    'institucion': 'institucion', 'codigo_modular': 'institucion',
}
AREAS = {'ciencia_tecnologia', 'ciencias_sociales', 'personal_social', 'arte_cultura',
         'educacion_fisica', 'ingles', 'educacion_religiosa', 'desarrollo_personal',
         'educacion_trabajo'}


def key(value):
    value = unicodedata.normalize('NFKD', str(value or '')).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '_', value.lower()).strip('_')


def period(value):
    v = key(value)
    aliases = {'i': '1', 'ii': '2', 'iii': '3', 'iv': '4', 'evaluacion_final': 'FINAL',
               'final': 'FINAL', 'anual': 'FINAL', 'primer_bimestre': '1',
               'segundo_bimestre': '2', 'tercer_bimestre': '3', 'cuarto_bimestre': '4'}
    v = aliases.get(v, v)
    if v not in {'1', '2', '3', '4', 'FINAL'}:
        raise ValueError('Seleccione bimestre 1-4 o evaluación FINAL.')
    return v


def grade(value):
    v = str('' if value is None else value).strip().upper()
    if not v or v in {'-', '--'}:
        return None
    if v in {'AD', 'A', 'B', 'C'}:
        return {'valor': v, 'escala': 'literal'}
    try:
        number = float(v.replace(',', '.'))
        if not 0 <= number <= 20:
            raise ValueError()
        return {'valor': number, 'escala': 'numerica_0_20'}
    except ValueError:
        raise ValueError('Calificación no reconocida; revisar escala original.') from None


def _headers(row):
    return [ALIASES.get(key(c), key(c)) for c in row]


def _is_header(row):
    h = _headers(row)
    return ('codigo' in h or 'dni' in h) and ('matematica' in h or 'comunicacion' in h)


def _table(rows, strict=False):
    header = None
    result = []
    for number, row in enumerate(rows, 1):
        values = ['' if v is None else str(v).strip() for v in row]
        if not any(values):
            continue
        if _is_header(values):
            h = _headers(values)
            if len(set(x for x in h if x)) != len([x for x in h if x]):
                raise ValueError('Columnas ambiguas o duplicadas. Revise el encabezado.')
            if header and h != header:
                raise ValueError('Las páginas tienen columnas diferentes. Revisión requerida.')
            header = h
            continue
        if header is None:
            if number > 40:
                break
            continue
        if len(values) != len(header):
            raise ValueError('Tabla desalineada: solicite archivo estructurado.')
        record = dict(zip(header, values))
        if strict and not (record.get('codigo') or record.get('dni')):
            raise ValueError('Fila PDF sin identificación fiable. Revisión requerida.')
        record['_fila'] = number
        result.append(record)
        if len(result) > MAX_ROWS:
            raise ValueError('Máximo 5000 registros por archivo.')
    if not header or not result:
        raise ValueError('No se encontró una tabla fiable con identificador y áreas. Use CSV/Excel estructurado.')
    return result


def extract(data, filename):
    if not data or len(data) > MAX_BYTES:
        raise ValueError('Archivo vacío o mayor de 10 MB.')
    ext = Path(filename).suffix.lower()
    try:
        if ext == '.csv':
            try:
                source = data.decode('utf-8-sig')
            except UnicodeDecodeError:
                source = data.decode('cp1252')
            dialect = csv.Sniffer().sniff(source[:8192], delimiters=',;\t')
            return _table(csv.reader(io.StringIO(source), dialect))
        if ext in {'.xlsx', '.xls'}:
            if ext == '.xlsx':
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    if sum(x.file_size for x in archive.infolist()) > 50 * 1024 * 1024:
                        raise ValueError('Libro expandido demasiado grande.')
                    if any('vbaProject' in x.filename for x in archive.infolist()):
                        raise ValueError('No se permiten macros.')
                from openpyxl import load_workbook
                book = load_workbook(io.BytesIO(data), read_only=True, data_only=False)
                try:
                    sheets = [s for s in book if s.sheet_state == 'visible']
                    if len(sheets) != 1 or sheets[0].max_row > MAX_ROWS + 40:
                        raise ValueError('Use un libro con una sola hoja visible y hasta 5000 registros.')
                    rows = list(sheets[0].values)
                    if any(isinstance(v, str) and v.startswith('=') for row in rows for v in row):
                        raise ValueError('No se admiten fórmulas; exporte los valores originales.')
                    return _table(rows)
                finally:
                    book.close()
            import xlrd
            book = xlrd.open_workbook(file_contents=data)
            if book.nsheets != 1 or book.sheet_by_index(0).nrows > MAX_ROWS + 40:
                raise ValueError('Use una sola hoja y hasta 5000 registros.')
            s = book.sheet_by_index(0)
            return _table([s.row_values(i) for i in range(s.nrows)])
        if ext == '.pdf':
            if not data.startswith(b'%PDF-'):
                raise ValueError('Firma PDF inválida.')
            import pdfplumber
            output = []
            with pdfplumber.open(io.BytesIO(data)) as pdf:
                if len(pdf.pages) > 100:
                    raise ValueError('Máximo 100 páginas.')
                for page in pdf.pages:
                    tables = page.extract_tables()
                    if len(tables) != 1:
                        raise ValueError('PDF ambiguo o escaneado. Requiere revisión o CSV/Excel.')
                    # Cada página debe repetir encabezados; nunca se infieren posiciones.
                    output.extend(_table(tables[0], strict=True))
            if len(output) > MAX_ROWS:
                raise ValueError('Máximo 5000 registros.')
            return output
        raise ValueError('Use .xlsx, .xls, .csv o PDF tabular verificable.')
    except ValueError:
        raise
    except Exception:
        raise ValueError('No se pudo interpretar el archivo de forma fiable. Revise su estructura.') from None


def normalize(raw, defaults):
    errors, warnings = [], []
    r = {'fila': raw.get('_fila'), 'codigo': str(raw.get('codigo', '')).strip(),
         'dni': str(raw.get('dni', '')).strip(), 'nombre': str(raw.get('nombre', '')).strip()}
    for field in ('codigo', 'dni'):
        if r[field].endswith('.0') and r[field][:-2].isdigit():
            r[field] = r[field][:-2]
    if not r['codigo'] and not r['dni']:
        errors.append('Falta identificador: no se asocia por nombre.')
    if r['dni'] and not re.fullmatch(r'\d{8}', r['dni']):
        errors.append('DNI inválido; preserve ceros iniciales como texto.')
    for field in ('anio', 'grado', 'seccion', 'periodo', 'institucion'):
        original = raw.get(field) or defaults.get(field)
        try:
            if not original:
                raise ValueError(f'Falta {field}.')
            v = period(original) if field == 'periodo' else str(original).strip()
            if field in {'anio', 'grado'}:
                numeric = float(v)
                if not numeric.is_integer():
                    raise ValueError(f'{field} debe ser entero.')
                v = int(numeric)
                if not ((2000 <= v <= 2100) if field == 'anio' else (1 <= v <= 6)):
                    raise ValueError(f'{field} fuera de rango.')
            if field == 'seccion':
                v = v.upper()
                if not re.fullmatch(r'[A-Z0-9]{1,8}', v):
                    raise ValueError('Sección inválida.')
            if raw.get(field) and defaults.get(field):
                expected = period(defaults[field]) if field == 'periodo' else str(defaults[field]).upper()
                if str(v).upper() != expected:
                    raise ValueError(f'{field} contradice el contexto seleccionado.')
            r[field] = v
        except (ValueError, TypeError) as e:
            errors.append(str(e))
    r['notas'] = {}
    for area in ['matematica', 'comunicacion', *sorted(AREAS)]:
        try:
            r['notas'][area] = grade(raw.get(area))
        except ValueError as e:
            r['notas'][area] = None
            errors.append(f'{area}: {e}')
    for area in ('matematica', 'comunicacion'):
        if not r['notas'][area]:
            warnings.append(f'Sin nota de {area}.')
    r['situacion'] = str(raw.get('situacion', '')).strip().upper() or None
    if r['situacion'] and r['situacion'] not in STATUS:
        errors.append('Código de situación no reconocido. Revisar leyenda del acta.')
    r['asistencia'] = None
    if raw.get('asistencia'):
        try:
            r['asistencia'] = float(str(raw['asistencia']).replace('%', '').replace(',', '.'))
            if not 0 <= r['asistencia'] <= 100:
                raise ValueError()
        except ValueError:
            errors.append('Asistencia debe ser un porcentaje entre 0 y 100.')
    r['errores'], r['advertencias'] = errors, warnings
    return r
