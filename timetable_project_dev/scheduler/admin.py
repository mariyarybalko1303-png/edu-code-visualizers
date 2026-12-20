from django.contrib import admin

from .models import (
    LessonRequirement,
    Room,
    ScheduleItem,
    Student,
    Subject,
    Teacher,
    TeacherUnavailability,
)


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('name', 'department', 'user')
    search_fields = ('name', 'department')


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'faculty', 'course', 'group_name', 'user')
    list_filter = ('faculty', 'course', 'group_name')
    search_fields = ('full_name', 'group_name')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_elective', 'level', 'specialty')
    list_filter = ('is_elective', 'level')
    filter_horizontal = ('students',)


admin.site.register(Room)
admin.site.register(TeacherUnavailability)
admin.site.register(LessonRequirement)
admin.site.register(ScheduleItem)
