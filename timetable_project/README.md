# Освітній портал розкладу (`timetable_project`) — Production-ready версія

Оновлена версія Django-порталу з виправленням ключових серверних та архітектурних обмежень:

1. **Багатогрупова модель та паралельні слоти (`scheduler/models.py`, `scheduler/views.py`)**:
   - Нормалізована таблиця `AcademicGroup` (з кількістю студентів і факультетом) + зв'язок `ManyToManyField`.
   - Прибрано перезапис `update_or_create(week, day, period)` — в один часовий слот можуть проходити десятки паралельних пар для різних груп, викладачів і аудиторій.
   - Додано фільтрацію розкладу за **групою**, **викладачем** та **аудиторією** (і в інтерфейсі, і в Excel-експорті, і в `/api/schedule/`).
2. **Автентифікація та RBAC (`scheduler/permissions.py`, `/login/`)**:
   - **Гість / Студент**: перегляд розкладу, фільтри, експорт Excel, read-only JSON API.
   - **Викладач**: перегляд + керування виключно власною недоступністю.
   - **Диспетчер / Адміністратор**: повне керування довідниками, парами, навантаженням, CSP-генерацією та імпортом.
3. **Асинхронний CSP-солвер + PostgreSQL + Redis (`scheduler/solver.py`, `scheduler/tasks.py`, `docker-compose.yml`)**:
   - Виправлено баг сортування потоків у `TimetableCSPSolver`, додано O(1) перевірку колізій, перевірку місткості аудиторій (`Room.capacity`) та таймаут.
   - Запис розкладу обгорнуто в `transaction.atomic()` + `bulk_create()`.
   - Генерація виконується асинхронно (через **Celery + Redis** у Docker або фоновий потік локально) зі статусом у `GenerationJob` та polling-ендпоінтом `/api/jobs/<id>/`.
   - Підтримка **PostgreSQL** (через змінні середовища) або **SQLite** для локального запуску.

## Швидкий локальний запуск

```powershell
cd C:\Users\annar\.gemini\antigravity\scratch\timetable_project
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py init_roles --demo-users
.\.venv\Scripts\python.exe manage.py runserver
```

Демо-акаунти (створюються прапорцем `--demo-users`):
- **Диспетчер / Адмін:** `admin` / `admin1234`
- **Викладач:** `teacher1` / `teacher1234`
- **Студент:** `student1` / `student1234`

## Запуск у Docker (PostgreSQL + Redis + Celery + Gunicorn)

```bash
cp .env.example .env
docker compose up --build
```
