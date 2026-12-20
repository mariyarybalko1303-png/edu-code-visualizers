from django.contrib.auth.models import Group, User
from django.test import TestCase

from .models import (
    LessonRequirement,
    Room,
    ScheduleItem,
    Student,
    Subject,
    Teacher,
    TeacherUnavailability,
)
from .permissions import ROLE_ADMIN, ROLE_STUDENT, ROLE_TEACHER
from .solver import TimetableCSPSolver, find_swipl_executable


class PrologAndRolesTests(TestCase):
    def setUp(self):
        self.admin_grp = Group.objects.create(name=ROLE_ADMIN)
        self.teacher_grp = Group.objects.create(name=ROLE_TEACHER)
        self.student_grp = Group.objects.create(name=ROLE_STUDENT)

        self.admin_user = User.objects.create_user("admin_t", password="pwd", is_staff=True, is_superuser=True)
        self.admin_user.groups.add(self.admin_grp)

        self.teacher_user = User.objects.create_user("teacher_t", password="pwd")
        self.teacher_user.groups.add(self.teacher_grp)

        self.student_user = User.objects.create_user("student_t", password="pwd")
        self.student_user.groups.add(self.student_grp)

        self.t1 = Teacher.objects.create(name="Іваненко І.І.", department="ІПЗ", user=self.teacher_user)
        self.t2 = Teacher.objects.create(name="Петренко П.П.", department="КН")
        self.t3 = Teacher.objects.create(name="Сидоренко С.С.", department="Історія")

        self.r1 = Room.objects.create(number="101")
        self.r2 = Room.objects.create(number="202")

        self.s_stream = Subject.objects.create(title="Історія та культура", is_elective=False)
        self.s_ok1 = Subject.objects.create(title="Алгоритми", is_elective=False)
        self.s_ok2 = Subject.objects.create(title="Бази даних", is_elective=False)
        self.s_vk = Subject.objects.create(title="Логічне програмування (ВК)", is_elective=True)

        self.st_116 = Student.objects.create(
            full_name="Коваленко О.О.", faculty="ІТ", course=1, group_name="116", user=self.student_user
        )
        self.s_vk.students.add(self.st_116)

    def test_swipl_binary_is_available(self):
        self.assertIsNotNone(find_swipl_executable())

    def test_prolog_solves_streams_unavailability_and_electives_without_collisions(self):
        LessonRequirement.objects.create(
            week=1, teacher=self.t3, subject=self.s_stream, groups="116, 216", is_stream=True, hours_per_week=2
        )
        LessonRequirement.objects.create(
            week=1, teacher=self.t1, subject=self.s_ok1, groups="116", is_stream=False, hours_per_week=3
        )
        LessonRequirement.objects.create(
            week=1, teacher=self.t2, subject=self.s_ok2, groups="216", is_stream=False, hours_per_week=3
        )
        LessonRequirement.objects.create(
            week=1, teacher=self.t2, subject=self.s_vk, groups="", is_stream=False, hours_per_week=2
        )

        TeacherUnavailability.objects.create(teacher=self.t1, day="Tuesday", period=0)
        TeacherUnavailability.objects.create(teacher=self.t1, day="Monday", period=1)

        solver = TimetableCSPSolver(
            week=1,
            teachers=Teacher.objects.all(),
            subjects=Subject.objects.all(),
            rooms=Room.objects.all(),
            requirements=LessonRequirement.objects.filter(week=1)
            .select_related("teacher", "subject")
            .prefetch_related("subject__students"),
            unavailabilities=TeacherUnavailability.objects.all(),
            students=Student.objects.all(),
        )
        solution = solver.solve()
        self.assertIsNotNone(solution, msg=f"Prolog error: {solver.last_error}")
        self.assertEqual(solver.engine_used, "swi-prolog-clpfd")
        self.assertEqual(len(solution), 10)

        seen_teacher, seen_room, seen_group, student_116_slots = set(), set(), set(), set()
        for entry in solution:
            slot = (entry["day"], entry["period"])
            if entry["day"] == "Monday":
                self.assertLessEqual(entry["period"], 7)
            if entry["teacher"].id == self.t1.id:
                self.assertNotEqual(entry["day"], "Tuesday")
                self.assertNotEqual(slot, ("Monday", 1))
            self.assertNotIn((slot, entry["teacher"].id), seen_teacher)
            seen_teacher.add((slot, entry["teacher"].id))
            self.assertNotIn((slot, entry["room"].id), seen_room)
            seen_room.add((slot, entry["room"].id))
            groups = [g.strip().lower() for g in entry["groups"].split(",") if g.strip()]
            for g in groups:
                self.assertNotIn((slot, g), seen_group)
                seen_group.add((slot, g))
            if "116" in groups or entry["subject"].id == self.s_vk.id:
                self.assertNotIn(slot, student_116_slots)
                student_116_slots.add(slot)

    def test_admin_auto_generate_keeps_old_schedule_on_unsat(self):
        old_item = ScheduleItem.objects.create(
            week=1, day="Monday", period=1, teacher=self.t1, subject=self.s_ok1, room=self.r1, groups="116"
        )
        for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"):
            TeacherUnavailability.objects.create(teacher=self.t1, day=d, period=0)
        LessonRequirement.objects.create(
            week=1, teacher=self.t1, subject=self.s_ok1, groups="116", is_stream=False, hours_per_week=1
        )

        self.client.force_login(self.admin_user)
        resp = self.client.post("/portal/admin/", {"action": "auto_generate"})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(ScheduleItem.objects.filter(id=old_item.id).exists())

        TeacherUnavailability.objects.filter(teacher=self.t1, day="Friday").delete()
        resp2 = self.client.post("/portal/admin/", {"action": "auto_generate"})
        self.assertEqual(resp2.status_code, 302)
        items = list(ScheduleItem.objects.filter(week=1))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].day, "Friday")

    def test_role_separation_admin_teacher_student(self):
        # 1. Гість перенаправляється на /login/
        self.assertRedirects(self.client.get("/"), "/login/")
        self.assertEqual(self.client.get("/time-table/student/").status_code, 200)
        self.assertEqual(self.client.get("/time-table/teacher/").status_code, 200)

        # 2. Викладач: доступ до /portal/teacher/, редагування розкладу та дисциплін/ВК, заборона на адмінку і студента
        self.client.force_login(self.teacher_user)
        self.assertRedirects(self.client.get("/portal/"), "/portal/teacher/")
        self.assertEqual(self.client.get("/teacher/").status_code, 200)
        self.assertEqual(self.client.get("/time-table/selective/bachelor/").status_code, 200)
        self.assertEqual(self.client.get("/portal/admin/").status_code, 403)
        self.assertEqual(self.client.get("/portal/student/").status_code, 403)
        self.assertEqual(self.client.get("/import/").status_code, 403)

        # Викладач додає власну пару в розклад
        resp_add_l = self.client.post("/portal/teacher/", {
            "action": "save_lesson",
            "day": "Monday",
            "period": 2,
            "subject_id": self.s_ok1.id,
            "room_id": self.r1.id,
            "groups": "116",
        })
        self.assertEqual(resp_add_l.status_code, 302)
        created_item = ScheduleItem.objects.get(week=1, day="Monday", period=2, teacher=self.t1)

        # Викладач редагує свою пару
        resp_ed_l = self.client.post("/portal/teacher/", {
            "action": "save_lesson",
            "item_id": created_item.id,
            "day": "Monday",
            "period": 3,
            "subject_id": self.s_ok1.id,
            "room_id": self.r2.id,
            "groups": "116",
        })
        self.assertEqual(resp_ed_l.status_code, 302)
        created_item.refresh_from_db()
        self.assertEqual(created_item.period, 3)

        # Викладач додає нову вибіркову дисципліну (ВК)
        resp_add_s = self.client.post("/portal/teacher/", {
            "action": "save_subject",
            "title": "Функціональне програмування (ВК)",
            "is_elective": "on",
            "level": "bachelor",
        })
        self.assertEqual(resp_add_s.status_code, 302)
        self.assertTrue(Subject.objects.filter(title="Функціональне програмування (ВК)", is_elective=True).exists())

        # Викладач додає власну недоступність
        resp_un = self.client.post("/portal/teacher/", {
            "action": "add_unavailability", "day": "Wednesday", "period": 0
        })
        self.assertEqual(resp_un.status_code, 302)
        self.assertTrue(TeacherUnavailability.objects.filter(teacher=self.t1, day="Wednesday", period=0).exists())

        # Не може видалити чужу недоступність
        other_un = TeacherUnavailability.objects.create(teacher=self.t2, day="Monday", period=2)
        self.assertEqual(
            self.client.post("/portal/teacher/", {"action": "delete_unavailability", "unavail_id": other_un.id}).status_code,
            403,
        )

        # 3. Студент: ЛИШЕ ПЕРЕГЛЯД своїх ВК, дисциплін та розкладу — НІЯКОГО РЕДАГУВАННЯ!
        self.client.force_login(self.student_user)
        self.assertRedirects(self.client.get("/portal/"), "/portal/student/")
        st_resp = self.client.get("/student/")
        self.assertEqual(st_resp.status_code, 200)
        self.assertContains(st_resp, "Логічне програмування (ВК)")
        self.assertContains(st_resp, "Алгоритми")

        # Будь-які спроби редагування або доступу до інших ролей — 403 Forbidden!
        self.assertEqual(self.client.post("/portal/student/", {"action": "enroll_elective", "subject_id": self.s_vk.id}).status_code, 403)
        self.assertEqual(self.client.get("/portal/admin/").status_code, 403)
        self.assertEqual(self.client.get("/portal/teacher/").status_code, 403)
        self.assertEqual(self.client.get("/time-table/selective/bachelor/").status_code, 403)
        self.assertEqual(self.client.get("/import/").status_code, 403)

        # 4. Адміністратор має доступ до свого кабінету й може переглядати кабінети ролей
        self.client.force_login(self.admin_user)
        self.assertRedirects(self.client.get("/portal/"), "/portal/admin/")
        self.assertEqual(self.client.get("/portal/admin/").status_code, 200)
        self.assertEqual(self.client.get("/import/").status_code, 200)
