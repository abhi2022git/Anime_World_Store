# shop/context_processors.py
from .cart import Cart

def cart_count(request):
    try:
        count = len(Cart(request))
    except Exception:
        count = 0
    return {"cart_count": count}
