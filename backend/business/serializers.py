from rest_framework import serializers

from .models import Business, ChecklistItem

UF_CODES = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
}


class BusinessSerializer(serializers.ModelSerializer):
    sector_label = serializers.CharField(source="get_sector_display", read_only=True)

    class Meta:
        model = Business
        fields = (
            "id", "name", "sector", "sector_label", "street", "city", "state", "postal_code",
            "latitude", "longitude", "team_size",
            "has_floor_stock", "has_freezers", "has_machines", "has_glass_front",
        )
        read_only_fields = ("id", "sector_label")
        extra_kwargs = {
            # limites aproximados do Brasil
            "latitude": {"min_value": -34, "max_value": 6},
            "longitude": {"min_value": -74, "max_value": -28},
        }

    def validate_state(self, value):
        value = value.strip().upper()
        if value not in UF_CODES:
            raise serializers.ValidationError("Informe a sigla do estado (ex.: SC).")
        return value

    def validate_team_size(self, value):
        if not 1 <= value <= 200:
            raise serializers.ValidationError("Informe entre 1 e 200 pessoas.")
        return value


class ChecklistItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChecklistItem
        fields = ("id", "code", "priority", "title", "description", "done", "done_at")
        read_only_fields = ("id", "code", "priority", "title", "description", "done_at")
