# shop/management/commands/seed_shop.py
from django.core.management.base import BaseCommand
from shop.models import Category, Product
from decimal import Decimal

class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        swords, _ = Category.objects.get_or_create(name="Swords")
        data = [
            ("Giyu Katana", swords, "Water Hashira blade.", "1234.00", 12),
            ("Tanjiro katana", swords, "Nichirin sword.", "1234.00", 12),
        ]
        for name, cat, desc, price, stock in data:
            Product.objects.get_or_create(
                name=name, defaults={"category": cat, "description": desc, "price": Decimal(price), "stock": stock}
            )
        self.stdout.write(self.style.SUCCESS("Seeded products."))
