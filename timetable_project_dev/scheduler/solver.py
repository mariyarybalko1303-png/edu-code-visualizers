import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

DAYS_LIST = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
DAY_TO_INDEX = {day: idx + 1 for idx, day in enumerate(DAYS_LIST)}
INDEX_TO_DAY = {idx + 1: day for idx, day in enumerate(DAYS_LIST)}


def find_swipl_executable() -> Optional[str]:
    """Знаходить виконуваний файл SWI-Prolog (swipl) у системі."""
    env_path = os.environ.get("SWIPL_PATH", "").strip()
    if env_path and Path(env_path).is_file():
        return env_path

    in_path = shutil.which("swipl")
    if in_path:
        return in_path

    candidates = [
        Path(r"C:\Program Files\swipl\bin\swipl.exe"),
        Path(r"C:\Program Files (x86)\swipl\bin\swipl.exe"),
        Path.home() / "AppData" / "Local" / "Programs" / "swipl" / "bin" / "swipl.exe",
        Path("/usr/bin/swipl"),
        Path("/usr/local/bin/swipl"),
        Path("/opt/homebrew/bin/swipl"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return None


def get_swipl_version() -> Optional[str]:
    """Повертає рядок версії SWI-Prolog або None, якщо інтерпретатор не встановлено."""
    swipl = find_swipl_executable()
    if not swipl:
        return None
    try:
        proc = subprocess.run(
            [swipl, "--version"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return out[0] if out else "SWI-Prolog"
    except Exception:
        return None


def _slot_number(day_name: str, period: int) -> Optional[int]:
    day_idx = DAY_TO_INDEX.get(day_name)
    if not day_idx or period < 1 or period > 8:
        return None
    if day_idx == 1 and period > 7:
        return None
    return (day_idx - 1) * 8 + period


class TimetableCSPSolver:
    """
    Гібридний інтеграційний міст Python (Django) <-> SWI-Prolog CLP(FD).

    Передає вимоги навантаження, аудиторії, недоступність викладачів,
    академічні групи (потоки) та студентів із вибірковими компонентами (ВК)
    у SWI-Prolog (scheduler/timetable.pl), який розв'язує CSP-задачу через library(clpfd).
    """

    def __init__(
        self,
        week,
        teachers,
        subjects,
        rooms,
        requirements,
        unavailabilities,
        students=None,
        timeout_seconds: int = 10,
    ):
        self.week = week
        self.teachers = list(teachers)
        self.subjects = list(subjects)
        self.rooms = list(rooms)
        self.requirements = list(requirements)
        self.unavailabilities = list(unavailabilities)
        self.students = list(students) if students is not None else []
        self.timeout_seconds = timeout_seconds

        # Діагностика останнього запуску (для відображення в інтерфейсі Django)
        self.engine_used: str = "swi-prolog-clpfd"
        self.swipl_path: Optional[str] = find_swipl_executable()
        self.last_error: str = ""
        self.elapsed_ms: int = 0
        self.prolog_stats: Dict[str, int] = {}

    def _build_prolog_payload(self) -> Dict:
        # 1. Індекс заборонених слотів по викладачах
        forbidden_by_teacher: Dict[int, set] = {}
        for un in self.unavailabilities:
            t_set = forbidden_by_teacher.setdefault(un.teacher_id, set())
            if un.period == 0:
                max_p = 7 if un.day == "Monday" else 8
                for p in range(1, max_p + 1):
                    slot = _slot_number(un.day, p)
                    if slot is not None:
                        t_set.add(slot)
            else:
                slot = _slot_number(un.day, un.period)
                if slot is not None:
                    t_set.add(slot)

        # 2. Індекс студентів за назвою академічної групи (щоб виявляти перетини ОК групи та ВК студента)
        students_by_group: Dict[str, set] = {}
        for st in self.students:
            g_key = (st.group_name or "").strip().lower()
            if g_key:
                students_by_group.setdefault(g_key, set()).add(st.id)

        # 3. Формуємо список окремих занять (tasks) для Prolog CLP(FD)
        tasks_payload = []
        task_req_map = {}
        task_id = 0

        # Сортуємо вимоги: потоки та заняття з найбільшою кількістю груп/студентів — наперед
        sorted_reqs = sorted(
            self.requirements,
            key=lambda r: (
                bool(r.is_stream),
                len([g for g in (r.groups or "").split(",") if g.strip()]),
                int(getattr(r, "hours_per_week", 1) or 1),
            ),
            reverse=True,
        )

        unique_groups = set()
        unique_students = set()

        for req in sorted_reqs:
            group_keys = sorted({
                g.strip().lower()
                for g in (req.groups or "").split(",")
                if g.strip()
            })
            unique_groups.update(group_keys)

            # Усі студенти, які мають бути присутні на цій парі:
            # а) студенти перелічених академічних груп
            student_ids = set()
            for g_key in group_keys:
                student_ids.update(students_by_group.get(g_key, set()))
            # б) студенти, індивідуально записані на вибірковий компонент (Subject.students)
            if hasattr(req.subject, "students"):
                for st in req.subject.students.all():
                    student_ids.add(st.id)
            unique_students.update(student_ids)

            forbidden_slots = sorted(forbidden_by_teacher.get(req.teacher_id, set()))
            hours = max(1, int(req.hours_per_week or 1))

            for _ in range(hours):
                tasks_payload.append({
                    "task_id": task_id,
                    "req_id": req.id,
                    "teacher_id": req.teacher_id,
                    "subject_id": req.subject_id,
                    "is_stream": 1 if req.is_stream else 0,
                    "forbidden_slots": forbidden_slots,
                    "group_keys": group_keys,
                    "student_ids": sorted(student_ids),
                })
                task_req_map[task_id] = req
                task_id += 1

        self.prolog_stats = {
            "tasks": len(tasks_payload),
            "rooms": len(self.rooms),
            "groups": len(unique_groups),
            "students_tracked": len(unique_students),
            "unavailability_rules": len(self.unavailabilities),
        }

        return {
            "rooms": [r.id for r in self.rooms],
            "timeout_seconds": self.timeout_seconds,
            "tasks": tasks_payload,
            "_task_req_map": task_req_map,
        }

    def solve(self) -> Optional[List[Dict]]:
        self.last_error = ""
        self.elapsed_ms = 0

        if not self.requirements:
            self.last_error = "Немає вимог навантаження для цього тижня."
            return None
        if not self.rooms:
            self.last_error = "Додайте хоча б одну аудиторію перед генерацією."
            return None

        swipl = self.swipl_path or find_swipl_executable()
        if not swipl:
            self.last_error = (
                "SWI-Prolog (swipl) не знайдено в системі. "
                "Встановіть SWI-Prolog або задайте змінну середовища SWIPL_PATH."
            )
            return None

        pl_file = Path(__file__).resolve().parent / "timetable.pl"
        if not pl_file.is_file():
            self.last_error = f"Файл логічного рушія Prolog не знайдено: {pl_file}"
            return None

        payload = self._build_prolog_payload()
        task_req_map = payload.pop("_task_req_map")
        rooms_by_id = {r.id: r for r in self.rooms}

        with tempfile.TemporaryDirectory(prefix="prolog_timetable_") as tmp_dir:
            in_path = Path(tmp_dir) / "input.json"
            out_path = Path(tmp_dir) / "output.json"

            in_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

            # Використовуємо POSIX-слеші в Prolog-рядках, щоб уникнути екранування зворотних слешів Windows
            in_posix = in_path.as_posix().replace("'", "\\'")
            out_posix = out_path.as_posix().replace("'", "\\'")
            goal = f"run_cli('{in_posix}', '{out_posix}'), halt."

            try:
                proc = subprocess.run(
                    [swipl, "-q", "-f", str(pl_file), "-g", goal],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout_seconds + 5,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                self.last_error = f"Перевищено таймаут очікування процесу SWI-Prolog ({self.timeout_seconds + 5} с)."
                return None
            except Exception as exc:
                self.last_error = f"Не вдалося запустити SWI-Prolog: {exc}"
                return None

            if not out_path.is_file():
                stderr_preview = (proc.stderr or proc.stdout or "").strip()
                self.last_error = f"SWI-Prolog не сформував результат. {stderr_preview}"
                return None

            try:
                result = json.loads(out_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                self.last_error = f"Некоректний JSON від SWI-Prolog: {exc}"
                return None

        self.engine_used = result.get("engine", "swi-prolog-clpfd")
        self.elapsed_ms = int(result.get("elapsed_ms", 0))

        if result.get("status") != "ok":
            self.last_error = result.get("reason") or "SWI-Prolog не знайшов розкладу без колізій."
            return None

        assigned_schedule: List[Dict] = []
        for entry in result.get("assignments", []):
            req = task_req_map[entry["task_id"]]
            day_name = INDEX_TO_DAY[entry["day"]]
            room_obj = rooms_by_id.get(entry["room_id"])
            assigned_schedule.append({
                "week": self.week,
                "day": day_name,
                "period": int(entry["period"]),
                "teacher": req.teacher,
                "subject": req.subject,
                "room": room_obj,
                "groups": req.groups,
                "is_stream": req.is_stream,
            })

        return assigned_schedule
