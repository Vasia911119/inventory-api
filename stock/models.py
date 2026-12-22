from django.db import models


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
