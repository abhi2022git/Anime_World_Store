from decimal import Decimal
from .models import Product

class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get("cart")
        if cart is None:
            cart = self.session["cart"] = {}
        self.cart = cart

    def add(self, product, quantity=1, replace_quantity=False):
        """
        Add a product to the cart or update its quantity.
        If replace_quantity=True, the quantity is replaced (used for Buy Now).
        """
        product_id = str(product.id)
        # always re-init structure to ensure clean overwrite
        if product_id not in self.cart:
            self.cart[product_id] = {"quantity": 0, "price": str(product.price)}

        if replace_quantity:
            self.cart[product_id]["quantity"] = quantity
        else:
            # normal add = accumulate
            self.cart[product_id]["quantity"] += quantity

        # cleanup if <= 0
        if self.cart[product_id]["quantity"] <= 0:
            del self.cart[product_id]

        self.save()

    def remove(self, product):
        pid = str(product.id)
        if pid in self.cart:
            del self.cart[pid]
            self.save()

    def __iter__(self):
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)
        for product in products:
            item = self.cart[str(product.id)]
            price = Decimal(item["price"])
            yield {
                "product": product,
                "quantity": item["quantity"],
                "price": price,
                "total_price": price * item["quantity"],
            }

    def __len__(self):
        return sum(i["quantity"] for i in self.cart.values())

    def get_total_price(self):
        return sum(Decimal(i["price"]) * i["quantity"] for i in self.cart.values())

    def clear(self):
        """Fully clear cart in both memory and session."""
        self.session["cart"] = {}
        self.cart = self.session["cart"]
        self.session.modified = True

    def save(self):
        self.session["cart"] = self.cart
        self.session.modified = True
