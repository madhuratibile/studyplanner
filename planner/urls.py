from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('quiz/', views.quiz_page, name='quiz_page'),
    path('logout/', views.logout_view, name='logout'),

    path('task/complete/<int:task_id>/', views.complete_task, name='complete_task'),
    path('task/delete/<int:task_id>/', views.delete_task, name='delete_task'),
    path('subject/delete/<int:subject_id>/', views.delete_subject, name='delete_subject'),
    path('note/delete/<int:note_id>/', views.delete_note, name='delete_note'),
    path("upload-pdf/", views.upload_pdf, name="upload_pdf"),
    path('pdf/delete/<int:pdf_id>/', views.delete_pdf, name='delete_pdf'),
]
