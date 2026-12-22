from decimal import Decimal

from django.core.validators import RegexValidator
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from stock.models import Movement, Product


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


def format_quantity(thousandths):
    return f"{Decimal(thousandths) / 1000:.3f}"


class QuantityField(serializers.DecimalField):
    """A quantity, shown as a decimal and stored as whole thousandths (ADR-0004).

    Input stays a Decimal, so that it is validated in the unit of measure. The
    serializer must convert it to thousandths.
    """

    def __init__(self, **kwargs):
        super().__init__(max_digits=10, decimal_places=3, **kwargs)

    def to_internal_value(self, data):
        # Python reads "1_5" as 15, but here it is most likely a typing error.
        if "_" in str(data):
            self.fail("invalid")
        return super().to_internal_value(data)

    def to_representation(self, thousandths):
        # Not limited to max_digits: a stock level can be larger than any quantity.
        return format_quantity(thousandths)


class MovementSerializer(serializers.ModelSerializer):
    """To validate input, needs the product of the movement as `product` in the context."""

    quantity = QuantityField(min_value=Decimal("0.001"), max_value=1_000_000)
    recorded_by = serializers.CharField(source="recorded_by.username", read_only=True)

    class Meta:
        model = Movement
        fields = ("id", "type", "quantity", "note", "recorded_at", "recorded_by")
        read_only_fields = ("type", "recorded_at")

    def validate_quantity(self, quantity):
        if self.context["product"].unit == Product.Unit.PIECE and quantity % 1:
            raise serializers.ValidationError("A quantity in pieces must be whole.")
        return int(quantity * 1000)


class StockLevelSerializer(serializers.ModelSerializer):
    stock_level = QuantityField(read_only=True)

    class Meta:
        model = Product
        fields = ("id", "name", "sku", "unit", "stock_level")
