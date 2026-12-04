from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from billing.plans import PaymentRequired, limits
from core.audit import audit

from .access import get_business
from .models import Business, ChecklistItem
from .serializers import BusinessSerializer, ChecklistItemSerializer
from .services import sync_checklist


class BusinessListView(APIView):
    def get(self, request):
        qs = Business.objects.filter(owner=request.user).order_by("id")
        return Response(BusinessSerializer(qs, many=True).data)

    def post(self, request):
        if Business.objects.filter(owner=request.user).count() >= limits(request.user)["max_businesses"]:
            raise PaymentRequired("multi_address", "O seu plano permite um número limitado de endereços. "
                                                   "Assine o Pro para cadastrar mais estabelecimentos.")
        serializer = BusinessSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        business = serializer.save(owner=request.user)
        sync_checklist(business)
        audit(request, "business_created", f"business:{business.pk}")
        return Response(BusinessSerializer(business).data, status=status.HTTP_201_CREATED)


class BusinessDetailView(APIView):
    def get(self, request, pk):
        business = get_object_or_404(Business, pk=pk, owner=request.user)
        return Response(BusinessSerializer(business).data)

    def put(self, request, pk):
        business = get_object_or_404(Business, pk=pk, owner=request.user)
        serializer = BusinessSerializer(business, data=request.data)
        serializer.is_valid(raise_exception=True)
        business = serializer.save()
        sync_checklist(business)
        audit(request, "business_saved", f"business:{business.pk}")
        return Response(BusinessSerializer(business).data)

    def delete(self, request, pk):
        business = get_object_or_404(Business, pk=pk, owner=request.user)
        audit(request, "business_deleted", f"business:{business.pk}")
        business.delete()  # fotos e laudos saem do disco por sinais
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChecklistView(APIView):
    def get(self, request):
        business = get_business(request)
        return Response(ChecklistItemSerializer(business.checklist.all(), many=True).data)


class ChecklistItemView(APIView):
    def patch(self, request, pk):
        # Filtrar por dono evita que alguém altere itens de outro negócio (IDOR).
        item = get_object_or_404(ChecklistItem, pk=pk, business__owner=request.user)
        done = request.data.get("done")
        if not isinstance(done, bool):
            return Response({"detail": "Informe done como true ou false."}, status=status.HTTP_400_BAD_REQUEST)
        item.done = done
        item.done_at = timezone.now() if done else None
        item.save(update_fields=["done", "done_at"])
        return Response(ChecklistItemSerializer(item).data)
