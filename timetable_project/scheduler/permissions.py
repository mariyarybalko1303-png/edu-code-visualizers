"""Role-Based Access Control (RBAC) helpers."""

ROLE_DISPATCHER = 'dispatcher'
ROLE_TEACHER = 'teacher'
ROLE_STUDENT = 'student'


def is_dispatcher(user) -> bool:
    """Диспетчер / деканат / адміністратор: повне керування розкладом."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    return user.groups.filter(name=ROLE_DISPATCHER).exists()


def is_teacher_user(user) -> bool:
    """Викладач: перегляд розкладу + керування власною недоступністю."""
    if not user or not user.is_authenticated:
        return False
    return user.groups.filter(name=ROLE_TEACHER).exists() or hasattr(user, 'teacher_profile')


def get_user_role(user) -> str:
    if not user or not user.is_authenticated:
        return 'guest'
    if is_dispatcher(user):
        return ROLE_DISPATCHER
    if is_teacher_user(user):
        return ROLE_TEACHER
    return ROLE_STUDENT


def get_role_label(user) -> str:
    labels = {
        ROLE_DISPATCHER: 'Диспетчер / Адміністратор',
        ROLE_TEACHER: 'Викладач',
        ROLE_STUDENT: 'Студент',
        'guest': 'Гість (лише перегляд)',
    }
    return labels[get_user_role(user)]
