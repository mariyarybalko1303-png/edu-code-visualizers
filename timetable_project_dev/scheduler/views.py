"""
Єдина точка експорту view-функцій.
Функціонал чисто розділений за ролями по окремих файлах:
  - scheduler/views_admin.py   -> Адміністратор / Диспетчер (розклад, SWI-Prolog, довідники, імпорт)
  - scheduler/views_teacher.py -> Викладач (кабінет викладача, власна недоступність, експорт)
  - scheduler/views_student.py -> Студент (кабінет студента, розклад ОК + ВК, запис на ВК)
  - scheduler/views_common.py  -> Спільні утиліти, маршрутизатор ролей, експорт Excel
"""
from .views_admin import (
    import_schedule_view,
    schedule_dashboard,
    selective_bachelor_view,
    selective_master_view,
    selective_postgraduate_view,
    students_view,
    subject_students_view,
    teachers_view,
)
from .views_common import (
    DAYS_ORDER,
    export_group_schedule_excel,
    export_schedule_excel,
    role_portal_redirect,
)
from .views_student import (
    public_student_timetable_view,
    student_filters_api,
    student_portal_view,
    student_schedule_view,
)
from .views_teacher import (
    public_teacher_timetable_view,
    teacher_export_excel,
    teacher_filters_api,
    teacher_portal_view,
)

__all__ = [
    'DAYS_ORDER',
    'role_portal_redirect',
    'schedule_dashboard',
    'import_schedule_view',
    'selective_bachelor_view',
    'selective_master_view',
    'selective_postgraduate_view',
    'subject_students_view',
    'students_view',
    'teachers_view',
    'teacher_portal_view',
    'teacher_export_excel',
    'public_teacher_timetable_view',
    'teacher_filters_api',
    'student_portal_view',
    'public_student_timetable_view',
    'student_filters_api',
    'student_schedule_view',
    'export_schedule_excel',
    'export_group_schedule_excel',
]
