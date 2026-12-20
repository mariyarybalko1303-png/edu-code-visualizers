import io

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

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
from .permissions import ROLE_DISPATCHER, ROLE_STUDENT, ROLE_TEACHER
from .solver import TimetableCSPSolver


@override_settings(SCHEDULE_SOLVER_SYNC=True)
class TimetableArchitectureTests(TestCase):
    def setUp(self):
        self.dispatcher_grp = Group.objects.create(name=ROLE_DISPATCHER)
        self.teacher_grp = Group.objects.create(name=ROLE_TEACHER)
        self.student_grp = Group.objects.create(name=ROLE_STUDENT)

        self.dispatcher = User.objects.create_user('disp', password='pwd')
        self.dispatcher.groups.add(self.dispatcher_grp)

        self.teacher_user = User.objects.create_user('teach', password='pwd')
        self.teacher_user.groups.add(self.teacher_grp)

        self.student_user = User.objects.create_user('stud', password='pwd')
        self.student_user.groups.add(self.student_grp)

        self.t1 = Teacher.objects.create(name='Петренко П.П.', user=self.teacher_user)
        self.t2 = Teacher.objects.create(name='Сидоренко С.С.')
        self.s1 = Subject.objects.create(title='Архітектура ПЗ')
        self.s2 = Subject.objects.create(title='Бази даних')
        self.r_small = Room.objects.create(number='101', capacity=30)
        self.r_large = Room.objects.create(number='201', capacity=60)
        self.g1 = AcademicGroup.objects.create(name='314-і', student_count=25)
        self.g2 = AcademicGroup.objects.create(name='315-і', student_count=25)

    # 1. Тест паралельних пар в одному часовому слоті (виправлення багу 1 слот = 1 пара)
    def test_parallel_lessons_same_slot_different_groups(self):
        self.client.force_login(self.dispatcher)

        # Додаємо 1-шу пару на Понеділок, 1 пара (гр. 314-і, ауд. 101, t1)
        resp1 = self.client.post('/', {
            'action': 'manual_assign',
            'day': 'Monday',
            'period': 1,
            'teacher_id': self.t1.id,
            'subject_id': self.s1.id,
            'room_id': self.r_small.id,
            'group_ids': [self.g1.id],
        })
        self.assertEqual(resp1.status_code, 302)

        # Додаємо 2-гу паралельну пару на ТОЙ САМИЙ слот (гр. 315-і, ауд. 201, t2)
        resp2 = self.client.post('/', {
            'action': 'manual_assign',
            'day': 'Monday',
            'period': 1,
            'teacher_id': self.t2.id,
            'subject_id': self.s2.id,
            'room_id': self.r_large.id,
            'group_ids': [self.g2.id],
        })
        self.assertEqual(resp2.status_code, 302)

        # Обидві пари повинні співіснувати без перезапису!
        self.assertEqual(ScheduleItem.objects.filter(week=1, day='Monday', period=1).count(), 2)

        # Спроба додати третю пару тій самій групі 314-і в цей же час має бути відхилена
        t3 = Teacher.objects.create(name='Коваленко К.К.')
        r3 = Room.objects.create(number='303', capacity=30)
        self.client.post('/', {
            'action': 'manual_assign',
            'day': 'Monday',
            'period': 1,
            'teacher_id': t3.id,
            'subject_id': self.s2.id,
            'room_id': r3.id,
            'group_ids': [self.g1.id],
        })
        self.assertEqual(ScheduleItem.objects.filter(week=1, day='Monday', period=1).count(), 2)

        # Перевірка фільтрації через JSON API за групою
        api_all = self.client.get('/api/schedule/?week=1').json()
        self.assertEqual(api_all['count'], 2)

        api_g1 = self.client.get(f'/api/schedule/?week=1&group={self.g1.id}').json()
        self.assertEqual(api_g1['count'], 1)
        self.assertEqual(api_g1['items'][0]['groups'], ['314-і'])

        # Перевірка експорту Excel з паралельними парами
        xlsx_resp = self.client.get('/export/?week=1')
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertIn('spreadsheetml', xlsx_resp['Content-Type'])

    # 2. Тест ролей та безпеки (RBAC)
    def test_rbac_protects_mutations(self):
        item = ScheduleItem.objects.create(
            week=1, day='Tuesday', period=2, teacher=self.t1, subject=self.s1, room=self.r_small
        )
        item.groups.set([self.g1])

        # Гість може дивитися розклад, але не може видаляти чи імпортувати
        self.assertEqual(self.client.get('/').status_code, 200)
        self.assertEqual(
            self.client.post('/', {'action': 'delete_lesson', 'item_id': item.id}).status_code, 403
        )
        self.assertEqual(self.client.get('/import/').status_code, 302)  # редирект на /login/

        # Студент не може мутувати розклад або заходити в імпорт
        self.client.force_login(self.student_user)
        self.assertEqual(
            self.client.post('/', {'action': 'delete_lesson', 'item_id': item.id}).status_code, 403
        )
        self.assertEqual(self.client.get('/import/').status_code, 403)

        # Викладач може додати власну недоступність, але не чужу і не видаляти пари
        self.client.force_login(self.teacher_user)
        self.assertEqual(
            self.client.post('/', {'action': 'delete_lesson', 'item_id': item.id}).status_code, 403
        )
        resp_un = self.client.post('/', {
            'action': 'save_unavailability',
            'teacher_id': self.t2.id,  # спроба підмінити teacher_id -> сервер примусово поставить self.t1
            'day': 'Wednesday',
            'period': 0,
        })
        self.assertEqual(resp_un.status_code, 302)
        self.assertTrue(TeacherUnavailability.objects.filter(teacher=self.t1, day='Wednesday', period=0).exists())
        self.assertFalse(TeacherUnavailability.objects.filter(teacher=self.t2, day='Wednesday', period=0).exists())

        other_un = TeacherUnavailability.objects.create(teacher=self.t2, day='Friday', period=1)
        self.assertEqual(
            self.client.post('/', {'action': 'delete_unavailability', 'unavail_id': other_un.id}).status_code,
            403,
        )

        # Диспетчер може видаляти пару
        self.client.force_login(self.dispatcher)
        resp_del = self.client.post('/', {'action': 'delete_lesson', 'item_id': item.id})
        self.assertEqual(resp_del.status_code, 302)
        self.assertFalse(ScheduleItem.objects.filter(id=item.id).exists())

    # 3. Тест CSP-солвера: потоки, місткість аудиторій, недоступність та відсутність колізій
    def test_csp_solver_stream_capacity_and_unavailability(self):
        # Потокова лекція на 50 студентів (g1 + g2) повинна потрапити ТІЛЬКИ в ауд. 201 (60 місць), а не в 101 (30 місць)
        req_stream = LessonRequirement.objects.create(
            week=1, subject=self.s1, teacher=self.t1, is_stream=True, hours_per_week=1
        )
        req_stream.groups.set([self.g1, self.g2])

        req_single = LessonRequirement.objects.create(
            week=1, subject=self.s2, teacher=self.t2, is_stream=False, hours_per_week=2
        )
        req_single.groups.set([self.g1])

        # Викладач t1 недоступний у весь понеділок
        TeacherUnavailability.objects.create(teacher=self.t1, day='Monday', period=0)

        solver = TimetableCSPSolver(
            week=1,
            rooms=Room.objects.all(),
            requirements=LessonRequirement.objects.filter(week=1).prefetch_related('groups'),
            unavailabilities=TeacherUnavailability.objects.all(),
        )
        result = solver.solve()
        self.assertIsNotNone(result.solution)
        self.assertEqual(len(result.solution), 3)

        stream_entries = [e for e in result.solution if e['is_stream']]
        self.assertEqual(len(stream_entries), 1)
        self.assertEqual(stream_entries[0]['room_id'], self.r_large.id)
        self.assertNotEqual(stream_entries[0]['day'], 'Monday')

    # 4. Тест атомарності: якщо генерація неможлива, старий розклад НЕ втрачається
    def test_atomic_generation_preserves_old_schedule_on_failure(self):
        existing = ScheduleItem.objects.create(
            week=1, day='Monday', period=1, teacher=self.t1, subject=self.s1, room=self.r_small
        )
        existing.groups.set([self.g1])

        # Вимога на 100 студентів (більше за будь-яку аудиторію -> solver поверне None)
        huge_group = AcademicGroup.objects.create(name='999-big', student_count=100)
        req = LessonRequirement.objects.create(
            week=1, subject=self.s2, teacher=self.t2, is_stream=True, hours_per_week=1
        )
        req.groups.set([huge_group])

        self.client.force_login(self.dispatcher)
        resp = self.client.post('/', {'action': 'auto_generate'})
        self.assertEqual(resp.status_code, 302)

        job = GenerationJob.objects.latest('id')
        self.assertEqual(job.status, GenerationJob.STATUS_FAILED)
        self.assertIn('не вміщує', job.message)
        # Старий розклад зберігся!
        self.assertTrue(ScheduleItem.objects.filter(id=existing.id).exists())

    # 5. Тест CSV-імпорту паралельних пар та відсіювання колізій
    def test_csv_import_parallel_and_collision_skip(self):
        self.client.force_login(self.dispatcher)
        csv_content = (
            "Тиждень;День;Пара;Дисципліна;Викладач;Групи;Аудиторія\n"
            "1;Понеділок;1;Алгоритми;Петренко П.П.;314-і;101\n"
            "1;Понеділок;1;Мережі;Сидоренко С.С.;315-і;201\n"
            "1;Понеділок;1;Конфліктна;Петренко П.П.;316-і;301\n"
        ).encode('utf-8-sig')
        uploaded = SimpleUploadedFile('sched.csv', csv_content, content_type='text/csv')
        resp = self.client.post('/import/', {'schedule_file': uploaded})
        self.assertEqual(resp.status_code, 302)
        # 2 паралельні пари збережені, 3-тя з колізією викладача — пропущена
        self.assertEqual(ScheduleItem.objects.filter(week=1, day='Monday', period=1).count(), 2)
