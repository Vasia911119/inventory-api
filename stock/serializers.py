from django.core.validators import RegexValidator
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from stock.models import Product


class ProductSerializer(serializers.ModelSerializer):
    # The validators see the SKU before validate_sku() changes it to upper case.
    # Upper case would turn some other letters into Latin ones, such as "ß" into "SS".
    sku = serializers.CharField(
        max_length=50,
        validators=[
            RegexValidator(
                r"^[A-Za-z0-9._/-]+\Z",
                (
                    "An SKU can contain only Latin letters, digits, "
                    "'.', '_', '-' and '/'."
                ),
            ),
            UniqueValidator(
                Product.objects.all(),
                message="This SKU is already taken.",
                lookup="iexact",
            ),
        ],
    )

    class Meta:
        model = Product
        fields = ("id", "name", "sku", "unit")

    def validate_sku(self, sku):
        return sku.upper()
