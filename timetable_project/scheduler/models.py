from django.conf import settings
from django.db import models
from django.db.models import Q

WEEK_CHOICES = [
    (1, "1 тиждень (Чисельник)"),
    (2, "2 тиждень (Знаменник)"),
]

DAY_CHOICES = [
    ("Monday", "Понеділок"),
    ("Tuesday", "Вівторок"),
    ("Wednesday", "Середа"),
    ("Thursday", "Четвер"),
    ("Friday", "П'ятниця"),
]


class AcademicGroup(models.Model):
    """Нормалізована сутність академічної групи замість рядка через кому."""
    name = models.CharField("Назва групи", max_length=50, unique=True)
    faculty = models.CharField("Факультет / Інститут", max_length=120, blank=True, default="")
    student_count = models.PositiveSmallIntegerField("Кількість студентів", default=25)

    class Meta:
        ordering = ['name']
        verbose_name = "Академічна група"
        verbose_name_plural = "Академічні групи"

    def __str__(self):
        return self.name


class Teacher(models.Model):
    name = models.CharField("ПІБ викладача", max_length=150, unique=True)
    department = models.CharField("Кафедра", max_length=100, blank=True, default="ІПЗ / КН")
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="teacher_profile",
        verbose_name="Обліковий запис",
    )

    class Meta:
        ordering = ['name']
        verbose_name = "Викладач"
        verbose_name_plural = "Викладачі"

    def __str__(self):
        return self.name


class Subject(models.Model):
    title = models.CharField("Назва дисципліни", max_length=200, unique=True)

    class Meta:
        ordering = ['title']
        verbose_name = "Дисципліна"
        verbose_name_plural = "Дисципліни"

    def __str__(self):
        return self.title


class Room(models.Model):
    number = models.CharField("Номер аудиторії", max_length=20, unique=True)
    capacity = models.PositiveIntegerField("Місткість", default=30)

    class Meta:
        ordering = ['number']
        verbose_name = "Аудиторія"
        verbose_name_plural = "Аудиторії"

    def __str__(self):
        return f"ауд. {self.number} ({self.capacity} місць)"


class TeacherUnavailability(models.Model):
    """Обмеження зайнятості викладача."""
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name="unavailabilities",
        verbose_name="Викладач",
    )
    day = models.CharField("День", max_length=20, choices=DAY_CHOICES)
    period = models.PositiveSmallIntegerField("Пара (0 = увесь день)", default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['teacher', 'day', 'period'],
                name='unique_teacher_unavailability',
            ),
        ]
        verbose_name = "Недоступність викладача"
        verbose_name_plural = "Недоступність викладачів"

    def __str__(self):
        p_str = "увесь день" if self.period == 0 else f"{self.period} пара"
        return f"{self.teacher.name} — {self.get_day_display()} ({p_str})"


class LessonRequirement(models.Model):
    """Вимоги навантаження для автогенератора CSP."""
    week = models.PositiveSmallIntegerField("Тиждень", choices=WEEK_CHOICES, default=1)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, verbose_name="Дисципліна")
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, verbose_name="Викладач")
    groups = models.ManyToManyField(
        AcademicGroup,
        related_name="lesson_requirements",
        verbose_name="Академічні групи",
    )
    is_stream = models.BooleanField("Потокова лекція", default=False)
    hours_per_week = models.PositiveSmallIntegerField("Кількість пар", default=1)

    class Meta:
        verbose_name = "Вимога навантаження"
        verbose_name_plural = "Вимоги навантаження"

    def groups_display(self) -> str:
        return ", ".join(g.name for g in self.groups.all())

    def total_students(self) -> int:
        return sum(g.student_count for g in self.groups.all())

    def __str__(self):
        stream_tag = " [ПОТОКОВА]" if self.is_stream else ""
        return f"{self.subject} — {self.teacher}{stream_tag} [{self.hours_per_week} пар]"


class ScheduleItem(models.Model):
    """Окрема пара в розкладі. В один слот (week, day, period) може бути багато паралельних пар для різних груп/викладачів/аудиторій."""
    week = models.PositiveSmallIntegerField("Тиждень", choices=WEEK_CHOICES, default=1, db_index=True)
    day = models.CharField("День тижня", max_length=20, choices=DAY_CHOICES, db_index=True)
    period = models.PositiveSmallIntegerField("Номер пари", db_index=True)
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, verbose_name="Викладач")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, verbose_name="Дисципліна")
    room = models.ForeignKey(
        Room,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Аудиторія",
    )
    groups = models.ManyToManyField(
        AcademicGroup,
        related_name="schedule_items",
        verbose_name="Академічні групи",
    )
    is_stream = models.BooleanField("Потокова лекція", default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['week', 'day', 'period', 'teacher'],
                name='unique_teacher_per_slot',
            ),
            models.UniqueConstraint(
                fields=['week', 'day', 'period', 'room'],
                condition=Q(room__isnull=False),
                name='unique_room_per_slot',
            ),
        ]
        indexes = [
            models.Index(fields=['week', 'day', 'period'], name='idx_slot_lookup'),
        ]
        ordering = ['week', 'day', 'period', 'id']
        verbose_name = "Запис розкладу"
        verbose_name_plural = "Розклад занять"

    def groups_display(self) -> str:
        return ", ".join(g.name for g in self.groups.all())

    def __str__(self):
        room_str = f" ({self.room.number})" if self.room else ""
        return f"{self.week} тижд. | {self.day} | {self.period} пара: {self.subject} [{self.teacher}]{room_str}"


class GenerationJob(models.Model):
    """Статус асинхронної задачі автогенерації розкладу (Celery або фоновий потік)."""
    STATUS_PENDING = 'pending'
    STATUS_RUNNING = 'running'
    STATUS_SUCCESS = 'success'
    STATUS_FAILED = 'failed'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'У черзі'),
        (STATUS_RUNNING, 'Виконується'),
        (STATUS_SUCCESS, 'Завершено'),
        (STATUS_FAILED, 'Помилка'),
    ]

    week = models.PositiveSmallIntegerField("Тиждень", choices=WEEK_CHOICES)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    message = models.TextField("Результат / Повідомлення", blank=True, default="")
    lessons_placed = models.PositiveIntegerField("Розставлено пар", default=0)
    duration_ms = models.PositiveIntegerField("Тривалість (мс)", default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Ініціатор",
    )
    created_at = models.DateTimeField("Створено", auto_now_add=True)
    finished_at = models.DateTimeField("Завершено", null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Задача генерації"
        verbose_name_plural = "Задачі генерації"

    def __str__(self):
        return f"Job #{self.id} (тиждень {self.week}) — {self.get_status_display()}"
