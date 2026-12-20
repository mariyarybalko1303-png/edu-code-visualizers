import csv
import io
from urllib.parse import urlencode

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .models import (
    AcademicGroup,
    GenerationJob,
    LessonRequirement,
    Room,
    ScheduleItem,
    Subject,
    Teacher,
    TeacherUnavailability,
)
from .permissions import get_role_label, get_user_role, is_dispatcher, is_teacher_user
from .tasks import dispatch_generation_job, invalidate_schedule_cache

DAYS_ORDER = [
    ("Monday", "Понеділок"),
    ("Tuesday", "Вівторок"),
    ("Wednesday", "Середа"),
    ("Thursday", "Четвер"),
    ("Friday", "П'ятниця"),
]

DAY_MAP = {
    'monday': 'Monday', 'понеділок': 'Monday',
    'tuesday': 'Tuesday', 'вівторок': 'Tuesday',
    'wednesday': 'Wednesday', 'середа': 'Wednesday',
    'thursday': 'Thursday', 'четвер': 'Thursday',
    'friday': 'Friday', "п'ятниця": 'Friday', 'пятниця': 'Friday',
}


def _parse_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_groups_from_string(raw_groups: str):
    """Перетворює рядок груп ('314-і, 315-і') у список об'єктів AcademicGroup."""
    names = [g.strip() for g in raw_groups.split(',') if g.strip()]
    result = []
    for name in names:
        grp, _ = AcademicGroup.objects.get_or_create(name=name)
        result.append(grp)
    return result


def _get_filtered_items(week: int, group_id=None, teacher_id=None, room_id=None):
    qs = (
        ScheduleItem.objects.filter(week=week)
        .select_related('teacher', 'subject', 'room')
        .prefetch_related('groups')
    )
    if group_id:
        qs = qs.filter(groups__id=group_id)
    if teacher_id:
        qs = qs.filter(teacher_id=teacher_id)
    if room_id:
        qs = qs.filter(room_id=room_id)
    return qs.distinct()


def _build_query_string(week, group_id=None, teacher_id=None, room_id=None, job_id=None):
    params = {'week': week}
    if group_id:
        params['group'] = group_id
    if teacher_id:
        params['teacher'] = teacher_id
    if room_id:
        params['room'] = room_id
    if job_id:
        params['job'] = job_id
    return urlencode(params)


def schedule_dashboard(request):
    current_week = _parse_int(request.GET.get('week'), 1)
    if current_week not in (1, 2):
        current_week = 1

    filter_group_id = _parse_int(request.GET.get('group'))
    filter_teacher_id = _parse_int(request.GET.get('teacher'))
    filter_room_id = _parse_int(request.GET.get('room'))
    active_job_id = _parse_int(request.GET.get('job'))

    user_is_dispatcher = is_dispatcher(request.user)
    user_is_teacher = is_teacher_user(request.user)
    teacher_profile = getattr(request.user, 'teacher_profile', None) if request.user.is_authenticated else None

    edit_unavail_id = _parse_int(request.GET.get('edit_unavail'))
    editing_unavail = None
    if edit_unavail_id and (user_is_dispatcher or user_is_teacher):
        qs_un = TeacherUnavailability.objects.filter(id=edit_unavail_id)
        if not user_is_dispatcher and teacher_profile:
            qs_un = qs_un.filter(teacher=teacher_profile)
        editing_unavail = qs_un.first()

    redirect_url = f"/?{_build_query_string(current_week, filter_group_id, filter_teacher_id, filter_room_id)}"

    if request.method == "POST":
        if not request.user.is_authenticated:
            return HttpResponseForbidden("Необхідно увійти в систему для внесення змін у розклад.")

        action = request.POST.get("action", "")

        # Дії, дозволені викладачам (лише для себе) та диспетчерам (для будь-кого)
        if action in ("save_unavailability", "delete_unavailability"):
            if not (user_is_dispatcher or (user_is_teacher and teacher_profile)):
                return HttpResponseForbidden("Недостатньо прав для зміни зайнятості викладачів.")

            if action == "save_unavailability":
                unavail_id = _parse_int(request.POST.get("unavail_id"))
                teacher_id = _parse_int(request.POST.get("teacher_id"))
                if not user_is_dispatcher:
                    teacher_id = teacher_profile.id
                day = request.POST.get("day")
                period = _parse_int(request.POST.get("period"), 0)

                if not teacher_id or day not in dict(DAYS_ORDER):
                    messages.error(request, "Некоректні дані зайнятості викладача.")
                    return redirect(redirect_url)

                if unavail_id:
                    un = TeacherUnavailability.objects.filter(id=unavail_id).first()
                    if un and (user_is_dispatcher or un.teacher_id == teacher_profile.id):
                        un.teacher_id = teacher_id
                        un.day = day
                        un.period = period
                        try:
                            un.save()
                            messages.success(request, f"Зайнятість викладача {un.teacher.name} оновлено!")
                        except IntegrityError:
                            messages.error(request, "Таке обмеження зайнятості вже існує!")
                else:
                    _, created = TeacherUnavailability.objects.get_or_create(
                        teacher_id=teacher_id,
                        day=day,
                        period=period,
                    )
                    if created:
                        messages.success(request, "Зайнятість викладача зафіксовано!")
                    else:
                        messages.warning(request, "Таке обмеження вже було додано раніше.")
                return redirect(redirect_url)

            if action == "delete_unavailability":
                unavail_id = _parse_int(request.POST.get("unavail_id"))
                if unavail_id:
                    un = TeacherUnavailability.objects.filter(id=unavail_id).first()
                    if un:
                        if not user_is_dispatcher and un.teacher_id != teacher_profile.id:
                            return HttpResponseForbidden("Ви можете видаляти лише власні обмеження.")
                        t_name = un.teacher.name
                        un.delete()
                        messages.success(request, f"Обмеження для {t_name} видалено!")
                return redirect(redirect_url)

        # Усі інші мутації — виключно для диспетчера / адміністратора
        if not user_is_dispatcher:
            return HttpResponseForbidden("Тільки диспетчер або адміністратор може змінювати розклад і довідники.")

        if action == "add_teacher":
            name = request.POST.get("name", "").strip()
            department = request.POST.get("department", "ІПЗ / КН").strip() or "ІПЗ / КН"
            if name:
                _, created = Teacher.objects.get_or_create(name=name, defaults={'department': department})
                if created:
                    messages.success(request, f"Викладача «{name}» додано!")
                else:
                    messages.warning(request, f"Викладач «{name}» вже існує.")
            return redirect(redirect_url)

        elif action == "add_subject":
            title = request.POST.get("title", "").strip()
            if title:
                _, created = Subject.objects.get_or_create(title=title)
                if created:
                    messages.success(request, f"Дисципліну «{title}» додано!")
                else:
                    messages.warning(request, f"Дисципліна «{title}» вже існує.")
            return redirect(redirect_url)

        elif action == "add_room":
            number = request.POST.get("number", "").strip()
            capacity = _parse_int(request.POST.get("capacity"), 30)
            if number:
                room, created = Room.objects.get_or_create(number=number, defaults={'capacity': max(1, capacity)})
                if not created and capacity:
                    room.capacity = max(1, capacity)
                    room.save(update_fields=['capacity'])
                messages.success(request, f"Аудиторію {number} ({room.capacity} місць) збережено!")
            return redirect(redirect_url)

        elif action == "add_group":
            name = request.POST.get("group_name", "").strip()
            faculty = request.POST.get("faculty", "").strip()
            student_count = _parse_int(request.POST.get("student_count"), 25)
            if name:
                grp, created = AcademicGroup.objects.get_or_create(
                    name=name,
                    defaults={'faculty': faculty, 'student_count': max(1, student_count)},
                )
                if not created:
                    grp.faculty = faculty or grp.faculty
                    grp.student_count = max(1, student_count)
                    grp.save()
                messages.success(request, f"Групу «{grp.name}» ({grp.student_count} студ.) збережено!")
            return redirect(redirect_url)

        elif action == "manual_assign":
            day = request.POST.get("day")
            period = _parse_int(request.POST.get("period"))
            teacher_id = _parse_int(request.POST.get("teacher_id"))
            subject_id = _parse_int(request.POST.get("subject_id"))
            room_id = _parse_int(request.POST.get("room_id"))
            selected_group_ids = [
                gid for gid in (_parse_int(v) for v in request.POST.getlist("group_ids")) if gid
            ]
            raw_groups = request.POST.get("groups_text", "").strip()
            is_stream = bool(request.POST.get("is_stream"))

            if not period or day not in dict(DAYS_ORDER) or not teacher_id or not subject_id:
                messages.error(request, "Заповніть усі обов'язкові поля для призначення пари.")
                return redirect(redirect_url)

            if day == "Monday" and period > 7:
                messages.error(request, "У понеділок не може бути 8-ї пари!")
                return redirect(redirect_url)
            if period < 1 or period > 8:
                messages.error(request, "Номер пари має бути від 1 до 8!")
                return redirect(redirect_url)

            teacher = get_object_or_404(Teacher, id=teacher_id)
            subject = get_object_or_404(Subject, id=subject_id)
            room = get_object_or_404(Room, id=room_id) if room_id else None

            groups = list(AcademicGroup.objects.filter(id__in=selected_group_ids))
            if raw_groups:
                for g in _parse_groups_from_string(raw_groups):
                    if g.id not in {x.id for x in groups}:
                        groups.append(g)

            if not groups:
                messages.error(request, "Оберіть або введіть хоча б одну академічну групу!")
                return redirect(redirect_url)

            # Перевірка недоступності викладача
            if TeacherUnavailability.objects.filter(teacher=teacher, day=day, period__in=[0, period]).exists():
                messages.error(request, f"Обмеження: викладач {teacher.name} недоступний у цей час!")
                return redirect(redirect_url)

            # Перевірка колізій: викладач, аудиторія, КОЖНА з груп (паралельні пари для інших груп дозволені!)
            if ScheduleItem.objects.filter(week=current_week, day=day, period=period, teacher=teacher).exists():
                messages.error(request, f"Колізія: {teacher.name} вже має пару в цей час!")
                return redirect(redirect_url)

            if room and ScheduleItem.objects.filter(week=current_week, day=day, period=period, room=room).exists():
                messages.error(request, f"Колізія: аудиторія {room.number} уже зайнята на цій парі!")
                return redirect(redirect_url)

            busy_groups = list(
                AcademicGroup.objects.filter(
                    id__in=[g.id for g in groups],
                    schedule_items__week=current_week,
                    schedule_items__day=day,
                    schedule_items__period=period,
                ).distinct()
            )
            if busy_groups:
                names = ", ".join(g.name for g in busy_groups)
                messages.error(request, f"Колізія: група(и) {names} уже мають пару в цей час!")
                return redirect(redirect_url)

            total_students = sum(g.student_count for g in groups)
            if room and total_students > room.capacity:
                messages.error(
                    request,
                    f"Аудиторія {room.number} замала ({room.capacity} місць, потрібно {total_students})!",
                )
                return redirect(redirect_url)

            with transaction.atomic():
                item = ScheduleItem.objects.create(
                    week=current_week,
                    day=day,
                    period=period,
                    teacher=teacher,
                    subject=subject,
                    room=room,
                    is_stream=is_stream or len(groups) > 1,
                )
                item.groups.set(groups)

            invalidate_schedule_cache(current_week)
            messages.success(request, f"Пару «{subject.title}» призначено в розклад!")
            return redirect(redirect_url)

        elif action == "delete_lesson":
            item_id = _parse_int(request.POST.get("item_id"))
            if item_id:
                item = ScheduleItem.objects.filter(id=item_id, week=current_week).first()
                if item:
                    subj_title = item.subject.title
                    item.delete()
                    invalidate_schedule_cache(current_week)
                    messages.success(request, f"Пару «{subj_title}» видалено з розкладу!")
            return redirect(redirect_url)

        elif action == "add_requirement":
            teacher_id = _parse_int(request.POST.get("teacher_id"))
            subject_id = _parse_int(request.POST.get("subject_id"))
            selected_group_ids = [
                gid for gid in (_parse_int(v) for v in request.POST.getlist("group_ids")) if gid
            ]
            raw_groups = request.POST.get("groups_text", "").strip()
            is_stream = bool(request.POST.get("is_stream"))
            hours = _parse_int(request.POST.get("hours"), 1)

            groups = list(AcademicGroup.objects.filter(id__in=selected_group_ids))
            if raw_groups:
                for g in _parse_groups_from_string(raw_groups):
                    if g.id not in {x.id for x in groups}:
                        groups.append(g)

            if not teacher_id or not subject_id or not groups:
                messages.error(request, "Оберіть викладача, дисципліну та хоча б одну групу!")
                return redirect(redirect_url)

            with transaction.atomic():
                req = LessonRequirement.objects.create(
                    week=current_week,
                    teacher_id=teacher_id,
                    subject_id=subject_id,
                    is_stream=is_stream or len(groups) > 1,
                    hours_per_week=max(1, min(10, hours)),
                )
                req.groups.set(groups)
            messages.success(request, "Вимогу до навантаження додано!")
            return redirect(redirect_url)

        elif action == "delete_requirement":
            req_id = _parse_int(request.POST.get("req_id"))
            if req_id:
                LessonRequirement.objects.filter(id=req_id, week=current_week).delete()
                messages.success(request, "Вимогу навантаження видалено.")
            return redirect(redirect_url)

        elif action == "auto_generate":
            if not Room.objects.exists():
                messages.error(request, "Додайте хоча б одну аудиторію!")
                return redirect(redirect_url)
            if not LessonRequirement.objects.filter(week=current_week).exists():
                messages.error(request, "Немає вимог навантаження для цього тижня!")
                return redirect(redirect_url)

            job = GenerationJob.objects.create(
                week=current_week,
                status=GenerationJob.STATUS_PENDING,
                created_by=request.user,
            )
            mode = dispatch_generation_job(job.id)
            if mode == 'sync':
                job.refresh_from_db()
                if job.status == GenerationJob.STATUS_SUCCESS:
                    messages.success(request, job.message)
                else:
                    messages.error(request, job.message)
                return redirect(redirect_url)

            messages.info(request, f"Запущено фонову генерацію розкладу (задача #{job.id})...")
            qs = _build_query_string(current_week, filter_group_id, filter_teacher_id, filter_room_id, job_id=job.id)
            return redirect(f"/?{qs}")

    # Побудова багатогрупової сітки: у кожній комірці — СПИСОК паралельних пар!
    items = _get_filtered_items(current_week, filter_group_id, filter_teacher_id, filter_room_id)
    grid = {p: {d_key: [] for d_key, _ in DAYS_ORDER} for p in range(1, 9)}
    for it in items:
        if 1 <= it.period <= 8 and it.day in grid[it.period]:
            grid[it.period][it.day].append(it)

    active_job = GenerationJob.objects.filter(id=active_job_id).first() if active_job_id else None
    latest_job = GenerationJob.objects.filter(week=current_week).first()

    unavail_qs = TeacherUnavailability.objects.select_related('teacher').all()
    if not user_is_dispatcher and teacher_profile:
        unavail_qs = unavail_qs.filter(teacher=teacher_profile)

    context = {
        'current_week': current_week,
        'editing_unavail': editing_unavail,
        'user_role': get_user_role(request.user),
        'user_role_label': get_role_label(request.user),
        'is_dispatcher': user_is_dispatcher,
        'is_teacher_user': user_is_teacher,
        'teacher_profile': teacher_profile,
        'teachers': Teacher.objects.all(),
        'subjects': Subject.objects.all(),
        'rooms': Room.objects.all(),
        'groups': AcademicGroup.objects.all(),
        'filter_group_id': filter_group_id,
        'filter_teacher_id': filter_teacher_id,
        'filter_room_id': filter_room_id,
        'unavailabilities': unavail_qs,
        'requirements': LessonRequirement.objects.filter(week=current_week)
        .select_related('teacher', 'subject')
        .prefetch_related('groups'),
        'days_order': DAYS_ORDER,
        'periods': range(1, 9),
        'grid': grid,
        'active_job': active_job,
        'latest_job': latest_job,
        'export_query': _build_query_string(current_week, filter_group_id, filter_teacher_id, filter_room_id),
    }
    return render(request, "schedule.html", context)


def export_schedule_excel(request):
    current_week = _parse_int(request.GET.get('week'), 1)
    if current_week not in (1, 2):
        current_week = 1
    filter_group_id = _parse_int(request.GET.get('group'))
    filter_teacher_id = _parse_int(request.GET.get('teacher'))
    filter_room_id = _parse_int(request.GET.get('room'))

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"{current_week} тиждень"

    title_font = Font(name="Segoe UI", size=14, bold=True, color="FFFFFF")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    cell_font = Font(name="Segoe UI", size=10)
    bold_cell_font = Font(name="Segoe UI", size=10, bold=True)

    header_fill_color = "DC2626" if current_week == 1 else "16A34A"
    header_fill = PatternFill(start_color=header_fill_color, end_color=header_fill_color, fill_type="solid")
    gray_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    card_fill = PatternFill(start_color="F0F9FF", end_color="F0F9FF", fill_type="solid")
    stream_fill = PatternFill(start_color="FEFCE8", end_color="FEFCE8", fill_type="solid")

    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1'),
    )

    ws.merge_cells('A1:F1')
    top_cell = ws['A1']
    top_cell.value = f"Розклад занять — {current_week} тиждень"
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

    items = _get_filtered_items(current_week, filter_group_id, filter_teacher_id, filter_room_id)
    grid = {p: {d_key: [] for d_key, _ in DAYS_ORDER} for p in range(1, 9)}
    for it in items:
        if 1 <= it.period <= 8 and it.day in grid[it.period]:
            grid[it.period][it.day].append(it)

    days_keys = [d_key for d_key, _ in DAYS_ORDER]

    for p in range(1, 9):
        row_idx = p + 2
        max_items_in_row = max((len(grid[p][d]) for d in days_keys), default=1)
        ws.row_dimensions[row_idx].height = max(65, 58 * max_items_in_row)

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
                continue

            slot_items = grid[p][d]
            if not slot_items:
                cell.value = ""
                continue

            blocks = []
            has_stream = False
            for item in slot_items:
                room_str = f" [ауд. {item.room.number}]" if item.room else ""
                grp_names = item.groups_display()
                if item.is_stream:
                    has_stream = True
                    group_line = f"★ ПОТІК: {grp_names}"
                else:
                    group_line = f"Група: {grp_names}" if grp_names else ""
                parts = [item.subject.title, f"{item.teacher.name}{room_str}"]
                if group_line:
                    parts.append(group_line)
                blocks.append("\n".join(parts))

            cell.value = "\n────────\n".join(blocks)
            cell.fill = stream_fill if has_stream else card_fill
            cell.font = cell_font

    ws.column_dimensions['A'].width = 14
    for c in ['B', 'C', 'D', 'E', 'F']:
        ws.column_dimensions[c].width = 36

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="schedule_week_{current_week}.xlsx"'
    wb.save(response)
    return response


@login_required
def import_schedule_view(request):
    if not is_dispatcher(request.user):
        return HttpResponseForbidden("Імпорт розкладу доступний лише диспетчеру або адміністратору.")

    if request.method == "POST":
        file = request.FILES.get("schedule_file")
        if not file:
            messages.error(request, "Оберіть файл для завантаження!")
            return redirect("import_schedule")

        filename = file.name.lower()
        rows_to_process = []

        try:
            if filename.endswith(".xlsx"):
                wb = openpyxl.load_workbook(file)
                sheet = wb.active
                for row in sheet.iter_rows(min_row=2, values_only=True):
                    if any(row):
                        rows_to_process.append([str(c).strip() if c is not None else "" for c in row[:7]])

            elif filename.endswith(".csv"):
                decoded_file = file.read().decode('utf-8-sig')
                io_string = io.StringIO(decoded_file)
                reader = csv.reader(io_string, delimiter=';' if ';' in decoded_file[:200] else ',')
                next(reader, None)
                for row in reader:
                    if any(row):
                        rows_to_process.append([c.strip() for c in row[:7]])
            else:
                messages.error(request, "Формат не підтримується! Завантажте .xlsx або .csv")
                return redirect("import_schedule")

            imported_count = 0
            skipped_collisions = 0
            touched_weeks = set()

            with transaction.atomic():
                for r in rows_to_process:
                    if len(r) < 5:
                        continue
                    week_val = _parse_int(r[0])
                    day = DAY_MAP.get(r[1].lower())
                    period = _parse_int(r[2])
                    subj_title = r[3]
                    teacher_name = r[4]
                    raw_groups = r[5] if len(r) > 5 and r[5] else ""
                    room_num = r[6] if len(r) > 6 and r[6] else None

                    if week_val not in (1, 2) or not day or not period or not subj_title or not teacher_name:
                        continue
                    if period < 1 or period > 8 or (day == "Monday" and period > 7):
                        continue

                    teacher, _ = Teacher.objects.get_or_create(name=teacher_name)
                    subject, _ = Subject.objects.get_or_create(title=subj_title)
                    room = Room.objects.get_or_create(number=room_num)[0] if room_num else None
                    groups = _parse_groups_from_string(raw_groups)

                    # Перевірка колізій без перезапису чужих паралельних пар!
                    has_teacher_conflict = ScheduleItem.objects.filter(
                        week=week_val, day=day, period=period, teacher=teacher
                    ).exists()
                    has_room_conflict = bool(
                        room and ScheduleItem.objects.filter(
                            week=week_val, day=day, period=period, room=room
                        ).exists()
                    )
                    has_group_conflict = bool(
                        groups and AcademicGroup.objects.filter(
                            id__in=[g.id for g in groups],
                            schedule_items__week=week_val,
                            schedule_items__day=day,
                            schedule_items__period=period,
                        ).exists()
                    )

                    if has_teacher_conflict or has_room_conflict or has_group_conflict:
                        skipped_collisions += 1
                        continue

                    item = ScheduleItem.objects.create(
                        week=week_val,
                        day=day,
                        period=period,
                        teacher=teacher,
                        subject=subject,
                        room=room,
                        is_stream=len(groups) > 1,
                    )
                    if groups:
                        item.groups.set(groups)
                    imported_count += 1
                    touched_weeks.add(week_val)

            for w in touched_weeks:
                invalidate_schedule_cache(w)

            if imported_count > 0:
                messages.success(request, f"Успішно імпортовано {imported_count} пар!")
            if skipped_collisions > 0:
                messages.warning(
                    request,
                    f"Пропущено {skipped_collisions} рядків через колізії (викладач, аудиторія або група вже зайняті).",
                )
            if imported_count == 0 and skipped_collisions == 0:
                messages.warning(request, "У файлі не знайдено коректних рядків для імпорту.")
        except Exception as e:
            messages.error(request, f"Помилка імпорту: {str(e)}")

        return redirect("import_schedule")

    return render(request, "import.html", {
        'user_role_label': get_role_label(request.user),
        'is_dispatcher': True,
    })


def api_schedule_json(request):
    """Публічний read-only REST JSON ендпоінт із кешуванням (для SPA, ботів, інтеграцій)."""
    week = _parse_int(request.GET.get('week'), 1)
    if week not in (1, 2):
        week = 1
    group_id = _parse_int(request.GET.get('group'))
    teacher_id = _parse_int(request.GET.get('teacher'))
    room_id = _parse_int(request.GET.get('room'))

    cache_ver = cache.get(f"schedule_cache_ver_w{week}", 1)
    cache_key = f"api_sched_v{cache_ver}_w{week}_g{group_id}_t{teacher_id}_r{room_id}"
    payload = cache.get(cache_key)

    if payload is None:
        items = _get_filtered_items(week, group_id, teacher_id, room_id)
        payload = {
            'week': week,
            'count': len(items),
            'items': [
                {
                    'id': it.id,
                    'week': it.week,
                    'day': it.day,
                    'period': it.period,
                    'subject': it.subject.title,
                    'teacher': it.teacher.name,
                    'room': it.room.number if it.room else None,
                    'groups': [g.name for g in it.groups.all()],
                    'is_stream': it.is_stream,
                }
                for it in items
            ],
        }
        cache.set(cache_key, payload, timeout=300)

    return JsonResponse(payload, json_dumps_params={'ensure_ascii': False})


@login_required
def api_job_status(request, job_id: int):
    """Повертає статус фонової генерації CSP-розкладу."""
    if not is_dispatcher(request.user):
        return HttpResponseForbidden("Доступ заборонено.")
    job = get_object_or_404(GenerationJob, id=job_id)
    return JsonResponse({
        'id': job.id,
        'week': job.week,
        'status': job.status,
        'status_label': job.get_status_display(),
        'message': job.message,
        'lessons_placed': job.lessons_placed,
        'duration_ms': job.duration_ms,
    }, json_dumps_params={'ensure_ascii': False})
