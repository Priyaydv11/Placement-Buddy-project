from django.urls import path

from . import views_auth, views_resume

urlpatterns = [
    path("auth/register", views_auth.register),
    path("auth/login", views_auth.login),
    path("resume/upload", views_resume.upload),
    path("resume/my", views_resume.my_resumes),
    path("resume/analyze/<str:resume_id>", views_resume.analyze),
    path("resume/analysis/<str:analysis_id>", views_resume.get_analysis),
    path("resume/match", views_resume.match),
]
