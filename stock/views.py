from django.db import transaction
from django.db.models import Q, Sum
from rest_framework import generics, status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from stock.models import Movement, Product
from stock.serializers import (
    MovementSerializer,
    ProductSerializer,
    StockLevelSerializer,
)

# Creating and changing a product takes the write lock before the SKU is checked
# (see transaction_mode in the settings), so that no other request can take the
# SKU between the check and the save. For the same reason, the check for existing
# movements runs in one transaction with the change of the unit or the deletion.


class ProductHasMovements(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "product_has_movements"


class ProductList(generics.ListCreateAPIView):
    queryset = Product.objects.order_by("name", "id")
    serializer_class = ProductSerializer

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class ProductDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    http_method_names = ("get", "patch", "delete", "head", "options")  # No PUT.

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)

    def perform_update(self, serializer):
        product = serializer.instance
        unit = serializer.validated_data.get("unit", product.unit)
        if unit != product.unit and product.movements.exists():
            raise ProductHasMovements(
                "The unit of measure cannot change: the product has stock movements."
            )
        serializer.save()

    def perform_destroy(self, product):
        if product.movements.exists():
            raise ProductHasMovements(
                "The product cannot be deleted: it has stock movements."
            )
        product.delete()


class ReceiptCreate(APIView):
    # The write lock keeps the product and its unit of measure unchanged until the
    # movement is saved.
    @transaction.atomic
    def post(self, request, pk):
        product = generics.get_object_or_404(Product, pk=pk)
        serializer = MovementSerializer(data=request.data, context={"product": product})
        serializer.is_valid(raise_exception=True)
        serializer.save(
            product=product, type=Movement.Type.RECEIPT, recorded_by=request.user
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class StockLevelList(generics.ListAPIView):
    queryset = Product.objects.annotate(
        stock_level=Sum(
            "movements__quantity",
            filter=Q(movements__type=Movement.Type.RECEIPT),
            default=0,
        )
    ).order_by("name", "id")
    serializer_class = StockLevelSerializer
