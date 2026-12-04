from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from business.models import Business, ChecklistItem
from core.audit import audit
from notifications.models import AlertEvent
from notifications.services import notify

from .models import Announcement, Membership, Organization

MIN_GROUP = 3  # só mostra médias com ao menos 3 comerciantes (evita identificar alguém)


def _membership_dict(m):
    o = m.organization
    return {"organization_id": o.id, "name": o.name, "kind": o.kind, "kind_label": o.get_kind_display(),
            "city": o.city, "state": o.state, "role": m.role, "share_stats": m.share_stats}


def _manager_membership(request, pk):
    return get_object_or_404(Membership, user=request.user, organization_id=pk, role="manager")


class MineView(APIView):
    def get(self, request):
        qs = Membership.objects.filter(user=request.user).select_related("organization")
        return Response([_membership_dict(m) for m in qs])


class JoinView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "join"

    def post(self, request):
        code = str(request.data.get("code", "")).strip().upper()
        organization = Organization.objects.filter(invite_code=code).first() if code else None
        if organization is None:
            return Response({"detail": "Código de convite não encontrado."}, status=status.HTTP_404_NOT_FOUND)
        share = request.data.get("share_stats") is True
        membership, created = Membership.objects.get_or_create(
            user=request.user, organization=organization, defaults={"share_stats": share})
        if not created:
            membership.share_stats = share
            membership.save(update_fields=["share_stats"])
        audit(request, "org_joined", f"org:{organization.pk}")
        return Response(_membership_dict(membership), status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class MembershipView(APIView):
    def patch(self, request, pk):
        membership = get_object_or_404(Membership, user=request.user, organization_id=pk)
        share = request.data.get("share_stats")
        if not isinstance(share, bool):
            return Response({"detail": "Informe share_stats como verdadeiro ou falso."}, status=status.HTTP_400_BAD_REQUEST)
        membership.share_stats = share
        membership.save(update_fields=["share_stats"])
        audit(request, "org_share_changed", f"org:{pk}")
        return Response(_membership_dict(membership))

    def delete(self, request, pk):
        Membership.objects.filter(user=request.user, organization_id=pk).delete()
        audit(request, "org_left", f"org:{pk}")
        return Response(status=status.HTTP_204_NO_CONTENT)


class OverviewView(APIView):
    """Painel do gestor: números agregados. Dados individuais só entram se o comerciante autorizou."""

    def get(self, request, pk):
        membership = _manager_membership(request, pk)
        members = Membership.objects.filter(organization=membership.organization, role="member")
        sharing_users = list(members.filter(share_stats=True).values_list("user_id", flat=True))
        data = {
            "organization": membership.organization.name, "invite_code": membership.organization.invite_code,
            "members": members.count(), "sharing": len(sharing_users), "min_group": MIN_GROUP,
            "average_progress": None, "businesses": None, "alerts_last_24h": None,
        }
        if len(sharing_users) >= MIN_GROUP:
            businesses = Business.objects.filter(owner_id__in=sharing_users)
            items = ChecklistItem.objects.filter(business__in=businesses)
            total = items.count()
            data["businesses"] = businesses.count()
            data["average_progress"] = round(items.filter(done=True).count() * 100 / total) if total else 0
            data["alerts_last_24h"] = (AlertEvent.objects.filter(business__in=businesses,
                                                                created_at__gte=timezone.now() - timedelta(hours=24))
                                       .values("business_id").annotate(n=Count("id")).count())
        data["announcements"] = [
            {"id": a.id, "title": a.title, "recipients": a.recipients, "created_at": a.created_at}
            for a in Announcement.objects.filter(organization=membership.organization)[:10]]
        return Response(data)


class AnnounceView(APIView):
    """Comunicado do gestor (ex.: aviso oficial da Defesa Civil) para todos os comerciantes da rede."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "announce"

    def post(self, request, pk):
        membership = _manager_membership(request, pk)
        title = str(request.data.get("title", "")).strip()
        body = str(request.data.get("body", "")).strip()
        if not (1 <= len(title) <= 120 and 1 <= len(body) <= 600):
            return Response({"detail": "Informe um título (até 120) e uma mensagem (até 600 caracteres)."},
                            status=status.HTTP_400_BAD_REQUEST)
        org = membership.organization
        users = [m.user for m in Membership.objects.filter(organization=org, role="member").select_related("user")]
        for user in users:
            notify(user, f"{org.name}: {title}", body, url="/avisos", kind="announcement")
        Announcement.objects.create(organization=org, author=request.user, title=title, body=body, recipients=len(users))
        audit(request, "org_announcement", f"org:{org.pk}")
        return Response({"recipients": len(users)}, status=status.HTTP_201_CREATED)
