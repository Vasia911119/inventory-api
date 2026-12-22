from django.conf import settings
from django.db import models
from django.utils import timezone


class ProductQuerySet(models.QuerySet):
    def with_stock_level(self):
        """Add `stock_level`: receipts minus withdrawals, in whole thousandths."""

        def total(movement_type):
            return models.Sum(
                "movements__quantity",
                filter=models.Q(movements__type=movement_type),
                default=0,
            )

        return self.annotate(
            stock_level=total(Movement.Type.RECEIPT) - total(Movement.Type.WITHDRAWAL)
        )


class Product(models.Model):
    class Unit(models.TextChoices):
        PIECE = "pcs"
        KILOGRAM = "kg"
        LITRE = "l"
        METRE = "m"

    name = models.CharField(max_length=200)
    # Always stored in upper case: ProductSerializer normalizes it.
    sku = models.CharField(max_length=50, unique=True)
    unit = models.CharField(max_length=3, choices=Unit)

    objects = ProductQuerySet.as_manager()


class Movement(models.Model):
    """A stock movement. It is never changed or deleted: see ADR-0004."""

    class Type(models.TextChoices):
        RECEIPT = "receipt"
        WITHDRAWAL = "withdrawal"

    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="movements"
    )
    type = models.CharField(max_length=10, choices=Type)
    # In whole thousandths of the unit of measure: 1.250 kg is 1250.
    quantity = models.PositiveIntegerField()
    note = models.CharField(max_length=200, blank=True)
    recorded_at = models.DateTimeField(default=timezone.now)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="movements"
    )
