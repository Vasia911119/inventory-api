from django.db import transaction
from rest_framework import generics

from stock.models import Product
from stock.serializers import ProductSerializer

# Creating and changing a product takes the write lock before the SKU is checked
# (see transaction_mode in the settings), so that no other request can take the
# SKU between the check and the save.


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
