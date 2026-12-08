from rest_framework import serializers

from apps.core.serializers import ModelCleanSerializerMixin

from .models import Equipe


class EquipeSerializer(ModelCleanSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = Equipe
        fields = ("id", "nom", "ville")
