from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from scheduler.models import Student, Teacher
from scheduler.permissions import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER


class Command(BaseCommand):
    help = "Створює ролі (admin, teacher, student) та тестові акаунти з прив'язкою до профілів."

    def add_arguments(self, parser):
        parser.add_argument(
            '--demo-users',
            action='store_true',
            help='Створити/оновити акаунти admin/admin1234, teacher1/teacher1234, student1/student1234.',
        )

    def handle(self, *args, **options):
        admin_grp, _ = Group.objects.get_or_create(name=ROLE_ADMIN)
        teacher_grp, _ = Group.objects.get_or_create(name=ROLE_TEACHER)
        student_grp, _ = Group.objects.get_or_create(name=ROLE_STUDENT)
        self.stdout.write(self.style.SUCCESS("Ролі admin, teacher, student готові."))

        if options['demo_users']:
            # 1. Адміністратор
            admin_user, created = User.objects.get_or_create(
                username='admin',
                defaults={'is_staff': True, 'is_superuser': True},
            )
            if created:
                admin_user.set_password('admin1234')
                admin_user.save()
            admin_user.groups.add(admin_grp)

            # 2. Викладач + прив'язка до профілю Teacher
            t_user, created = User.objects.get_or_create(username='teacher1')
            if created:
                t_user.set_password('teacher1234')
                t_user.save()
            t_user.groups.add(teacher_grp)
            teacher_profile = Teacher.objects.filter(user=t_user).first()
            if not teacher_profile:
                existing_t = Teacher.objects.filter(user__isnull=True).first()
                if existing_t:
                    existing_t.user = t_user
                    existing_t.save(update_fields=['user'])
                else:
                    Teacher.objects.create(name='Іваненко І.І.', department='ІПЗ / КН', user=t_user)

            # 3. Студент + прив'язка до профілю Student
            s_user, created = User.objects.get_or_create(username='student1')
            if created:
                s_user.set_password('student1234')
                s_user.save()
            s_user.groups.add(student_grp)
            student_profile = Student.objects.filter(user=s_user).first()
            if not student_profile:
                existing_s = Student.objects.filter(user__isnull=True).first()
                if existing_s:
                    existing_s.user = s_user
                    existing_s.save(update_fields=['user'])
                else:
                    Student.objects.create(
                        full_name='Коваленко О.О.',
                        faculty='ФІТ',
                        course=3,
                        group_name='314-і',
                        user=s_user,
                    )

            self.stdout.write(
                self.style.SUCCESS(
                    "Акаунти готові:\n"
                    "  Адміністратор: admin / admin1234 -> /portal/admin/\n"
                    "  Викладач:      teacher1 / teacher1234 -> /portal/teacher/\n"
                    "  Студент:       student1 / student1234 -> /portal/student/"
                )
            )
