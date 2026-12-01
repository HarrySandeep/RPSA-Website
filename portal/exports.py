"""Excel export of applicants (Main Approver only)."""
import io
from collections import Counter

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .models import Application

HEADERS = [
    ('Sr No', 6), ('Username', 16), ('Name (English)', 24), ('नाम (हिन्दी)', 24),
    ('Designation (English)', 26), ('पद (हिन्दी)', 26), ('Address (English)', 36), ('पता (हिन्दी)', 36),
    ('State', 14), ('District (English)', 20), ('जिला (हिन्दी)', 18), ('Tehsil (English)', 20), ('तहसील (हिन्दी)', 18),
    ('PIN code', 10), ('Mobile', 14), ('Status', 12), ('Card No', 11), ('Card Issue Date', 14),
    ('Rejection reason', 28), ('Niyukti Patra', 14), ('Niyukti Patra Ref No', 26), ('Police officer (copy to)', 18),
    ('Registered on', 18),
]
THIN = Side(style='thin', color='D0D5E0')


def _text(ws, row, col, value):
    """Write as plain text. Never as a formula, even if the user typed '=...' in a form."""
    cell = ws.cell(row=row, column=col, value=value if value is not None else '')
    cell.data_type = 's'
    return cell


def build_applications_xlsx(applications):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Applicants'
    head_fill, head_font = PatternFill('solid', fgColor='16294A'), Font(bold=True, color='FFFFFF')
    for c, (title, width) in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=c, value=title)
        cell.fill, cell.font = head_fill, head_font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        ws.column_dimensions[get_column_letter(c)].width = width
    ws.row_dimensions[1].height = 32
    status_fill = {'APPROVED': 'D6F3DF', 'PENDING': 'FFF1CC', 'REJECTED': 'FBD9D6'}
    police = dict(Application.POLICE_CHOICES)
    n = 0
    status_count, district_count = Counter(), Counter()
    for n, a in enumerate(applications, 1):
        r = n + 1
        status_count[a.status] += 1
        district_count[a.district] += 1
        row = [n, a.user.username, a.name_en, a.name_hi, a.designation_en, a.designation_hi, a.address_en,
               a.address_hi, a.state, a.district, a.district_hi, a.tehsil, a.tehsil_hi, a.pincode, a.mobile,
               a.get_status_display(), a.card_no_display if a.card_number else '', None, a.reject_reason,
               'Issued' if a.letter_issued else 'Not issued', a.letter_ref if a.letter_issued else '',
               police.get(a.letter_police, '') if a.letter_issued else '', None]
        for c, value in enumerate(row, 1):
            if c == 1:
                ws.cell(row=r, column=c, value=value)
            elif c == 18:
                cell = ws.cell(row=r, column=c, value=a.issue_date)
                cell.number_format = 'DD/MM/YYYY'
            elif c == 23:
                cell = ws.cell(row=r, column=c, value=timezone.localtime(a.created_at).replace(tzinfo=None))
                cell.number_format = 'DD/MM/YYYY HH:MM'
            else:
                _text(ws, r, c, value)
            ws.cell(row=r, column=c).alignment = Alignment(vertical='top', wrap_text=c in (7, 8, 19))
            ws.cell(row=r, column=c).border = Border(bottom=THIN)
        ws.cell(row=r, column=16).fill = PatternFill('solid', fgColor=status_fill.get(a.status, 'FFFFFF'))
    ws.freeze_panes = 'D2'
    if n:
        ws.auto_filter.ref = f'A1:{get_column_letter(len(HEADERS))}{n + 1}'

    s = wb.create_sheet('Summary')
    s['A1'], s['A1'].font = 'RPSA – Applications summary', Font(bold=True, size=14, color='16294A')
    s['A2'] = f'Generated: {timezone.localtime():%d/%m/%Y %H:%M}'
    s['A4'], s['B4'] = 'Total applications', n
    for i, (key, label) in enumerate(Application.STATUS_CHOICES):
        s.cell(row=5 + i, column=1, value=label); s.cell(row=5 + i, column=2, value=status_count.get(key, 0))
    start = 10
    for col, title in ((1, 'District'), (2, 'Applications')):
        c = s.cell(row=start, column=col, value=title); c.fill, c.font = head_fill, head_font
    for i, (dist, cnt) in enumerate(sorted(district_count.items()), 1):
        _text(s, start + i, 1, dist); s.cell(row=start + i, column=2, value=cnt)
    s.column_dimensions['A'].width = 28; s.column_dimensions['B'].width = 14
    for r in range(4, 8):
        s.cell(row=r, column=1).font = Font(bold=True)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
