from rest_framework import serializers


# ---------------------------------------------------------------------------
# Nested / reusable serializers
# ---------------------------------------------------------------------------


class RecentActivitySerializer(serializers.Serializer):
    type = serializers.CharField()
    description = serializers.CharField()
    timestamp = serializers.DateTimeField()
    resourceId = serializers.CharField(source="resource_id")
    resourceType = serializers.CharField(source="resource_type")


class ApplicationsByStatusSerializer(serializers.Serializer):
    """Dynamic key-value serializer for status counts."""

    def to_representation(self, instance):
        return instance


# ---------------------------------------------------------------------------
# Dashboard Overview
# ---------------------------------------------------------------------------


class DashboardOverviewSerializer(serializers.Serializer):
    totalApplications = serializers.IntegerField(source="total_applications")
    activeApplications = serializers.IntegerField(source="active_applications")
    averageMatchScore = serializers.FloatField(
        source="average_match_score", allow_null=True
    )
    totalJobsTracked = serializers.IntegerField(source="total_jobs_tracked")
    resumeVersionsGenerated = serializers.IntegerField(
        source="resume_versions_generated"
    )
    coverLettersGenerated = serializers.IntegerField(source="cover_letters_generated")
    topMatchScore = serializers.FloatField(source="top_match_score", allow_null=True)
    applicationsByStatus = ApplicationsByStatusSerializer(
        source="applications_by_status"
    )
    recentActivity = RecentActivitySerializer(
        source="recent_activity", many=True
    )


# ---------------------------------------------------------------------------
# Skill Gap Trends
# ---------------------------------------------------------------------------


class SkillGapTrendItemSerializer(serializers.Serializer):
    skillName = serializers.CharField(source="skill_name")
    gapCount = serializers.IntegerField(source="gap_count")
    averageSeverity = serializers.CharField(source="average_severity")
    firstSeen = serializers.DateTimeField(source="first_seen")
    lastSeen = serializers.DateTimeField(source="last_seen")


class SkillGapTrendsSerializer(serializers.Serializer):
    trends = SkillGapTrendItemSerializer(many=True)
    totalGapsIdentified = serializers.IntegerField(source="total_gaps_identified")
    mostCommonGaps = serializers.ListField(
        child=serializers.CharField(), source="most_common_gaps"
    )


# ---------------------------------------------------------------------------
# Resume Insights
# ---------------------------------------------------------------------------


class ResumeInsightsSerializer(serializers.Serializer):
    totalBaseResumes = serializers.IntegerField(source="total_base_resumes")
    totalVersions = serializers.IntegerField(source="total_versions")
    averageAtsScore = serializers.IntegerField(
        source="average_ats_score", allow_null=True
    )
    bestAtsScore = serializers.IntegerField(
        source="best_ats_score", allow_null=True
    )
    versionsPerJob = serializers.FloatField(source="versions_per_job")
    mostTailoredSections = serializers.ListField(
        child=serializers.CharField(), source="most_tailored_sections"
    )


# ---------------------------------------------------------------------------
# Pipeline Stats
# ---------------------------------------------------------------------------


class ConversionRatesSerializer(serializers.Serializer):
    savedToApplied = serializers.FloatField(source="saved_to_applied")
    appliedToInterview = serializers.FloatField(source="applied_to_interview")
    interviewToOffer = serializers.FloatField(source="interview_to_offer")


class AverageTimeInStageSerializer(serializers.Serializer):
    """Dynamic key-value serializer for stage durations."""

    def to_representation(self, instance):
        return instance


class WeeklyApplicationSerializer(serializers.Serializer):
    week = serializers.CharField()
    count = serializers.IntegerField()


class PipelineStatsSerializer(serializers.Serializer):
    totalInPipeline = serializers.IntegerField(source="total_in_pipeline")
    conversionRates = ConversionRatesSerializer(source="conversion_rates")
    averageTimeInStage = AverageTimeInStageSerializer(
        source="average_time_in_stage"
    )
    weeklyApplications = WeeklyApplicationSerializer(
        source="weekly_applications", many=True
    )
