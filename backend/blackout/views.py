from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from billing.plans import require_feature
from business.access import get_business
from core.audit import audit

from .models import Equipment, OutageSession
from .reference import NOTE, equipment_state, safe_hours

MAX_EQUIPMENT = 30


def _clean(data):
    name = str(data.get("name", "")).strip()
    kind = data.get("kind")
    fill = data.get("fill", "full")
    content = str(data.get("content", "")).strip()
    errors = {}
    if not 1 <= len(name) <= 80:
        errors["name"] = ["Informe o nome do equipamento (até 80 caracteres)."]
    if kind not in Equipment.Kind.values:
        errors["kind"] = ["Escolha geladeira ou freezer."]
    if fill not in Equipment.Fill.values:
        errors["fill"] = ["Escolha o nível de enchimento."]
    if len(content) > 120:
        errors["content"] = ["Use até 120 caracteres."]
    return {"name": name, "kind": kind, "fill": fill, "content": content}, errors


def _equipment_dict(e):
    return {"id": e.id, "name": e.name, "kind": e.kind, "kind_label": e.get_kind_display(), "fill": e.fill,
            "fill_label": e.get_fill_display(), "content": e.content, "safe_hours": safe_hours(e.kind, e.fill)}


class EquipmentListView(APIView):
    def get(self, request):
        require_feature(request.user, "blackout")
        business = get_business(request)
        return Response([_equipment_dict(e) for e in business.equipment.all()])

    def post(self, request):
        require_feature(request.user, "blackout")
        business = get_business(request)
        if business.equipment.count() >= MAX_EQUIPMENT:
            return Response({"detail": f"Limite de {MAX_EQUIPMENT} equipamentos por estabelecimento."},
                            status=status.HTTP_400_BAD_REQUEST)
        data, errors = _clean(request.data)
        if errors:
            return Response(errors, status=status.HTTP_400_BAD_REQUEST)
        equipment = Equipment.objects.create(business=business, **data)
        return Response(_equipment_dict(equipment), status=status.HTTP_201_CREATED)


class EquipmentDetailView(APIView):
    def put(self, request, pk):
        require_feature(request.user, "blackout")
        equipment = get_object_or_404(Equipment, pk=pk, business__owner=request.user)
        data, errors = _clean(request.data)
        if errors:
            return Response(errors, status=status.HTTP_400_BAD_REQUEST)
        for key, value in data.items():
            setattr(equipment, key, value)
        equipment.save()
        return Response(_equipment_dict(equipment))

    def delete(self, request, pk):
        require_feature(request.user, "blackout")
        get_object_or_404(Equipment, pk=pk, business__owner=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


def _status_payload(business):
    session = business.outages.filter(ended_at__isnull=True).first()
    now = timezone.now()
    items = []
    for e in business.equipment.all():
        item = _equipment_dict(e)
        if session:
            item.update(equipment_state(e.kind, e.fill, session.started_at, now))
        items.append(item)
    return {
        "active": session is not None,
        "started_at": int(session.started_at.timestamp()) if session else None,
        "equipment": items,
        "note": NOTE,
    }


class StatusView(APIView):
    def get(self, request):
        require_feature(request.user, "blackout")
        return Response(_status_payload(get_business(request)))


class StartView(APIView):
    def post(self, request):
        require_feature(request.user, "blackout")
        business = get_business(request)
        if not business.outages.filter(ended_at__isnull=True).exists():
            OutageSession.objects.create(business=business, started_at=timezone.now())
            audit(request, "outage_started", f"business:{business.pk}")
        return Response(_status_payload(business))


class EndView(APIView):
    def post(self, request):
        require_feature(request.user, "blackout")
        business = get_business(request)
        session = business.outages.filter(ended_at__isnull=True).first()
        if session is None:
            return Response({"detail": "Nenhum apagão em andamento."}, status=status.HTTP_400_BAD_REQUEST)
        session.ended_at = timezone.now()
        session.save(update_fields=["ended_at"])
        audit(request, "outage_ended", f"business:{business.pk}")
        return Response(_status_payload(business))
