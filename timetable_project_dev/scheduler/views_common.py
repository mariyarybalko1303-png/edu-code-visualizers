"""
Спільні утиліти, маршрутизатор кабінетів за ролями та експорт розкладу в Excel.
"""
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from django.http import HttpResponse
from django.shortcuts import redirect

from .models import ScheduleItem
from .permissions import get_role_home_url

DAYS_ORDER = [
    ("Monday", "Понеділок"),
    ("Tuesday", "Вівторок"),
    ("Wednesday", "Середа"),
    ("Thursday", "Четвер"),
    ("Friday", "П'ятниця"),
]

DAY_SORT_MAP = {
    "Monday": 1,
    "Tuesday": 2,
    "Wednesday": 3,
    "Thursday": 4,
    "Friday": 5,
}


def build_week_grid(items):
    """Формує сітку grid[period][day] = [ScheduleItem, ...]."""
    grid = {p: {d[0]: [] for d in DAYS_ORDER} for p in range(1, 9)}
    for it in items:
        if it.period in grid and it.day in grid[it.period]:
            grid[it.period][it.day].append(it)
    return grid


def role_portal_redirect(request):
    """Після входу автоматично перенаправляє у кабінет відповідно до ролі користувача."""
    return redirect(get_role_home_url(request.user))


def _render_excel_workbook(title_text: str, sheet_title: str, items, week: int) -> HttpResponse:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet_title[:31]

    title_font = Font(name="Segoe UI", size=14, bold=True, color="FFFFFF")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    cell_font = Font(name="Segoe UI", size=10)
    bold_cell_font = Font(name="Segoe UI", size=11, bold=True)

    header_color = "DC2626" if week == 1 else "16A34A"
    header_fill = PatternFill(start_color=header_color, end_color=header_color, fill_type="solid")
    gray_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1'),
    )

    ws.merge_cells('A1:F1')
    top_cell = ws['A1']
    top_cell.value = title_text
    top_cell.font = title_font
    top_cell.fill = header_fill
    top_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    headers = ["Пара", "Понеділок", "Вівторок", "Середа", "Четвер", "П'ятниця"]
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=2, column=col_idx, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[2].height = 28

    grid = build_week_grid(items)
    days_keys = [d[0] for d in DAYS_ORDER]

    for p in range(1, 9):
        row_idx = p + 2
        ws.row_dimensions[row_idx].height = 85
        num_cell = ws.cell(row=row_idx, column=1, value=f"{p} пара")
        num_cell.font = bold_cell_font
        num_cell.fill = gray_fill
        num_cell.alignment = Alignment(horizontal="center", vertical="center")
        num_cell.border = thin_border

        for col_idx, d in enumerate(days_keys, start=2):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            if d == "Monday" and p == 8:
                cell.value = "—"
                cell.fill = gray_fill
                cell.font = cell_font
            else:
                lessons_in_slot = grid[p].get(d, [])
                if lessons_in_slot:
                    lines = []
                    for item in lessons_in_slot:
                        room_str = f" (ауд. {item.room.number})" if item.room else ""
                        stream_prefix = "★ [ПОТІК] " if item.is_stream else ""
                        elective_prefix = "ВК " if item.subject.is_elective else ""
                        lines.append(
                            f"{stream_prefix}{elective_prefix}{item.subject.title}\n"
                            f"Викладач: {item.teacher.name}{room_str}\n"
                            f"гр. {item.groups or 'ВК'}"
                        )
                    cell.value = "\n---\n".join(lines)
                    cell.font = cell_font
                else:
                    cell.value = ""

    ws.column_dimensions['A'].width = 15
    for c in ['B', 'C', 'D', 'E', 'F']:
        ws.column_dimensions[c].width = 40

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    wb.save(response)
    return response


def export_schedule_excel(request):
    current_week = int(request.GET.get('week', 1))
    items = ScheduleItem.objects.filter(week=current_week).select_related('teacher', 'subject', 'room')
    response = _render_excel_workbook(
        title_text=f"Розклад занять — {current_week} тиждень",
        sheet_title=f"{current_week} тиждень",
        items=items,
        week=current_week,
    )
    response['Content-Disposition'] = f'attachment; filename="schedule_week_{current_week}.xlsx"'
    return response


def export_group_schedule_excel(request):
    group_name = request.GET.get('group', '').strip()
    current_week = int(request.GET.get('week', 1))
    all_items = ScheduleItem.objects.filter(week=current_week).select_related('teacher', 'subject', 'room')
    filtered = []
    for it in all_items:
        groups_list = [g.strip().lower() for g in it.groups.split(',')]
        if any(group_name.lower() in gl for gl in groups_list) or not it.groups:
            filtered.append(it)
    response = _render_excel_workbook(
        title_text=f"Розклад для групи {group_name} — {current_week} тиждень",
        sheet_title=f"Група {group_name}",
        items=filtered,
        week=current_week,
    )
    response['Content-Disposition'] = f'attachment; filename="schedule_group_{group_name}_week_{current_week}.xlsx"'
    return response
