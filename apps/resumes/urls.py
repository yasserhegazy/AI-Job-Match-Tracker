from django.urls import path

from apps.resumes.api.views import (
    ResumeDefaultView,
    ResumeDetailView,
    ResumeListCreateView,
)

urlpatterns = [
    path("resumes", ResumeListCreateView.as_view(), name="resume-list-create"),
    path("resumes/<uuid:pk>", ResumeDetailView.as_view(), name="resume-detail"),
    path("resumes/<uuid:pk>/set-default", ResumeDefaultView.as_view(), name="resume-set-default"),
]
