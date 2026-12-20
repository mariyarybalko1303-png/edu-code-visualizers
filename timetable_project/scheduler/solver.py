from dataclasses import dataclass
import time
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class SolverResult:
    solution: Optional[List[Dict]]
    timed_out: bool = False
    reason: str = ""
    elapsed_ms: int = 0


class TimetableCSPSolver:
    """
    CSP-солвер із backtracking, O(1) перевіркою колізій через хеш-множини,
    перевіркою місткості аудиторій, коректною пріоритезацією потоків та таймаутом.
    """

    DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")

    def __init__(
        self,
        week: int,
        rooms,
        requirements,
        unavailabilities,
        timeout_seconds: float = 15.0,
    ):
        self.week = week
        # Сортуємо аудиторії за зростанням місткості, щоб маленькі групи не займали великі потокові зали
        self.rooms = sorted(list(rooms), key=lambda r: (r.capacity, r.number))
        self.requirements = list(requirements)
        self.timeout_seconds = timeout_seconds

        # Слоти: Понеділок (1..7), Вівторок..П'ятниця (1..8)
        self.slots: List[Tuple[str, int]] = []
        for day in self.DAYS:
            max_p = 7 if day == "Monday" else 8
            for p in range(1, max_p + 1):
                self.slots.append((day, p))

        # O(1) індекс недоступності викладачів: (teacher_id, day, period) де period=0 означає весь день
        self._unavail_full_day: Set[Tuple[int, str]] = set()
        self._unavail_slot: Set[Tuple[int, str, int]] = set()
        for un in unavailabilities:
            if un.period == 0:
                self._unavail_full_day.add((un.teacher_id, un.day))
            else:
                self._unavail_slot.add((un.teacher_id, un.day, un.period))

        # O(1) множини зайнятості під час пошуку
        self._busy_teachers: Set[Tuple[str, int, int]] = set()
        self._busy_rooms: Set[Tuple[str, int, int]] = set()
        self._busy_groups: Set[Tuple[str, int, int]] = set()
        self._deadline: float = 0.0
        self._timed_out: bool = False

    def solve(self) -> SolverResult:
        start = time.monotonic()
        self._deadline = start + self.timeout_seconds
        self._timed_out = False
        self._busy_teachers.clear()
        self._busy_rooms.clear()
        self._busy_groups.clear()

        lessons_to_place: List[Dict] = []
        max_room_capacity = max((r.capacity for r in self.rooms), default=0)

        for req in self.requirements:
            req_groups = list(req.groups.all())
            group_ids = [g.id for g in req_groups]
            total_students = sum(g.student_count for g in req_groups)

            if total_students > max_room_capacity:
                elapsed_ms = int((time.monotonic() - start) * 1000)
                return SolverResult(
                    solution=None,
                    timed_out=False,
                    reason=(
                        f"Жодна аудиторія не вміщує «{req.subject.title}» "
                        f"({total_students} студентів, макс. аудиторія: {max_room_capacity})."
                    ),
                    elapsed_ms=elapsed_ms,
                )

            eligible_rooms = [r for r in self.rooms if r.capacity >= total_students]
            for _ in range(req.hours_per_week):
                lessons_to_place.append({
                    'req_id': req.id,
                    'subject_id': req.subject_id,
                    'teacher_id': req.teacher_id,
                    'group_ids': group_ids,
                    'total_students': total_students,
                    'is_stream': bool(req.is_stream),
                    'eligible_rooms': eligible_rooms,
                })

        # ВИПРАВЛЕНО БАГ: раніше було (not x['is_stream'], ...) з reverse=True, що ставило НЕ-потоки наперед!
        # Тепер спершу йдуть потокові лекції, далі найбільші за кількістю груп/студентів та з найменшим вибором аудиторій.
        lessons_to_place.sort(
            key=lambda x: (
                x['is_stream'],
                len(x['group_ids']),
                x['total_students'],
                -len(x['eligible_rooms']),
            ),
            reverse=True,
        )

        assignment: List[Dict] = []
        found = self._backtrack(lessons_to_place, 0, assignment)
        elapsed_ms = int((time.monotonic() - start) * 1000)

        if found:
            return SolverResult(solution=assignment, timed_out=False, elapsed_ms=elapsed_ms)
        if self._timed_out:
            return SolverResult(
                solution=None,
                timed_out=True,
                reason=f"Перевищено ліміт часу ({self.timeout_seconds} с) пошуку розкладу без колізій.",
                elapsed_ms=elapsed_ms,
            )
        return SolverResult(
            solution=None,
            timed_out=False,
            reason="Неможливо розставити всі пари без колізій із поточними обмеженнями та аудиторіями.",
            elapsed_ms=elapsed_ms,
        )

    def _backtrack(self, lessons: List[Dict], idx: int, assignment: List[Dict]) -> bool:
        if idx == len(lessons):
            return True

        if time.monotonic() > self._deadline:
            self._timed_out = True
            return False

        lesson = lessons[idx]
        teacher_id = lesson['teacher_id']
        group_ids = lesson['group_ids']

        for day, period in self.slots:
            # 1. Швидка O(1) перевірка викладача та груп до перебору аудиторій
            if (teacher_id, day) in self._unavail_full_day:
                continue
            if (teacher_id, day, period) in self._unavail_slot:
                continue
            if (day, period, teacher_id) in self._busy_teachers:
                continue
            if any((day, period, gid) in self._busy_groups for gid in group_ids):
                continue

            # 2. Перебір лише придатних за місткістю аудиторій
            for room in lesson['eligible_rooms']:
                if (day, period, room.id) in self._busy_rooms:
                    continue

                # Займаємо ресурси (O(1))
                self._busy_teachers.add((day, period, teacher_id))
                self._busy_rooms.add((day, period, room.id))
                for gid in group_ids:
                    self._busy_groups.add((day, period, gid))

                assignment.append({
                    'week': self.week,
                    'day': day,
                    'period': period,
                    'teacher_id': teacher_id,
                    'subject_id': lesson['subject_id'],
                    'room_id': room.id,
                    'group_ids': group_ids,
                    'is_stream': lesson['is_stream'],
                })

                if self._backtrack(lessons, idx + 1, assignment):
                    return True

                # Відкат (backtrack)
                assignment.pop()
                self._busy_teachers.remove((day, period, teacher_id))
                self._busy_rooms.remove((day, period, room.id))
                for gid in group_ids:
                    self._busy_groups.remove((day, period, gid))

                if self._timed_out:
                    return False

        return False
