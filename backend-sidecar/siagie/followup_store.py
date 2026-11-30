"""Bitácora con estados e historial; conserva el texto original de los registros previos."""
from datetime import date,datetime,timezone
import json

STATES=('registrado','pendiente','en_curso','realizado','cancelado')
def migrate(cursor):
    columns={r[1] for r in cursor.execute('PRAGMA table_info(siagie_v3_followups)')}
    for name,definition in {'responsible':"TEXT NOT NULL DEFAULT ''",'action_date':"TEXT NOT NULL DEFAULT ''",'status':"TEXT NOT NULL DEFAULT 'registrado'",'history':"TEXT NOT NULL DEFAULT '[]'",'version':'INTEGER NOT NULL DEFAULT 1'}.items():
        if name not in columns:cursor.execute(f'ALTER TABLE siagie_v3_followups ADD COLUMN {name} {definition}')

def validate(body,user):
    kind=body.get('tipo');note=str(body.get('nota','')).strip()
    responsible=str(body.get('responsable') or user.get('nombre_completo') or user.get('username') or 'Usuario autorizado').strip()
    action_date=str(body.get('fecha') or date.today().isoformat())
    status=body.get('estado','pendiente')
    if kind not in ('intervencion','contacto','reforzamiento','convivencia') or not 3<=len(note)<=2000:
        raise ValueError('Seleccione una acción y escriba una observación de 3 a 2000 caracteres.')
    if status not in STATES or not 1<=len(responsible)<=150:raise ValueError('Estado o responsable no válido.')
    try:date.fromisoformat(action_date)
    except ValueError:raise ValueError('Fecha no válida; use año-mes-día.') from None
    return kind,note,responsible,action_date,status

def display_text(value):
    original=str(value or '');current=original
    def score(s):return sum(s.count(token) for token in ('Ã','Â','â€','ðŸ','ï¿½'))
    for _ in range(2):
        candidates=[]
        for encoding in ('cp1252','latin1'):
            try:
                repaired=current.encode(encoding).decode('utf-8')
                if score(repaired)<score(current):candidates.append(repaired)
            except (UnicodeEncodeError,UnicodeDecodeError):pass
        if not candidates:break
        current=min(candidates,key=score)
    return current
