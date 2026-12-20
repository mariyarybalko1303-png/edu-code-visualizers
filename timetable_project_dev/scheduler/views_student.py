"""
Окремий модуль функціоналу СТУДЕНТА (лише перегляд — без права редагування):
  - Особистий кабінет студента (/portal/student/ та /student/):
    * Перегляд своїх вибіркових компонентів (ВК)
    * Перегляд списку всіх своїх дисциплін (ОК групи + власні ВК)
    * Перегляд персонального розкладу (1-й та 2-й тиждень) + завантаження Excel
    * Будь-які POST-запити на редагування заборонені (403 Forbidden)
  - Публічний перегляд розкладу студентів (/time-table/student/)
"""
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, render

from .models import ScheduleItem, Student
from .permissions import get_role_label, is_admin, student_required
from .views_common import DAYS_ORDER, DAY_SORT_MAP, build_week_grid


def _resolve_student_profile(request):
    profile = getattr(request.user, 'student_profile', None)
    if profile:
        return profile
    if is_admin(request.user):
        sid = request.GET.get('student_id')
        if sid:
            return Student.objects.filter(id=sid).first()
        return Student.objects.first()
    return None


def _get_student_lessons(student: Student, week: int = None):
    """Повертає пари студента: обов'язкові його групи (ОК) + його обрані вибіркові (ВК)."""
    enrolled_elective_ids = set(student.selective_subjects.values_list('id', flat=True))
    qs = ScheduleItem.objects.select_related('teacher', 'subject', 'room')
    if week is not None:
        qs = qs.filter(week=week)
    student_group_low = (student.group_name or "").strip().lower()

    result = []
    for item in qs:
        assigned_groups = [g.strip().lower() for g in item.groups.split(',') if g.strip()]
        in_group = bool(student_group_low and any(student_group_low == ag for ag in assigned_groups))
        in_elective = item.subject_id in enrolled_elective_ids
        if in_group or in_elective:
            result.append(item)

    result.sort(key=lambda x: (x.week, DAY_SORT_MAP.get(x.day, 9), x.period))
    return result


@student_required
def student_portal_view(request):
    # Студент НЕ має права редагувати нічого — лише перегляд!
    if request.method != "GET":
        return HttpResponseForbidden(
            "Доступ заборонено (403): студент не має права редагувати розклад, дисципліни або вибіркові компоненти."
        )

    current_week = int(request.GET.get('week', 1))
    if current_week not in (1, 2):
        current_week = 1

    student = _resolve_student_profile(request)

    lessons = []
    enrolled_electives = []
    my_subjects = []
    if student:
        lessons = _get_student_lessons(student, week=current_week)
        all_student_lessons = _get_student_lessons(student, week=None)
        enrolled_electives = list(student.selective_subjects.filter(is_elective=True).order_by('title'))

        # Збираємо повний список дисциплін студента (ОК з розкладу обох тижнів + його ВК)
        subjects_map = {}
        for item in all_student_lessons:
            entry = subjects_map.setdefault(
                item.subject_id,
                {'subject': item.subject, 'teachers': set()},
            )
            entry['teachers'].add(item.teacher.name)
        for vk in enrolled_electives:
            subjects_map.setdefault(vk.id, {'subject': vk, 'teachers': set()})

        my_subjects = sorted(
            [
                {
                    'subject': data['subject'],
                    'teachers_str': ", ".join(sorted(data['teachers'])) if data['teachers'] else "—",
                }
                for data in subjects_map.values()
            ],
            key=lambda x: (x['subject'].is_elective, x['subject'].title),
        )

    return render(request, "portal_student.html", {
        'student': student,
        'all_students': Student.objects.all() if is_admin(request.user) else None,
        'current_week': current_week,
        'days_order': DAYS_ORDER,
        'periods': range(1, 9),
        'grid': build_week_grid(lessons),
        'lessons_count': len(lessons),
        'enrolled_electives': enrolled_electives,
        'my_subjects': my_subjects,
        'role_label': get_role_label(request.user),
        'is_admin': is_admin(request.user),
    })


# --- Публічні сторінки розкладу студентів ---
def public_student_timetable_view(request):
    faculties = (
        Student.objects.exclude(faculty="")
        .values_list('faculty', flat=True)
        .distinct()
        .order_by('faculty')
    )
    selected_faculty = request.GET.get('faculty', '').strip()
    selected_course = request.GET.get('course', '').strip()
    selected_group = request.GET.get('group', '').strip()
    selected_student_id = request.GET.get('student_id', '').strip()
    current_week = int(request.GET.get('week', 1))

    selected_student = Student.objects.filter(id=selected_student_id).first() if selected_student_id else None

    group_to_show = ""
    if selected_student:
        group_to_show = selected_student.group_name
    elif selected_group:
        group_to_show = selected_group

    lessons = []
    if selected_student:
        lessons = _get_student_lessons(selected_student, current_week)
    elif group_to_show:
        items = ScheduleItem.objects.filter(week=current_week).select_related('teacher', 'subject', 'room')
        for it in items:
            groups_list = [g.strip().lower() for g in it.groups.split(',')]
            if any(group_to_show.strip().lower() in gl for gl in groups_list) or not it.groups:
                lessons.append(it)
        lessons.sort(key=lambda x: (DAY_SORT_MAP.get(x.day, 9), x.period))

    return render(request, "student_public_timetable.html", {
        'faculties': faculties,
        'selected_faculty': selected_faculty,
        'selected_course': selected_course,
        'selected_group': selected_group,
        'selected_student': selected_student,
        'selected_student_id': selected_student_id,
        'group_to_show': group_to_show,
        'lessons': lessons,
        'current_week': current_week,
    })


def student_filters_api(request):
    faculty = request.GET.get('faculty', '').strip()
    course = request.GET.get('course', '').strip()
    group = request.GET.get('group', '').strip()
    qs = Student.objects.all()
    if faculty:
        qs = qs.filter(faculty=faculty)
    courses = list(qs.values_list('course', flat=True).distinct().order_by('course'))
    if course:
        qs = qs.filter(course=int(course))
    groups = list(qs.values_list('group_name', flat=True).distinct().order_by('group_name'))
    students = []
    if group:
        qs = qs.filter(group_name=group)
        students = list(qs.values('id', 'full_name').order_by('full_name'))
    return JsonResponse({'courses': courses, 'groups': groups, 'students': students})


def student_schedule_view(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    current_week = int(request.GET.get('week', 1))
    lessons = _get_student_lessons(student, current_week)
    return render(request, "student_schedule.html", {
        'student': student,
        'current_week': current_week,
        'lessons': lessons,
    })
