from django.urls import path

from apps.generation.api.views import (
    CoverLetterDetailView,
    CoverLetterListView,
    JobCoverLetterCreateView,
    JobResumeVersionCreateView,
    ResumeVersionDetailView,
    ResumeVersionListView,
    ResumeVersionSectionDetailView,
    ResumeVersionSectionsView,
)

urlpatterns = [
    # Resume versions
    path(
        "resume-versions/",
        ResumeVersionListView.as_view(),
        name="resume-version-list",
    ),
    path(
        "jobs/<uuid:job_id>/resume-versions",
        JobResumeVersionCreateView.as_view(),
        name="job-resume-version-create",
    ),
    path(
        "resume-versions/<uuid:version_id>",
        ResumeVersionDetailView.as_view(),
        name="resume-version-detail",
    ),
    path(
        "resume-versions/<uuid:version_id>/sections",
        ResumeVersionSectionsView.as_view(),
        name="resume-version-sections",
    ),
    path(
        "resume-versions/<uuid:version_id>/sections/<uuid:section_id>",
        ResumeVersionSectionDetailView.as_view(),
        name="resume-version-section-detail",
    ),
    # Cover letters
    path(
        "cover-letters/",
        CoverLetterListView.as_view(),
        name="cover-letter-list",
    ),
    path(
        "jobs/<uuid:job_id>/cover-letters",
        JobCoverLetterCreateView.as_view(),
        name="job-cover-letter-create",
    ),
    path(
        "cover-letters/<uuid:letter_id>",
        CoverLetterDetailView.as_view(),
        name="cover-letter-detail",
    ),
]
