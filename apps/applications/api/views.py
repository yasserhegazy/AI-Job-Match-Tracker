from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.applications.api.serializers import (
    ApplicationCreateSerializer,
    ApplicationDetailSerializer,
    ApplicationListSerializer,
    ApplicationUpdateSerializer,
    EventSerializer,
    NoteCreateSerializer,
    NoteSerializer,
    NoteUpdateSerializer,
    StatusHistorySerializer,
)
from apps.applications.selectors.application_queries import (
    get_application_detail,
    get_events,
    get_history,
    get_note_by_id,
    get_notes,
    get_user_applications,
)
from apps.applications.services.create_application import create_application
from apps.applications.services.manage_application import archive_application, update_application
from apps.applications.services.manage_notes import add_note, delete_note, update_note
from shared.utils.responses import created_response, no_content_response, success_response


class ApplicationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        status_filter = request.query_params.get("status", "")
        search_query = request.query_params.get("q", "")
        is_archived = request.query_params.get("isArchived", "false").lower() == "true"
        page = int(request.query_params.get("page", 1))
        page_size = int(request.query_params.get("pageSize", 20))

        applications, total_count = get_user_applications(
            user=request.user,
            status_filter=status_filter,
            search_query=search_query,
            is_archived=is_archived,
            page=page,
            page_size=page_size,
        )
        serializer = ApplicationListSerializer(applications, many=True)
        return success_response({
            "results": serializer.data,
            "count": total_count,
            "page": page,
            "pageSize": page_size,
        })

    def post(self, request):
        serializer = ApplicationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = create_application(
            user=request.user,
            job_posting_id=serializer.validated_data["jobPostingId"],
            status=serializer.validated_data.get("status", "saved"),
        )
        response_serializer = ApplicationDetailSerializer(application)
        return created_response(response_serializer.data)


class ApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_application(self, request, pk):
        application = get_application_detail(request.user, pk)
        if not application:
            raise NotFound("Application not found.")
        return application

    def get(self, request, pk):
        application = self._get_application(request, pk)
        serializer = ApplicationDetailSerializer(application)
        return success_response(serializer.data)

    def patch(self, request, pk):
        application = self._get_application(request, pk)
        serializer = ApplicationUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = update_application(application, serializer.validated_data)
        response_serializer = ApplicationDetailSerializer(application)
        return success_response(response_serializer.data)

    def delete(self, request, pk):
        application = self._get_application(request, pk)
        archive_application(application)
        return no_content_response()


class ApplicationNoteListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_application(self, request, application_pk):
        application = get_application_detail(request.user, application_pk)
        if not application:
            raise NotFound("Application not found.")
        return application

    def get(self, request, application_pk):
        application = self._get_application(request, application_pk)
        notes = get_notes(application)
        serializer = NoteSerializer(notes, many=True)
        return success_response(serializer.data)

    def post(self, request, application_pk):
        application = self._get_application(request, application_pk)
        serializer = NoteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        note = add_note(
            application=application,
            content=serializer.validated_data["content"],
            note_type=serializer.validated_data.get("noteType", "general"),
        )
        response_serializer = NoteSerializer(note)
        return created_response(response_serializer.data)


class ApplicationNoteDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_note(self, request, application_pk, pk):
        application = get_application_detail(request.user, application_pk)
        if not application:
            raise NotFound("Application not found.")
        note = get_note_by_id(application, pk)
        if not note:
            raise NotFound("Note not found.")
        return note

    def patch(self, request, application_pk, pk):
        note = self._get_note(request, application_pk, pk)
        serializer = NoteUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        note = update_note(note, serializer.validated_data)
        response_serializer = NoteSerializer(note)
        return success_response(response_serializer.data)

    def delete(self, request, application_pk, pk):
        note = self._get_note(request, application_pk, pk)
        delete_note(note)
        return no_content_response()


class ApplicationEventListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, application_pk):
        application = get_application_detail(request.user, application_pk)
        if not application:
            raise NotFound("Application not found.")
        events = get_events(application)
        serializer = EventSerializer(events, many=True)
        return success_response(serializer.data)


class ApplicationHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, application_pk):
        application = get_application_detail(request.user, application_pk)
        if not application:
            raise NotFound("Application not found.")
        history = get_history(application)
        serializer = StatusHistorySerializer(history, many=True)
        return success_response(serializer.data)
