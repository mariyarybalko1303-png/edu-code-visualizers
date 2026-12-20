"""
Модуль ролей та розмежування прав доступу (RBAC):
  - admin   : Адміністратор / Диспетчер (повне керування розкладом, довідниками, SWI-Prolog, імпортом)
  - teacher : Викладач (особистий кабінет, власний розклад, керування своєю недоступністю)
  - student : Студент (особистий кабінет, розклад ОК + ВК, запис на вибіркові дисципліни)
"""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.http import HttpResponseForbidden

ROLE_ADMIN = 'admin'
ROLE_TEACHER = 'teacher'
ROLE_STUDENT = 'student'


def is_admin(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    return user.groups.filter(name=ROLE_ADMIN).exists()


def is_teacher(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    return user.groups.filter(name=ROLE_TEACHER).exists() or hasattr(user, 'teacher_profile')


def is_student(user) -> bool:
    if not user or not user.is_authenticated:
        return False
    return user.groups.filter(name=ROLE_STUDENT).exists() or hasattr(user, 'student_profile')


def get_user_role(user) -> str:
    if not user or not user.is_authenticated:
        return 'guest'
    if is_admin(user):
        return ROLE_ADMIN
    if is_teacher(user):
        return ROLE_TEACHER
    if is_student(user):
        return ROLE_STUDENT
    return 'guest'


def get_role_label(user) -> str:
    labels = {
        ROLE_ADMIN: 'Адміністратор / Диспетчер',
        ROLE_TEACHER: 'Викладач',
        ROLE_STUDENT: 'Студент',
        'guest': 'Гість',
    }
    return labels[get_user_role(user)]


def get_role_home_url(user) -> str:
    role = get_user_role(user)
    if role == ROLE_ADMIN:
        return '/portal/admin/'
    if role == ROLE_TEACHER:
        return '/portal/teacher/'
    if role == ROLE_STUDENT:
        return '/portal/student/'
    return '/login/'


def admin_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not is_admin(request.user):
            return HttpResponseForbidden(
                "Доступ заборонено (403): цей розділ призначений лише для Адміністратора."
            )
        return view_func(request, *args, **kwargs)
    return _wrapped


def teacher_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not (is_teacher(request.user) or is_admin(request.user)):
            return HttpResponseForbidden(
                "Доступ заборонено (403): цей розділ призначений лише для Викладача або Адміністратора."
            )
        return view_func(request, *args, **kwargs)
    return _wrapped


teacher_or_admin_required = teacher_required


def student_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not (is_student(request.user) or is_admin(request.user)):
            return HttpResponseForbidden(
                "Доступ заборонено (403): цей розділ призначений лише для Студента."
            )
        return view_func(request, *args, **kwargs)
    return _wrapped
