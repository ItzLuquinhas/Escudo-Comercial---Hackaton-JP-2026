from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from billing.plans import require_feature
from business.access import get_business

from .geo import haversine_km
from .models import Partner

LOCAL_KINDS = {"generator", "cold_room"}
MAX_KM = 150


def _serialize(p, distance):
    return {
        "id": p.id, "kind": p.kind, "name": p.name, "phone": p.phone, "whatsapp": p.whatsapp,
        "city": p.city, "state": p.state, "description": p.description,
        "featured": p.featured, "demo": p.demo,
        "distance_km": round(distance, 1) if distance is not None else None,
    }


class PartnerListView(APIView):
    def get(self, request):
        kind = request.query_params.get("kind", "")
        if kind not in Partner.Kind.values:
            return Response({"detail": "Tipo de parceiro inválido."}, status=status.HTTP_400_BAD_REQUEST)

        business = None
        if kind in LOCAL_KINDS:
            require_feature(request.user, "partners_network")
            business = get_business(request)

        rows = []
        for p in Partner.objects.filter(active=True, kind=kind):
            distance = None
            if business and business.latitude is not None and p.latitude is not None:
                distance = haversine_km(float(business.latitude), float(business.longitude),
                                        float(p.latitude), float(p.longitude))
            if business:
                near = distance <= MAX_KM if distance is not None else p.state == business.state
                if not near:
                    continue
            rows.append((p, distance))

        # Destaque (patrocinado) primeiro, depois o mais próximo. O front mostra o selo "Destaque".
        rows.sort(key=lambda r: (not r[0].featured, r[1] if r[1] is not None else 1e9, r[0].name))
        return Response([_serialize(p, d) for p, d in rows[:12]])
