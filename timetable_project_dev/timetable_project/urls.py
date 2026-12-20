from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from scheduler import views_admin, views_common, views_student, views_teacher

urlpatterns = [
    # --- Авторизація та маршрутизація за ролями ---
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('portal/', views_common.role_portal_redirect, name='role_portal'),
    path('', views_common.role_portal_redirect, name='home'),

    # --- 1. ФУНКЦІОНАЛ АДМІНІСТРАТОРА (scheduler/views_admin.py) ---
    path('portal/admin/', views_admin.schedule_dashboard, name='schedule'),
    path('import/', views_admin.import_schedule_view, name='import_schedule'),
    path('students/', views_admin.students_view, name='students_list'),
    path('teachers/', views_admin.teachers_view, name='teachers_list'),
    path('time-table/selective/bachelor/', views_admin.selective_bachelor_view, name='selective_bachelor'),
    path('time-table/selective/master/', views_admin.selective_master_view, name='selective_master'),
    path('time-table/selective/postgraduate/', views_admin.selective_postgraduate_view, name='selective_postgraduate'),
    path('time-table/selective/subject/<int:subject_id>/students/', views_admin.subject_students_view, name='subject_students'),

    # --- 2. ФУНКЦІОНАЛ ВИКЛАДАЧА (scheduler/views_teacher.py) ---
    path('portal/teacher/', views_teacher.teacher_portal_view, name='teacher_portal'),
    path('teacher/', views_teacher.teacher_portal_view, name='teacher_portal_short'),
    path('portal/teacher/export/', views_teacher.teacher_export_excel, name='teacher_export_excel'),
    path('time-table/teacher/', views_teacher.public_teacher_timetable_view, name='public_teacher_timetable'),
    path('api/teacher-filters/', views_teacher.teacher_filters_api, name='teacher_filters_api'),

    # --- 3. ФУНКЦІОНАЛ СТУДЕНТА (scheduler/views_student.py) ---
    path('portal/student/', views_student.student_portal_view, name='student_portal'),
    path('student/', views_student.student_portal_view, name='student_portal_short'),
    path('time-table/student/', views_student.public_student_timetable_view, name='public_student_timetable'),
    path('api/student-filters/', views_student.student_filters_api, name='student_filters_api'),
    path('students/<int:student_id>/schedule/', views_student.student_schedule_view, name='student_schedule'),

    # --- Експорт Excel (scheduler/views_common.py) ---
    path('export/', views_common.export_schedule_excel, name='export_schedule'),
    path('export/group/', views_common.export_group_schedule_excel, name='export_group_schedule'),
]
