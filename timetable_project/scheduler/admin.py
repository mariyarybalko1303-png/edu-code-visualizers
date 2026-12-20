from django.contrib import admin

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


@admin.register(AcademicGroup)
class AcademicGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'faculty', 'student_count')
    search_fields = ('name', 'faculty')


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'user')
    search_fields = ('name', 'department')
    list_filter = ('department',)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('title',)
    search_fields = ('title',)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('number', 'capacity')
    search_fields = ('number',)


@admin.register(TeacherUnavailability)
class TeacherUnavailabilityAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'day', 'period')
    list_filter = ('day', 'teacher')


@admin.register(LessonRequirement)
class LessonRequirementAdmin(admin.ModelAdmin):
    list_display = ('week', 'subject', 'teacher', 'is_stream', 'hours_per_week')
    list_filter = ('week', 'is_stream', 'teacher')
    filter_horizontal = ('groups',)


@admin.register(ScheduleItem)
class ScheduleItemAdmin(admin.ModelAdmin):
    list_display = ('week', 'day', 'period', 'subject', 'teacher', 'room', 'is_stream')
    list_filter = ('week', 'day', 'is_stream', 'room', 'teacher')
    filter_horizontal = ('groups',)


@admin.register(GenerationJob)
class GenerationJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'week', 'status', 'lessons_placed', 'duration_ms', 'created_by', 'created_at')
    list_filter = ('status', 'week')
    readonly_fields = ('created_at', 'finished_at', 'duration_ms', 'lessons_placed')
