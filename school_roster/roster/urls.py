from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('accounts/login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(template_name='registration/logout.html'), name='logout'),

    path('teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/enter-marks/<int:assignment_id>/', views.enter_marks, name='enter_marks'),

    path('roster/<int:class_id>/', views.view_roster, name='view_roster'),
    path('roster/<int:class_id>/excel/', views.download_excel, name='download_excel'),
    path('roster/<int:class_id>/pdf/', views.download_pdf, name='download_pdf'),
    path('roster/<int:class_id>/send/<str:office_type>/', views.send_to_office, name='send_to_office'),
]