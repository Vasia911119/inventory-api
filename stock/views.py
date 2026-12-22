from django.db import transaction
from rest_framework import generics, status
from rest_framework.exceptions import APIException
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from stock.models import Movement, Product
from stock.serializers import (
    MovementSerializer,
    ProductSerializer,
    StockLevelSerializer,
    format_quantity,
)

# Creating and changing a product takes the write lock before the SKU is checked
# (see transaction_mode in the settings), so that no other request can take the
# SKU between the check and the save. For the same reason, the check for existing
# movements runs in one transaction with the change of the unit or the deletion.


class ProductHasMovements(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "product_has_movements"


class InsufficientStock(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "insufficient_stock"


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


class MovementCreate(APIView):
    """Record a stock movement of the type that the subclass sets."""

    type: Movement.Type

    # The write lock keeps the product, its unit of measure and its stock level
    # unchanged until the movement is saved.
    @transaction.atomic
    def post(self, request, pk):
        product = generics.get_object_or_404(Product, pk=pk)
        serializer = MovementSerializer(data=request.data, context={"product": product})
        serializer.is_valid(raise_exception=True)
        self.check_stock_level(product, serializer.validated_data["quantity"])
        serializer.save(product=product, type=self.type, recorded_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def check_stock_level(self, product, quantity):
        """Raise an exception if the stock level does not allow the movement."""


class ReceiptCreate(MovementCreate):
    type = Movement.Type.RECEIPT


class WithdrawalCreate(MovementCreate):
    type = Movement.Type.WITHDRAWAL

    def check_stock_level(self, product, quantity):
        stock_level = Product.objects.with_stock_level().get(pk=product.pk).stock_level
        if quantity > stock_level:
            available = format_quantity(stock_level)
            raise InsufficientStock(f"Only {available} {product.unit} is available.")


class MovementHistoryPagination(PageNumberPagination):
    page_size = 50


class MovementHistory(generics.ListAPIView):
    """The stock movements of one product, newest first."""

    serializer_class = MovementSerializer
    pagination_class = MovementHistoryPagination

    def get_queryset(self):
        product = generics.get_object_or_404(Product, pk=self.kwargs["pk"])
        # Movements recorded at the same time are ordered by ID.
        return product.movements.select_related("recorded_by").order_by(
            "-recorded_at", "-id"
        )


class StockLevelList(generics.ListAPIView):
    queryset = Product.objects.with_stock_level().order_by("name", "id")
    serializer_class = StockLevelSerializer
