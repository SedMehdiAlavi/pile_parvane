from rest_framework import serializers

from operations.models import Instructor, Room, Service


class ServiceSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = (
            "id",
            "title",
            "capacity",
            "is_active",
        )


class RoomSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = (
            "id",
            "title",
            "capacity",
            "is_active",
        )


class InstructorSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Instructor
        fields = (
            "id",
            "full_name",
            "mobile",
            "is_active",
        )