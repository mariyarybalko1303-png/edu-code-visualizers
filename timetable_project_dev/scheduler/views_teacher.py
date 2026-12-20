"""
Окремий модуль функціоналу ВИКЛАДАЧА:
  - Особистий кабінет викладача (/portal/teacher/ та /teacher/):
    * Редагування розкладу (додавання, зміна та видалення пар)
    * Редагування списку дисциплін та вибіркових компонентів (ОК / ВК)
    * Керування власною недоступністю (враховується SWI-Prolog!)
    * Перегляд навантаження та експорт розкладу в Excel
  - Публічний перегляд розкладу викладачів (/time-table/teacher/)
"""
from django.contrib import messages
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .models import LessonRequirement, Room, ScheduleItem, Subject, Teacher, TeacherUnavailability
from .permissions import get_role_label, is_admin, teacher_required
from .views_common import DAYS_ORDER, DAY_SORT_MAP, _render_excel_workbook, build_week_grid


def _resolve_teacher_profile(request):
    """Повертає профіль Teacher для поточного викладача (або обраного адміном через ?teacher_id=)."""
    profile = getattr(request.user, 'teacher_profile', None)
    if profile:
        return profile
    if is_admin(request.user):
        tid = request.GET.get('teacher_id')
        if tid:
            return Teacher.objects.filter(id=tid).first()
        return Teacher.objects.first()
    return None


@teacher_required
def teacher_portal_view(request):
    current_week = int(request.GET.get('week', 1))
    if current_week not in (1, 2):
        current_week = 1

    teacher = _resolve_teacher_profile(request)

    edit_item_id = request.GET.get('edit_item')
    editing_item = None
    if edit_item_id and teacher:
        qs_edit = ScheduleItem.objects.filter(id=edit_item_id, week=current_week)
        if not is_admin(request.user):
            qs_edit = qs_edit.filter(teacher=teacher)
        editing_item = qs_edit.first()

    edit_subject_id = request.GET.get('edit_subject')
    editing_subject = Subject.objects.filter(id=edit_subject_id).first() if edit_subject_id else None

    if request.method == "POST":
        action = request.POST.get("action")

        # 1. Редагування списку дисциплін та вибіркових компонентів (ОК / ВК)
        if action == "save_subject":
            subj_id = request.POST.get("subject_id")
            title = request.POST.get("title", "").strip()
            is_elective = bool(request.POST.get("is_elective"))
            level = request.POST.get("level", "bachelor")
            if level not in ("bachelor", "master", "postgraduate"):
                level = "bachelor"
            specialty = request.POST.get("specialty", "").strip()

            if not title:
                messages.error(request, "Введіть назву дисципліни / компонента.")
                return redirect(f"/portal/teacher/?week={current_week}")

            if subj_id:
                subj = get_object_or_404(Subject, id=subj_id)
                subj.title = title
                subj.is_elective = is_elective
                subj.level = level
                subj.specialty = specialty
                subj.save()
                messages.success(request, f"Дисципліну «{subj.title}» оновлено!")
            else:
                subj = Subject.objects.create(
                    title=title,
                    is_elective=is_elective,
                    level=level,
                    specialty=specialty,
                )
                messages.success(request, f"Дисципліну «{subj.title}» додано!")
            return redirect(f"/portal/teacher/?week={current_week}")

        elif action == "delete_subject":
            subj_id = request.POST.get("subject_id")
            if subj_id:
                subj = Subject.objects.filter(id=subj_id).first()
                if subj:
                    title = subj.title
                    subj.delete()
                    messages.success(request, f"Дисципліну «{title}» видалено.")
            return redirect(f"/portal/teacher/?week={current_week}")

        # 2. Редагування розкладу (додати / оновити / видалити пару)
        elif action == "save_lesson":
            if not teacher:
                messages.error(request, "Ваш акаунт не прив'язано до профілю викладача.")
                return redirect(f"/portal/teacher/?week={current_week}")

            item_id = request.POST.get("item_id")
            day = request.POST.get("day")
            period = int(request.POST.get("period", 1))
            subject_id = request.POST.get("subject_id")
            room_id = request.POST.get("room_id")
            groups = request.POST.get("groups", "").strip()
            is_stream = bool(request.POST.get("is_stream"))

            if day == "Monday" and period > 7:
                messages.error(request, "У понеділок не може бути 8-ї пари!")
                return redirect(f"/portal/teacher/?week={current_week}")

            subject = get_object_or_404(Subject, id=subject_id)
            room = Room.objects.filter(id=room_id).first() if room_id else None

            if item_id:
                item = get_object_or_404(ScheduleItem, id=item_id, week=current_week)
                if item.teacher_id != teacher.id and not is_admin(request.user):
                    return HttpResponseForbidden("Ви можете редагувати лише власні пари.")
                if room and ScheduleItem.objects.filter(
                    week=current_week, day=day, period=period, room=room
                ).exclude(id=item.id).exists():
                    messages.error(request, f"Колізія: аудиторія {room.number} уже зайнята на цій парі!")
                    return redirect(f"/portal/teacher/?week={current_week}&edit_item={item.id}")

                item.day = day
                item.period = period
                item.subject = subject
                item.room = room
                item.groups = groups
                item.is_stream = is_stream
                item.save()
                messages.success(request, f"Пару «{subject.title}» оновлено в розкладі!")
            else:
                if room and ScheduleItem.objects.filter(
                    week=current_week, day=day, period=period, room=room
                ).exists():
                    messages.error(request, f"Колізія: аудиторія {room.number} уже зайнята на цій парі!")
                    return redirect(f"/portal/teacher/?week={current_week}")

                ScheduleItem.objects.create(
                    week=current_week,
                    day=day,
                    period=period,
                    teacher=teacher,
                    subject=subject,
                    room=room,
                    groups=groups,
                    is_stream=is_stream,
                )
                messages.success(request, f"Пару «{subject.title}» додано в розклад!")
            return redirect(f"/portal/teacher/?week={current_week}")

        elif action == "delete_lesson":
            item_id = request.POST.get("item_id")
            item = ScheduleItem.objects.filter(id=item_id, week=current_week).first()
            if item:
                if teacher and item.teacher_id != teacher.id and not is_admin(request.user):
                    return HttpResponseForbidden("Ви можете видаляти лише власні пари.")
                title = item.subject.title
                item.delete()
                messages.success(request, f"Пару «{title}» видалено з розкладу!")
            return redirect(f"/portal/teacher/?week={current_week}")

        # 3. Власна недоступність викладача (для SWI-Prolog)
        elif action == "add_unavailability":
            if not teacher:
                messages.error(request, "Ваш акаунт не прив'язано до профілю викладача.")
                return redirect(f"/portal/teacher/?week={current_week}")
            day = request.POST.get("day")
            period = int(request.POST.get("period", 0))
            if day in dict(DAYS_ORDER):
                _, created = TeacherUnavailability.objects.get_or_create(
                    teacher=teacher,
                    day=day,
                    period=period,
                )
                if created:
                    messages.success(request, "Вашу недоступність збережено! SWI-Prolog врахує її під час генерації.")
                else:
                    messages.info(request, "Таке обмеження вже було додано.")
            return redirect(f"/portal/teacher/?week={current_week}")

        elif action == "delete_unavailability":
            unavail_id = request.POST.get("unavail_id")
            un = TeacherUnavailability.objects.filter(id=unavail_id).first()
            if un:
                if teacher and un.teacher_id != teacher.id and not is_admin(request.user):
                    return HttpResponseForbidden("Ви можете видаляти лише власні обмеження зайнятості.")
                un.delete()
                messages.success(request, "Обмеження зайнятості видалено.")
            return redirect(f"/portal/teacher/?week={current_week}")

    lessons = []
    unavailabilities = []
    requirements = []
    if teacher:
        lessons = list(
            ScheduleItem.objects.filter(week=current_week, teacher=teacher)
            .select_related('teacher', 'subject', 'room')
        )
        lessons.sort(key=lambda x: (DAY_SORT_MAP.get(x.day, 9), x.period))
        unavailabilities = TeacherUnavailability.objects.filter(teacher=teacher).order_by('day', 'period')
        requirements = LessonRequirement.objects.filter(week=current_week, teacher=teacher).select_related('subject')

    return render(request, "portal_teacher.html", {
        'teacher': teacher,
        'all_teachers': Teacher.objects.all() if is_admin(request.user) else None,
        'current_week': current_week,
        'days_order': DAYS_ORDER,
        'periods': range(1, 9),
        'grid': build_week_grid(lessons),
        'lessons_count': len(lessons),
        'subjects': Subject.objects.all().order_by('-is_elective', 'level', 'title'),
        'rooms': Room.objects.all().order_by('number'),
        'editing_item': editing_item,
        'editing_subject': editing_subject,
        'unavailabilities': unavailabilities,
        'requirements': requirements,
        'role_label': get_role_label(request.user),
        'is_admin': is_admin(request.user),
    })


@teacher_required
def teacher_export_excel(request):
    current_week = int(request.GET.get('week', 1))
    teacher = _resolve_teacher_profile(request)
    items = (
        ScheduleItem.objects.filter(week=current_week, teacher=teacher)
        .select_related('teacher', 'subject', 'room')
        if teacher else []
    )
    t_name = teacher.name if teacher else "Викладач"
    response = _render_excel_workbook(
        title_text=f"Розклад викладача: {t_name} — {current_week} тиждень",
        sheet_title=f"Викладач ({current_week} тиж)",
        items=items,
        week=current_week,
    )
    response['Content-Disposition'] = f'attachment; filename="teacher_schedule_week_{current_week}.xlsx"'
    return response


# --- Публічний перегляд розкладу викладачів ---
def public_teacher_timetable_view(request):
    departments = (
        Teacher.objects.exclude(department="")
        .values_list('department', flat=True)
        .distinct()
        .order_by('department')
    )
    selected_dept = request.GET.get('department', '').strip()
    selected_teacher_id = request.GET.get('teacher_id', '').strip()
    current_week = int(request.GET.get('week', 1))

    selected_teacher = Teacher.objects.filter(id=selected_teacher_id).first() if selected_teacher_id else None
    lessons = []
    if selected_teacher:
        items = ScheduleItem.objects.filter(
            week=current_week, teacher=selected_teacher
        ).select_related('teacher', 'subject', 'room')
        lessons = sorted(items, key=lambda x: (DAY_SORT_MAP.get(x.day, 9), x.period))

    return render(request, "teacher_public_timetable.html", {
        'departments': departments,
        'selected_dept': selected_dept,
        'selected_teacher': selected_teacher,
        'selected_teacher_id': selected_teacher_id,
        'lessons': lessons,
        'current_week': current_week,
    })


def teacher_filters_api(request):
    dept = request.GET.get('department', '').strip()
    qs = Teacher.objects.all()
    if dept:
        qs = qs.filter(department=dept)
    teachers = list(qs.values('id', 'name').order_by('name'))
    return JsonResponse({'teachers': teachers})
