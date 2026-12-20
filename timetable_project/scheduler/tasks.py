"""
Асинхронний запуск CSP-генерації розкладу з атомарним збереженням у БД.
- Якщо налаштований Celery + Redis (production) -> задача ставиться в чергу Celery.
- Якщо Celery/Redis відсутні (локальний запуск) -> запускається у фоновому потоці без блокування HTTP-відповіді.
- У тестах (SCHEDULE_SOLVER_SYNC=True) -> виконується синхронно для детермінованості.
"""
import threading
from django.conf import settings
from django.core.cache import cache
from django.db import close_old_connections, transaction
from django.utils import timezone

from .models import GenerationJob, LessonRequirement, Room, ScheduleItem, TeacherUnavailability
from .solver import TimetableCSPSolver


def invalidate_schedule_cache(week: int) -> None:
    """Скидає версію кешу розкладу для конкретного тижня."""
    cache_key = f"schedule_cache_ver_w{week}"
    try:
        cache.incr(cache_key)
    except ValueError:
        cache.set(cache_key, 2, timeout=None)


def run_generation_job(job_id: int) -> None:
    """Виконує генерацію розкладу та атомарно записує результат у БД."""
    close_old_connections()
    job = GenerationJob.objects.filter(id=job_id).first()
    if not job:
        return

    job.status = GenerationJob.STATUS_RUNNING
    job.save(update_fields=['status'])

    try:
        rooms = list(Room.objects.all())
        if not rooms:
            raise ValueError("Додайте хоча б одну аудиторію перед генерацією!")

        requirements = list(
            LessonRequirement.objects.filter(week=job.week)
            .select_related('teacher', 'subject')
            .prefetch_related('groups')
        )
        if not requirements:
            raise ValueError("Немає вимог навантаження для обраного тижня!")

        unavailabilities = list(TeacherUnavailability.objects.all())

        solver = TimetableCSPSolver(
            week=job.week,
            rooms=rooms,
            requirements=requirements,
            unavailabilities=unavailabilities,
            timeout_seconds=getattr(settings, 'SCHEDULE_SOLVER_TIMEOUT', 15.0),
        )
        result = solver.solve()

        if result.solution is None:
            job.status = GenerationJob.STATUS_FAILED
            job.message = result.reason
            job.duration_ms = result.elapsed_ms
            job.finished_at = timezone.now()
            job.save(update_fields=['status', 'message', 'duration_ms', 'finished_at'])
            return

        # АТОМАРНЕ ОНОВЛЕННЯ: якщо під час запису станеться помилка, старий розклад залишиться цілим
        with transaction.atomic():
            ScheduleItem.objects.filter(week=job.week).delete()

            items_to_create = [
                ScheduleItem(
                    week=entry['week'],
                    day=entry['day'],
                    period=entry['period'],
                    teacher_id=entry['teacher_id'],
                    subject_id=entry['subject_id'],
                    room_id=entry['room_id'],
                    is_stream=entry['is_stream'],
                )
                for entry in result.solution
            ]
            created_items = ScheduleItem.objects.bulk_create(items_to_create)

            through_model = ScheduleItem.groups.through
            group_links = []
            for item_obj, entry in zip(created_items, result.solution):
                for gid in entry['group_ids']:
                    group_links.append(
                        through_model(scheduleitem_id=item_obj.id, academicgroup_id=gid)
                    )
            if group_links:
                through_model.objects.bulk_create(group_links)

        invalidate_schedule_cache(job.week)

        job.status = GenerationJob.STATUS_SUCCESS
        job.lessons_placed = len(created_items)
        job.duration_ms = result.elapsed_ms
        job.message = f"Розклад успішно згенеровано ({len(created_items)} пар за {result.elapsed_ms} мс)."
        job.finished_at = timezone.now()
        job.save(update_fields=['status', 'lessons_placed', 'duration_ms', 'message', 'finished_at'])

    except Exception as exc:
        job.status = GenerationJob.STATUS_FAILED
        job.message = str(exc)
        job.finished_at = timezone.now()
        job.save(update_fields=['status', 'message', 'finished_at'])
    finally:
        close_old_connections()


try:
    from celery import shared_task

    @shared_task(name='scheduler.generate_schedule')
    def generate_schedule_celery_task(job_id: int) -> None:
        run_generation_job(job_id)
except ImportError:
    generate_schedule_celery_task = None


def dispatch_generation_job(job_id: int) -> str:
    """
    Запускає генерацію без блокування HTTP-потоку.
    Повертає режим виконання: 'sync' | 'celery' | 'thread'.
    """
    if getattr(settings, 'SCHEDULE_SOLVER_SYNC', False):
        run_generation_job(job_id)
        return 'sync'

    if getattr(settings, 'CELERY_BROKER_URL', '') and generate_schedule_celery_task is not None:
        generate_schedule_celery_task.delay(job_id)
        return 'celery'

    # Fallback для локального запуску без Redis: фоновий потік (не блокує HTTP-відповідь)
    worker = threading.Thread(target=run_generation_job, args=(job_id,), daemon=True)
    worker.start()
    return 'thread'
