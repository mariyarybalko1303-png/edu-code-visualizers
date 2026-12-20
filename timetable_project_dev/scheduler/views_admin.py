"""
Окремий модуль функціоналу АДМІНІСТРАТОРА / ДИСПЕТЧЕРА:
  - Головна панель керування розкладом + SWI-Prolog CLP(FD) генератор
  - Довідники (викладачі, дисципліни, аудиторії, студенти)
  - Каталоги вибіркових компонентів (Бакалаври, Магістри, Аспіранти)
  - Імпорт розкладу з Excel (.xlsx / .xls)
"""
import os
import re

import openpyxl
import xlrd
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from .models import (
    LessonRequirement,
    Room,
    ScheduleItem,
    Student,
    Subject,
    Teacher,
    TeacherUnavailability,
)
from .permissions import admin_required, get_role_label, teacher_or_admin_required
from .solver import TimetableCSPSolver, get_swipl_version
from .views_common import DAYS_ORDER, build_week_grid


def normalize_subject_title(title):
    if not title:
        return ""
    t = str(title).strip()
    m = re.search(r'=HYPERLINK\([^,]+,\s*"([^"]+)"\)', t, re.IGNORECASE)
    if m:
        t = m.group(1).strip()
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+([.,])', r'\1', t)
    return t


def detect_faculty_and_specialty(filename):
    base = os.path.splitext(filename)[0]
    spec = "Аспірантура"
    m = re.search(r'\b(01[1-7]|12[1-6]|035|051|073|231)\b', base)
    if m:
        spec = m.group(1)
    elif 'спеціал' in base.lower():
        spec = "Спеціальна освіта"
    return "Аспірантура", spec


def guess_course_and_level(filename, group_name):
    fn = str(filename).lower()
    g = str(group_name).strip().lower()
    if '1 курс' in fn or '1' in fn or '1' in g:
        return 1, 'postgraduate'
    if '2 курс' in fn or '2' in fn or '2' in g:
        return 2, 'postgraduate'
    if '3 курс' in fn or '3' in fn or '3' in g:
        return 3, 'postgraduate'
    return 1, 'postgraduate'


@admin_required
def schedule_dashboard(request):
    current_week = int(request.GET.get('week', 1))
    selected_group_filter = request.GET.get('filter_group', '').strip()
    if selected_group_filter:
        request.session['saved_group_filter'] = selected_group_filter
    elif 'saved_group_filter' in request.session:
        selected_group_filter = request.session['saved_group_filter']

    if 'filter_group' in request.GET and not request.GET.get('filter_group'):
        if 'saved_group_filter' in request.session:
            del request.session['saved_group_filter']
        selected_group_filter = ''

    edit_item_id = request.GET.get('edit_item')
    editing_item = ScheduleItem.objects.filter(id=edit_item_id, week=current_week).first() if edit_item_id else None
    edit_unavail_id = request.GET.get('edit_unavail')
    editing_unavail = TeacherUnavailability.objects.filter(id=edit_unavail_id).first() if edit_unavail_id else None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_teacher":
            name = request.POST.get("name", "").strip()
            if name:
                Teacher.objects.get_or_create(name=name)
                messages.success(request, f"Викладача «{name}» додано!")
            return redirect(f"/portal/admin/?week={current_week}")

        elif action == "add_subject":
            title = request.POST.get("title", "").strip()
            if title:
                Subject.objects.get_or_create(title=title, defaults={'is_elective': False, 'level': 'bachelor'})
                messages.success(request, f"Дисципліну «{title}» додано!")
            return redirect(f"/portal/admin/?week={current_week}")

        elif action == "add_room":
            number = request.POST.get("number", "").strip()
            if number:
                Room.objects.get_or_create(number=number)
                messages.success(request, f"Аудиторію {number} додано!")
            return redirect(f"/portal/admin/?week={current_week}")

        elif action == "delete_lesson":
            item_id = request.POST.get("item_id")
            if item_id:
                ScheduleItem.objects.filter(id=item_id, week=current_week).delete()
                messages.success(request, "Пару успішно видалено з розкладу!")
            return redirect(f"/portal/admin/?week={current_week}")

        elif action == "save_unavailability":
            teacher_id = request.POST.get("teacher_id")
            day = request.POST.get("day")
            period = int(request.POST.get("period", 0))
            TeacherUnavailability.objects.create(teacher_id=teacher_id, day=day, period=period)
            messages.success(request, "Зайнятість викладача зафіксовано!")
            return redirect(f"/portal/admin/?week={current_week}")

        elif action == "add_requirement":
            teacher_id = request.POST.get("teacher_id")
            subject_id = request.POST.get("subject_id")
            groups = request.POST.get("groups", "").strip()
            is_stream = bool(request.POST.get("is_stream"))
            hours = int(request.POST.get("hours", 1))
            LessonRequirement.objects.create(
                week=current_week,
                teacher_id=teacher_id,
                subject_id=subject_id,
                groups=groups,
                is_stream=is_stream,
                hours_per_week=hours,
            )
            messages.success(request, "Вимогу до навантаження додано!")
            return redirect(f"/portal/admin/?week={current_week}")

        elif action == "delete_requirement":
            req_id = request.POST.get("req_id")
            if req_id:
                LessonRequirement.objects.filter(id=req_id, week=current_week).delete()
                messages.success(request, "Вимогу навантаження видалено!")
            return redirect(f"/portal/admin/?week={current_week}")

        elif action in ["manual_assign", "edit_lesson"]:
            item_id = request.POST.get("item_id")
            day = request.POST.get("day")
            period = int(request.POST.get("period"))
            teacher_id = request.POST.get("teacher_id")
            subject_id = request.POST.get("subject_id")
            room_id = request.POST.get("room_id")
            groups = request.POST.get("groups", "").strip()
            is_stream = bool(request.POST.get("is_stream"))

            teacher = Teacher.objects.get(id=teacher_id)
            subject = Subject.objects.get(id=subject_id)
            room = Room.objects.get(id=room_id) if room_id else None

            if item_id:
                item = ScheduleItem.objects.filter(id=item_id, week=current_week).first()
                if item:
                    item.day = day
                    item.period = period
                    item.teacher = teacher
                    item.subject = subject
                    item.room = room
                    item.groups = groups
                    item.is_stream = is_stream
                    item.save()
                    messages.success(request, "Пару успішно оновлено!")
            else:
                if room:
                    existing = ScheduleItem.objects.filter(
                        week=current_week, day=day, period=period, room=room
                    ).first()
                    if existing:
                        existing.teacher = teacher
                        existing.subject = subject
                        existing.groups = groups
                        existing.is_stream = is_stream
                        existing.save()
                        messages.success(request, "Пару оновлено в цій аудиторії!")
                    else:
                        ScheduleItem.objects.create(
                            week=current_week, day=day, period=period,
                            teacher=teacher, subject=subject, room=room,
                            groups=groups, is_stream=is_stream,
                        )
                        messages.success(request, "Пару успішно додано в розклад!")
                else:
                    ScheduleItem.objects.create(
                        week=current_week, day=day, period=period,
                        teacher=teacher, subject=subject, room=None,
                        groups=groups, is_stream=is_stream,
                    )
                    messages.success(request, "Пару успішно додано в розклад!")
            return redirect(f"/portal/admin/?week={current_week}")

        elif action == "auto_generate":
            rooms = list(Room.objects.all())
            requirements = list(
                LessonRequirement.objects.filter(week=current_week)
                .select_related('teacher', 'subject')
                .prefetch_related('subject__students')
            )
            unavailabilities = list(TeacherUnavailability.objects.all())
            students = list(Student.objects.all())
            solver = TimetableCSPSolver(
                week=current_week,
                teachers=Teacher.objects.all(),
                subjects=Subject.objects.all(),
                rooms=rooms,
                requirements=requirements,
                unavailabilities=unavailabilities,
                students=students,
            )
            solution = solver.solve()
            if solution is None:
                messages.error(request, solver.last_error or "Неможливо розставити пари без колізій!")
            else:
                with transaction.atomic():
                    ScheduleItem.objects.filter(week=current_week).delete()
                    ScheduleItem.objects.bulk_create([ScheduleItem(**item) for item in solution])
                stats = solver.prolog_stats
                messages.success(
                    request,
                    f"Розклад згенеровано через SWI-Prolog CLP(FD): {len(solution)} пар "
                    f"за {solver.elapsed_ms} мс "
                    f"(груп: {stats.get('groups', 0)}, студентів ОК/ВК: {stats.get('students_tracked', 0)}, "
                    f"обмежень викладачів: {stats.get('unavailability_rules', 0)})."
                )
            return redirect(f"/portal/admin/?week={current_week}")

    items_qs = ScheduleItem.objects.filter(week=current_week).select_related('teacher', 'subject', 'room')

    all_groups_set = set(Student.objects.values_list('group_name', flat=True))
    for it in items_qs:
        for g in it.groups.split(','):
            g_clean = g.strip()
            if g_clean:
                all_groups_set.add(g_clean)
    all_groups_list = sorted(list(all_groups_set))

    filtered_items = []
    for it in items_qs:
        if selected_group_filter:
            item_groups = [g.strip().lower() for g in it.groups.split(',')]
            if not any(selected_group_filter.lower() in ig for ig in item_groups) and it.groups:
                continue
        filtered_items.append(it)

    context = {
        'current_week': current_week,
        'selected_group_filter': selected_group_filter,
        'all_groups_list': all_groups_list,
        'editing_item': editing_item,
        'editing_unavail': editing_unavail,
        'teachers': Teacher.objects.all(),
        'subjects': Subject.objects.all(),
        'rooms': Room.objects.all(),
        'unavailabilities': TeacherUnavailability.objects.select_related('teacher').all(),
        'requirements': LessonRequirement.objects.filter(week=current_week).select_related('teacher', 'subject'),
        'days_order': DAYS_ORDER,
        'periods': range(1, 9),
        'grid': build_week_grid(filtered_items),
        'swipl_version': get_swipl_version(),
        'role_label': get_role_label(request.user),
    }
    return render(request, "schedule.html", context)


@admin_required
def import_schedule_view(request):
    if request.method == "POST":
        file = request.FILES.get("schedule_file")
        if not file:
            messages.error(request, "Оберіть файл для завантаження!")
            return redirect("import_schedule")

        filename = file.name
        imported_count = 0
        try:
            detected_faculty, detected_spec = detect_faculty_and_specialty(filename)
            week_num = 1
            fn_lower = filename.lower()
            if any(x in fn_lower for x in ['2 тиждень', '2тиждень', '2_тиждень', 'друг', '2сем']):
                week_num = 2

            days_map = {
                'понеділок': 'Monday', 'вівторок': 'Tuesday', 'середа': 'Wednesday',
                'четвер': 'Thursday', "п'ятниця": 'Friday', 'пятниця': 'Friday',
                'понедельник': 'Monday', 'вторник': 'Tuesday', 'среда': 'Wednesday',
                'четверг': 'Thursday', 'пятница': 'Friday', 'субота': 'Saturday',
            }

            rows_data = []
            if filename.lower().endswith(".xlsx"):
                wb = openpyxl.load_workbook(file, data_only=True)
                sheet = wb.active
                current_day = "Monday"
                for r in range(1, sheet.max_row + 1):
                    row_vals = [sheet.cell(row=r, column=c).value for c in range(1, sheet.max_column + 1)]
                    row_str = " ".join([str(v) for v in row_vals if v is not None]).lower()
                    for k, v in days_map.items():
                        if k in row_str:
                            current_day = v
                            break
                    period = None
                    subj = None
                    for val in row_vals:
                        if val is not None:
                            sval = str(val).strip()
                            if sval in ['1', '2', '3', '4', '5', '6', '7', '8', '1.0', '2.0', '3.0', '4.0']:
                                try:
                                    period = int(float(sval))
                                except ValueError:
                                    pass
                            elif len(sval) > 3 and not sval.isdigit():
                                if not subj and not any(d in sval.lower() for d in ['понеділок', 'вівторок', 'середа', 'четвер', "п'ятниця", 'пара']):
                                    subj = sval
                    if period and subj:
                        rows_data.append((current_day, period, subj))
            else:
                file_bytes = file.read()
                book = xlrd.open_workbook(file_contents=file_bytes)
                sheet = book.sheet_by_index(0)
                current_day = "Monday"
                for r in range(sheet.nrows):
                    row_vals = [sheet.cell_value(r, c) for c in range(sheet.ncols)]
                    row_str = " ".join([str(v) for v in row_vals if v != '']).lower()
                    for k, v in days_map.items():
                        if k in row_str:
                            current_day = v
                            break
                    period = None
                    subj = None
                    for val in row_vals:
                        if val != '':
                            sval = str(val).strip()
                            if sval in ['1', '2', '3', '4', '5', '6', '7', '8', '1.0', '2.0', '3.0', '4.0']:
                                try:
                                    period = int(float(sval))
                                except ValueError:
                                    pass
                            elif len(sval) > 3 and not sval.isdigit():
                                if not subj and not any(d in sval.lower() for d in ['понеділок', 'вівторок', 'середа', 'четвер', "п'ятниця", 'пара']):
                                    subj = sval
                    if period and subj:
                        rows_data.append((current_day, period, subj))

            crs, _ = guess_course_and_level(filename, "")
            group_label = f"Аспіранти {crs} курс"
            Student.objects.update_or_create(
                group_name=group_label,
                defaults={'full_name': f"Аспірант ({group_label})", 'faculty': detected_faculty, 'course': crs},
            )
            default_teacher, _ = Teacher.objects.get_or_create(name="Викладач (Аспірантура)")

            for day, period, subj_title in rows_data:
                clean_title = normalize_subject_title(subj_title)
                if len(clean_title) < 2:
                    continue
                is_elective_val = any(w in clean_title.upper() for w in ['ВК', 'ВИБІРК', 'ЗА ВИБОРОМ'])
                subj_obj, _ = Subject.objects.get_or_create(
                    title=clean_title,
                    defaults={'is_elective': is_elective_val, 'level': 'postgraduate', 'specialty': detected_spec},
                )
                existing_item = ScheduleItem.objects.filter(
                    week=week_num, day=day, period=period, room=None
                ).first()
                if existing_item:
                    existing_item.subject = subj_obj
                    existing_item.teacher = default_teacher
                    existing_item.groups = group_label
                    existing_item.save()
                else:
                    ScheduleItem.objects.get_or_create(
                        week=week_num, day=day, period=period, subject=subj_obj,
                        defaults={'teacher': default_teacher, 'groups': group_label, 'is_stream': False, 'room': None},
                    )
                imported_count += 1

            messages.success(request, f"Успішно імпортовано аспірантуру ({week_num}-й тиждень): {imported_count} дисциплін.")
        except Exception as e:
            messages.error(request, f"Помилка обробки файлу: {str(e)}")
        return redirect("import_schedule")

    return render(request, "import.html")


@teacher_or_admin_required
def selective_bachelor_view(request):
    edit_id = request.GET.get('edit')
    editing_subject = Subject.objects.filter(id=edit_id, level='bachelor').first() if edit_id else None
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "save":
            subj_id = request.POST.get("subject_id")
            title = request.POST.get("title", "").strip()
            if subj_id:
                s = get_object_or_404(Subject, id=subj_id)
                s.title = title
                s.is_elective = True
                s.level = 'bachelor'
                s.save()
            else:
                Subject.objects.create(title=title, is_elective=True, level='bachelor')
            return redirect("selective_bachelor")
        elif action == "delete":
            Subject.objects.filter(id=request.POST.get("subject_id"), level='bachelor').delete()
            return redirect("selective_bachelor")
    return render(request, "selective_bachelor.html", {
        'subjects': Subject.objects.filter(is_elective=True, level='bachelor').order_by('title'),
        'editing_subject': editing_subject,
    })


@teacher_or_admin_required
def selective_master_view(request):
    edit_id = request.GET.get('edit')
    editing_subject = Subject.objects.filter(id=edit_id, level='master').first() if edit_id else None
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "save":
            subj_id = request.POST.get("subject_id")
            title = request.POST.get("title", "").strip()
            if subj_id:
                s = get_object_or_404(Subject, id=subj_id)
                s.title = title
                s.is_elective = True
                s.level = 'master'
                s.save()
            else:
                Subject.objects.create(title=title, is_elective=True, level='master')
            return redirect("selective_master")
        elif action == "delete":
            Subject.objects.filter(id=request.POST.get("subject_id"), level='master').delete()
            return redirect("selective_master")
    return render(request, "selective_master.html", {
        'subjects': Subject.objects.filter(is_elective=True, level='master').order_by('title'),
        'editing_subject': editing_subject,
    })


@teacher_or_admin_required
def selective_postgraduate_view(request):
    edit_id = request.GET.get('edit')
    editing_subject = Subject.objects.filter(id=edit_id, level='postgraduate').first() if edit_id else None

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "save":
            subj_id = request.POST.get("subject_id")
            title = request.POST.get("title", "").strip()
            specialty = request.POST.get("specialty", "").strip()
            if subj_id:
                s = get_object_or_404(Subject, id=subj_id)
                s.title = title
                s.specialty = specialty
                s.is_elective = True
                s.level = 'postgraduate'
                s.save()
            else:
                Subject.objects.create(title=title, specialty=specialty, is_elective=True, level='postgraduate')
            return redirect("selective_postgraduate")
        elif action == "delete":
            Subject.objects.filter(id=request.POST.get("subject_id"), level='postgraduate').delete()
            return redirect("selective_postgraduate")

    selected_spec = request.GET.get('specialty', '').strip()
    subjects_qs = Subject.objects.filter(level='postgraduate')
    if selected_spec:
        subjects_qs = subjects_qs.filter(specialty=selected_spec)

    return render(request, "selective_postgraduate.html", {
        'subjects': subjects_qs.order_by('specialty', 'title'),
        'editing_subject': editing_subject,
        'specialties': Subject.objects.filter(level='postgraduate')
        .exclude(specialty="")
        .values_list('specialty', flat=True)
        .distinct()
        .order_by('specialty'),
        'selected_spec': selected_spec,
    })


@teacher_or_admin_required
def subject_students_view(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add":
            student_id = request.POST.get("student_id")
            if student_id:
                student = get_object_or_404(Student, id=student_id)
                subject.students.add(student)
                messages.success(request, "Студента додано до дисципліни!")
        elif action == "remove":
            student_id = request.POST.get("student_id")
            if student_id:
                student = get_object_or_404(Student, id=student_id)
                subject.students.remove(student)
                messages.success(request, "Студента видалено з дисципліни.")
        return redirect('subject_students', subject_id=subject.id)

    enrolled_students = subject.students.all().order_by('group_name', 'full_name')
    all_students = Student.objects.exclude(
        id__in=enrolled_students.values_list('id', flat=True)
    ).order_by('group_name', 'full_name')

    return render(request, "subject_students.html", {
        'subject': subject,
        'enrolled_students': enrolled_students,
        'all_students': all_students,
    })


@admin_required
def students_view(request):
    edit_id = request.GET.get('edit')
    editing_student = Student.objects.filter(id=edit_id).first() if edit_id else None
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "save":
            student_id = request.POST.get("student_id")
            full_name = request.POST.get("full_name", "").strip()
            faculty = request.POST.get("faculty", "").strip()
            course = int(request.POST.get("course", 1))
            group_name = request.POST.get("group_name", "").strip()
            if student_id:
                s = get_object_or_404(Student, id=student_id)
                s.full_name = full_name
                s.faculty = faculty
                s.course = course
                s.group_name = group_name
                s.save()
            else:
                Student.objects.create(full_name=full_name, faculty=faculty, course=course, group_name=group_name)
            return redirect("students_list")
        elif action == "delete":
            Student.objects.filter(id=request.POST.get("student_id")).delete()
            return redirect("students_list")
    return render(request, "students.html", {
        'students': Student.objects.all().order_by("course", "group_name", "full_name"),
        'editing_student': editing_student,
        'faculties': Student.objects.exclude(faculty="").values_list('faculty', flat=True).distinct().order_by('faculty'),
        'groups': Student.objects.values_list('group_name', flat=True).distinct().order_by('group_name'),
    })


@admin_required
def teachers_view(request):
    edit_id = request.GET.get('edit')
    editing_teacher = Teacher.objects.filter(id=edit_id).first() if edit_id else None
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "save":
            teacher_id = request.POST.get("teacher_id")
            name = request.POST.get("name", "").strip()
            department = request.POST.get("department", "").strip()
            if teacher_id:
                t = get_object_or_404(Teacher, id=teacher_id)
                t.name = name
                t.department = department
                t.save()
            else:
                Teacher.objects.create(name=name, department=department)
            return redirect("teachers_list")
        elif action == "delete":
            Teacher.objects.filter(id=request.POST.get("teacher_id")).delete()
            return redirect("teachers_list")
    return render(request, "teachers.html", {
        'teachers': Teacher.objects.all().order_by("name"),
        'editing_teacher': editing_teacher,
    })
