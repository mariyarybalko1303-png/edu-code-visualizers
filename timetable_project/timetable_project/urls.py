from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from scheduler.views import (
    api_job_status,
    api_schedule_json,
    export_schedule_excel,
    import_schedule_view,
    schedule_dashboard,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', schedule_dashboard, name='schedule_dashboard'),
    path('import/', import_schedule_view, name='import_schedule'),
    path('export/', export_schedule_excel, name='export_schedule'),
    path('api/schedule/', api_schedule_json, name='api_schedule_json'),
    path('api/jobs/<int:job_id>/', api_job_status, name='api_job_status'),
]
