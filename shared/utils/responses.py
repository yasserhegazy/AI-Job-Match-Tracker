from rest_framework import status
from rest_framework.response import Response


def success_response(data=None, status_code=status.HTTP_200_OK):
    return Response(data, status=status_code)


def created_response(data=None):
    return Response(data, status=status.HTTP_201_CREATED)


def no_content_response():
    return Response(status=status.HTTP_204_NO_CONTENT)


def accepted_response(data=None):
    return Response(data, status=status.HTTP_202_ACCEPTED)
