from django.db import models


class OAuthProvider(models.TextChoices):
    GOOGLE = "google", "Google"
    GITHUB = "github", "GitHub"
    LINKEDIN = "linkedin", "LinkedIn"


class ParseStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class SyncStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class SyncType(models.TextChoices):
    REPOSITORIES = "repositories", "Repositories"
    PROFILE = "profile", "Profile"


class AnalysisStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PROCESSING = "processing", "Processing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class GapSeverity(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"


class GenerationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    GENERATING = "generating", "Generating"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class SectionType(models.TextChoices):
    SUMMARY = "summary", "Summary"
    EXPERIENCE = "experience", "Experience"
    SKILLS = "skills", "Skills"
    EDUCATION = "education", "Education"
    PROJECTS = "projects", "Projects"


class ChangeType(models.TextChoices):
    ADDED = "added", "Added"
    MODIFIED = "modified", "Modified"
    REMOVED = "removed", "Removed"


class CoverLetterTone(models.TextChoices):
    PROFESSIONAL = "professional", "Professional"
    ENTHUSIASTIC = "enthusiastic", "Enthusiastic"
    TECHNICAL = "technical", "Technical"
    CONVERSATIONAL = "conversational", "Conversational"


class ApplicationStatus(models.TextChoices):
    SAVED = "saved", "Saved"
    APPLIED = "applied", "Applied"
    SCREENING = "screening", "Screening"
    INTERVIEWING = "interviewing", "Interviewing"
    OFFER = "offer", "Offer"
    ACCEPTED = "accepted", "Accepted"
    REJECTED = "rejected", "Rejected"
    WITHDRAWN = "withdrawn", "Withdrawn"


class EventType(models.TextChoices):
    STATUS_CHANGE = "status_change", "Status Change"
    NOTE_ADDED = "note_added", "Note Added"
    REMINDER = "reminder", "Reminder"
    DOCUMENT_ATTACHED = "document_attached", "Document Attached"


class NoteType(models.TextChoices):
    GENERAL = "general", "General"
    FEEDBACK = "feedback", "Feedback"
    INTERVIEW = "interview", "Interview"
    PREP = "prep", "Prep"
    FOLLOW_UP = "follow_up", "Follow Up"
