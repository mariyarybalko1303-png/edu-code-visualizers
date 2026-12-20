# 📅 Університетський портал розкладу (`timetable_project_dev`)

> **Гібридна система: Python / Django (окремі кабінети Адміністратора, Викладача, Студента) + SWI-Prolog (`library(clpfd)`) як логічний рушій побудови розкладу без колізій.**

---

## 🗂️ Розділення архітектури по файлах

| Файл | Відповідальність |
| :--- | :--- |
| `scheduler/timetable.pl` | Справжній рушій **SWI-Prolog CLP(FD)**: `all_distinct`, потоки, недоступність викладачів, колізії ОК + ВК студентів, аудиторії, `labeling([ff])`. |
| `scheduler/solver.py` | Міст **Python ↔ SWI-Prolog** (обмін JSON із `swipl.exe`). |
| `scheduler/permissions.py` | Ролі `admin`, `teacher`, `student` і декоратори доступу (`@admin_required`, `@teacher_required`, `@student_required`). |
| `scheduler/views_admin.py` | **Функціонал Адміністратора** (`/portal/admin/`, SWI-Prolog генератор, довідники, каталоги ВК, імпорт Excel). |
| `scheduler/views_teacher.py` | **Функціонал Викладача** (`/portal/teacher/` або `/teacher/`): редагування розкладу, редагування списку дисциплін та ВК (і каталоги `/time-table/selective/*`), власна недоступність для SWI-Prolog, експорт Excel. |
| `scheduler/views_student.py` | **Функціонал Студента** (`/portal/student/` або `/student/`): **лише перегляд** своїх ВК, усіх дисциплін (ОК + ВК) та розкладу (без права редагування). |
| `scheduler/views_common.py` | Маршрутизатор ролей після логіну та спільний експорт Excel. |

---

## 🚀 Як запустити локально

```powershell
cd C:\Users\annar\.gemini\antigravity\scratch\edu-code-visualizers\timetable_project_dev
.\.venv\Scripts\python.exe manage.py runserver
```

Відкрийте у браузері: **`http://127.0.0.1:8000/login/`**

---

## 🔐 Вхід за ролями (демо-акаунти)

Після входу система **автоматично** відкриє потрібний кабінет:

| Роль | Логін | Пароль | Куди веде |
| :--- | :--- | :--- | :--- |
| **Адміністратор / Диспетчер** | `admin` | `admin1234` | `http://127.0.0.1:8000/portal/admin/` (та `/admin/`) |
| **Викладач** | `teacher1` | `teacher1234` | `http://127.0.0.1:8000/portal/teacher/` (або `/teacher/`) |
| **Студент** | `student1` | `student1234` | `http://127.0.0.1:8000/portal/student/` (або `/student/`) |

Публічний перегляд без авторизації:
* Розклад студентів: `http://127.0.0.1:8000/time-table/student/`
* Розклад викладачів: `http://127.0.0.1:8000/time-table/teacher/`

> **Порада:** щоб відкрити Адміна, Викладача і Студента **одночасно**, відкрийте Адміна у звичайному вікні, Викладача — у вікні Інкогніто (`Ctrl + Shift + N`), а Студента — в іншому браузері або профілі.

---

## 🧪 Запуск тестів (SWI-Prolog + RBAC)

```powershell
.\.venv\Scripts\python.exe manage.py test scheduler -v 2
```
