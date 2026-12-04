import io
from decimal import Decimal, InvalidOperation

from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from billing.plans import PaymentRequired, limits
from business.access import get_business
from core.audit import audit

from .images import make_thumb, process_image
from .models import Evidence
from .service import build_business_report


def _item(e):
    return {
        "id": e.id, "category": e.category, "category_label": e.get_category_display(), "title": e.title,
        "estimated_value": str(e.estimated_value), "note": e.note, "sha256": e.sha256,
        "latitude": e.latitude, "longitude": e.longitude, "created_at": e.created_at,
        "width": e.width, "height": e.height,
    }


def _coord(value, low, high, label):
    if value in (None, ""):
        return None
    try:
        number = Decimal(str(value)).quantize(Decimal("0.000001"))
    except InvalidOperation:
        raise ValueError(f"{label} inválida.")
    if not low <= number <= high:
        raise ValueError(f"{label} fora do intervalo permitido.")
    return number


class EvidenceListCreateView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_throttles(self):
        if self.request.method == "POST":
            throttle = ScopedRateThrottle()
            self.throttle_scope = "upload"
            return [throttle]
        return super().get_throttles()

    def get(self, request):
        business = get_business(request)
        qs = Evidence.objects.filter(business=business)
        total = sum((e.estimated_value for e in qs), Decimal("0"))
        return Response({
            "items": [_item(e) for e in qs],
            "total_value": str(total),
            "count": qs.count(),
            "limit": limits(request.user)["max_evidence"],
            "used": Evidence.objects.filter(business__owner=request.user).count(),
        })

    def post(self, request):
        business = get_business(request)
        cap = limits(request.user)["max_evidence"]
        if cap is not None and Evidence.objects.filter(business__owner=request.user).count() >= cap:
            raise PaymentRequired("evidence_unlimited",
                                  f"O plano gratuito guarda até {cap} fotos. Assine o Pro para registros ilimitados.")

        upload = request.FILES.get("image")
        if upload is None:
            return Response({"image": ["Escolha uma foto."]}, status=status.HTTP_400_BAD_REQUEST)

        title = str(request.data.get("title", "")).strip()
        note = str(request.data.get("note", "")).strip()
        category = request.data.get("category", "stock")
        errors = {}
        if not 1 <= len(title) <= 120:
            errors["title"] = ["Dê um nome ao item (até 120 caracteres)."]
        if len(note) > 300:
            errors["note"] = ["Use até 300 caracteres."]
        if category not in Evidence.Category.values:
            errors["category"] = ["Categoria inválida."]
        try:
            value = Decimal(str(request.data.get("estimated_value") or "0").replace(",", "."))
            if not 0 <= value <= Decimal("10000000"):
                raise InvalidOperation
            value = value.quantize(Decimal("0.01"))
        except InvalidOperation:
            errors["estimated_value"] = ["Informe um valor entre 0 e 10.000.000."]
            value = Decimal("0")
        try:
            lat = _coord(request.data.get("latitude"), Decimal("-34"), Decimal("6"), "Latitude")
            lon = _coord(request.data.get("longitude"), Decimal("-74"), Decimal("-28"), "Longitude")
        except ValueError as exc:
            errors["latitude"] = [str(exc)]
            lat = lon = None
        if errors:
            return Response(errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            data, width, height, digest = process_image(upload.read())
        except ValueError as exc:
            return Response({"image": [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)

        evidence = Evidence(business=business, category=category, title=title, note=note, estimated_value=value,
                            sha256=digest, size_bytes=len(data), width=width, height=height,
                            latitude=lat, longitude=lon)
        evidence.image.save("foto.jpg", io.BytesIO(data), save=False)
        evidence.save()
        audit(request, "evidence_created", f"evidence:{evidence.pk}")
        return Response(_item(evidence), status=status.HTTP_201_CREATED)


class EvidenceDetailView(APIView):
    def delete(self, request, pk):
        evidence = get_object_or_404(Evidence, pk=pk, business__owner=request.user)
        audit(request, "evidence_deleted", f"evidence:{evidence.pk}")
        evidence.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class EvidenceFileView(APIView):
    """Entrega a foto só para o dono (nada é público). ?thumb=1 devolve a miniatura."""

    def get(self, request, pk):
        evidence = get_object_or_404(Evidence, pk=pk, business__owner=request.user)
        if request.query_params.get("thumb"):
            with evidence.image.open("rb") as fh:
                data, _, _ = make_thumb(fh.read())
            response = HttpResponse(data, content_type="image/jpeg")
        else:
            response = FileResponse(evidence.image.open("rb"), content_type="image/jpeg")
        response["Cache-Control"] = "private, max-age=3600"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class ReportView(APIView):
    def get(self, request):
        business = get_business(request)
        pdf, count, _ = build_business_report(business)
        audit(request, "report_generated", f"business:{business.pk}")
        response = HttpResponse(pdf, content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="laudo-escudo-comercial.pdf"'
        response["X-Content-Type-Options"] = "nosniff"
        return response
