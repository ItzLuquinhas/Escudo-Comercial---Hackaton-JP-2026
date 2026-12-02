from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.audit import audit

from .models import Business, ChecklistItem
from .serializers import BusinessSerializer, ChecklistItemSerializer
from .services import sync_checklist

NO_BUSINESS = {"detail": "Cadastre os dados do seu negócio primeiro.", "code": "no_business"}


class BusinessView(APIView):
    def get(self, request):
        business = Business.objects.filter(owner=request.user).first()
        if business is None:
            return Response(NO_BUSINESS, status=status.HTTP_404_NOT_FOUND)
        return Response(BusinessSerializer(business).data)

    def put(self, request):
        """Cria ou atualiza o negócio e recalcula o checklist."""
        business = Business.objects.filter(owner=request.user).first()
        serializer = BusinessSerializer(business, data=request.data)
        serializer.is_valid(raise_exception=True)
        business = serializer.save(owner=request.user)
        sync_checklist(business)
        audit(request, "business_saved", f"business:{business.pk}")
        return Response(BusinessSerializer(business).data)


class ChecklistView(APIView):
    def get(self, request):
        business = Business.objects.filter(owner=request.user).first()
        if business is None:
            return Response(NO_BUSINESS, status=status.HTTP_404_NOT_FOUND)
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
