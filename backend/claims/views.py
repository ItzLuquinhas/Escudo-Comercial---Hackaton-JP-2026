import hashlib

from django.core.files.base import ContentFile
from django.db.models import F
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from business.models import Business
from core.audit import client_ip
from core.audit import audit
from core.models import AuditLog
from directory.models import Partner
from evidence.models import Evidence
from evidence.service import build_business_report

from . import adapters, sharing
from .models import ClaimSubmission

KIND_FOR_PARTNER = {"insurer": "insurance", "credit": "credit"}


def _int(value):
    """Converte para int ou devolve None (evita erro 500 com ids malformados)."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _item(c):
    return {
        "id": c.id, "kind": c.kind, "kind_label": c.get_kind_display(), "status": c.status,
        "protocol": c.protocol, "partner": c.partner.name if c.partner else "(parceiro removido)",
        "items_count": c.items_count, "total_value": str(c.total_value), "created_at": c.created_at,
        "response_note": c.response_note, "access_count": c.access_count,
    }


class ClaimListCreateView(APIView):
    def get_throttles(self):
        if self.request.method == "POST":
            self.throttle_scope = "claims"
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def get(self, request):
        qs = ClaimSubmission.objects.filter(business__owner=request.user).select_related("partner")[:50]
        return Response([_item(c) for c in qs])

    def post(self, request):
        business = get_object_or_404(Business, pk=_int(request.data.get("business")), owner=request.user)
        partner = get_object_or_404(Partner, pk=_int(request.data.get("partner")), active=True,
                                    kind__in=list(KIND_FOR_PARTNER))
        if request.data.get("consent") is not True:
            return Response({"detail": "É preciso autorizar o compartilhamento dos dados com o parceiro.",
                             "code": "consent_required"}, status=status.HTTP_400_BAD_REQUEST)
        note = str(request.data.get("note", "")).strip()[:500]
        if not Evidence.objects.filter(business=business).exists():
            return Response({"detail": "Registre ao menos uma foto antes de enviar o dossiê.", "code": "no_evidence"},
                            status=status.HTTP_400_BAD_REQUEST)

        pdf, count, total = build_business_report(business)
        digest = hashlib.sha256(pdf).hexdigest()
        kind = KIND_FOR_PARTNER[partner.kind]
        submission = ClaimSubmission(business=business, partner=partner, kind=kind, note=note, consent_at=timezone.now(),
                                     report_sha256=digest, items_count=count, total_value=total)
        submission.report.save("laudo.pdf", ContentFile(pdf), save=False)
        submission.save()

        summary = {
            "kind": kind, "kind_label": submission.get_kind_display(),
            "business": {"name": business.name, "sector": business.get_sector_display(),
                         "city": business.city, "state": business.state},
            "requester": {"name": business.owner.full_name, "email": business.owner.email},
            "note": note,
            "totals": {"items": count, "estimated_value": str(total)},
            "report_url": sharing.report_url(submission), "report_sha256": digest,
            "consent_at": submission.consent_at.isoformat(), "protocol_hint": f"ESC-{submission.pk}",
        }
        result = adapters.deliver(partner, summary)
        submission.status = "sent" if result.ok else "failed"
        submission.protocol = result.protocol
        submission.response_note = result.note[:300]
        submission.save(update_fields=["status", "protocol", "response_note"])
        audit(request, "claim_sent" if result.ok else "claim_failed", f"claim:{submission.pk}")

        if not result.ok:
            return Response({"detail": f"Não conseguimos entregar ao parceiro. {result.note}",
                             "code": "delivery_failed"}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(_item(submission), status=status.HTTP_201_CREATED)


class ShareReportView(APIView):
    """Link assinado para o parceiro baixar o PDF (72 h). Cada acesso é contado e auditado."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "share"

    def get(self, request, token):
        try:
            pk = sharing.read_token(token)
        except Exception:  # assinatura inválida ou expirada
            raise Http404
        submission = get_object_or_404(ClaimSubmission, pk=pk)
        ClaimSubmission.objects.filter(pk=pk).update(access_count=F("access_count") + 1, last_access_at=timezone.now())
        AuditLog.objects.create(user=None, action="claim_report_accessed", target=f"claim:{pk}", ip=client_ip(request))
        response = FileResponse(submission.report.open("rb"), content_type="application/pdf")
        response["Content-Disposition"] = 'inline; filename="laudo-escudo-comercial.pdf"'
        response["Cache-Control"] = "no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response
