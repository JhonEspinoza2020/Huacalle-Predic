from io import BytesIO
from html import escape


def export(rows, fmt):
    headings = ['Estudiante', 'Año', 'Grado', 'Sección', 'Periodo', 'Matemática', 'Comunicación', 'Atención', 'Indicadores']
    def mark(r, area):
        return (r['notas'].get(area) or {}).get('valor', '')
    values = [[r['nombre'], r['year'], r['grado'], r['seccion'], r['period'], mark(r, 'matematica'),
               mark(r, 'comunicacion'), r['nivel_atencion'], '; '.join(r['indicadores'])] for r in rows]
    buf = BytesIO()
    if fmt == 'xlsx':
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
        book = Workbook()
        sheet = book.active
        sheet.title = 'Seguimiento SIAGIE'
        sheet.append(headings)
        for row in values:
            # Fórmulas y vínculos procedentes de nombres quedan como texto literal.
            sheet.append(["'" + v if isinstance(v, str) and v.startswith(('=', '+', '-', '@')) else v for v in row])
        sheet.freeze_panes = 'A2'
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(color='FFFFFF', bold=True)
            cell.fill = PatternFill('solid', fgColor='164E63')
        for i, width in enumerate([36, 10, 9, 10, 12, 14, 16, 18, 65], 1):
            sheet.column_dimensions[get_column_letter(i)].width = width
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical='top')
        book.save(buf)
        mime = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    elif fmt == 'pdf':
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle
        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4), rightMargin=22, leftMargin=22, topMargin=28, bottomMargin=28)
        style = styles['BodyText']
        style.fontSize, style.leading = 8, 10
        data = [[Paragraph(escape(str(v)), style) for v in row] for row in [headings, *values]]
        table = LongTable(data, colWidths=[150, 40, 40, 48, 48, 65, 78, 75, 250], repeatRows=1, hAlign='LEFT')
        table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#d9eef3')),
                                   ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                                   ('GRID', (0, 0), (-1, -1), .3, colors.lightgrey),
                                   ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f8fa')])]))
        def footer(canvas, _):
            canvas.setFont('Helvetica', 8)
            canvas.drawString(22, 14, f'Uso institucional reservado - Página {doc.page}')
        doc.build([Paragraph('Detección de Deserción - SIAGIE', styles['Title']),
                   Paragraph('Indicadores pedagógicos de seguimiento. No son probabilidades de abandono.', style),
                   Spacer(1, 12), table], onFirstPage=footer, onLaterPages=footer)
        mime = 'application/pdf'
    else:
        raise ValueError('Formato de reporte inválido.')
    buf.seek(0)
    return buf, mime
