from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from scheduler.models import Teacher
from scheduler.permissions import ROLE_DISPATCHER, ROLE_STUDENT, ROLE_TEACHER


class Command(BaseCommand):
    help = "Створює базові ролі (dispatcher, teacher, student) та за бажанням демо-користувачів."

    def add_arguments(self, parser):
        parser.add_argument(
            '--demo-users',
            action='store_true',
            help='Створити тестових користувачів (admin/admin1234, teacher1/teacher1234, student1/student1234).',
        )

    def handle(self, *args, **options):
        for role_name in (ROLE_DISPATCHER, ROLE_TEACHER, ROLE_STUDENT):
            Group.objects.get_or_create(name=role_name)
        self.stdout.write(self.style.SUCCESS("Ролі dispatcher, teacher, student створено/перевірено."))

        if options['demo_users']:
            dispatcher_grp = Group.objects.get(name=ROLE_DISPATCHER)
            teacher_grp = Group.objects.get(name=ROLE_TEACHER)
            student_grp = Group.objects.get(name=ROLE_STUDENT)

            admin_user, created = User.objects.get_or_create(
                username='admin',
                defaults={'is_staff': True, 'is_superuser': True},
            )
            if created:
                admin_user.set_password('admin1234')
                admin_user.save()
            admin_user.groups.add(dispatcher_grp)

            t_user, created = User.objects.get_or_create(username='teacher1')
            if created:
                t_user.set_password('teacher1234')
                t_user.save()
            t_user.groups.add(teacher_grp)
            Teacher.objects.get_or_create(
                name='Іваненко І.І.',
                defaults={'department': 'ІПЗ / КН', 'user': t_user},
            )

            s_user, created = User.objects.get_or_create(username='student1')
            if created:
                s_user.set_password('student1234')
                s_user.save()
            s_user.groups.add(student_grp)

            self.stdout.write(
                self.style.SUCCESS(
                    "Демо-користувачі готові:\n"
                    "  Диспетчер/Адмін: admin / admin1234\n"
                    "  Викладач:        teacher1 / teacher1234\n"
                    "  Студент:         student1 / student1234"
                )
            )
