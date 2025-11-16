import json
import razorpay
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.core.mail import send_mail
from django.http import JsonResponse
from django.contrib.auth.models import User

from .models import Product, Category, Order, ContactMessage
from .cart import Cart


# -----------------------------
# USER AUTH / UTILS
# -----------------------------
def username_available(request):
    """AJAX endpoint to check username availability."""
    u = (request.GET.get("u") or "").strip()
    ok = bool(u) and not User.objects.filter(username__iexact=u).exists()
    return JsonResponse({"available": ok})


class NiceUserCreationForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.update({"placeholder": field.label})


def register_view(request):
    if request.method == "POST":
        form = NiceUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome! Your account was created.")
            return redirect("home")
    else:
        form = NiceUserCreationForm()
    return render(request, "shop/register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, "Logged in successfully.")
            return redirect("home")
    else:
        form = AuthenticationForm()
    return render(request, "shop/login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")


# -----------------------------
# STORE VIEWS
# -----------------------------
def home(request):
    featured = Product.objects.order_by("-id")[:8]
    categories = Category.objects.all()
    return render(request, "shop/home.html", {"featured": featured, "categories": categories})


def product_list(request):
    q = request.GET.get("q", "")
    cat = request.GET.get("cat")
    products = Product.objects.all().select_related("category")

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if cat:
        products = products.filter(category__id=cat)

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    categories = Category.objects.all()

    return render(request, "shop/products_list.html", {
        "page_obj": page_obj,
        "categories": categories,
        "q": q,
        "cat": cat,
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, "shop/product_detail.html", {"product": product})

def base_context(request):
    """Global context for navbar"""
    cart = Cart(request)
    return {"cart_total_items": len(cart)}

# -----------------------------
# CART HANDLING
# -----------------------------
def cart_detail(request):
    cart = Cart(request)
    return render(request, "shop/cart.html", {"cart": cart})


@require_POST
def add_to_cart(request, pk):
    """Fallback (non-AJAX) add to cart."""
    cart = Cart(request)
    product = get_object_or_404(Product, pk=pk)

    if not product.in_stock:
        messages.warning(request, f"'{product.name}' is out of stock.")
        return redirect("product_detail", pk=product.id)

    requested = int(request.POST.get("quantity", 1))
    qty = max(1, min(requested, product.stock))

    cart.add(product, quantity=qty)
    # ✅ ensure session persists
    request.session['cart'] = cart.cart
    request.session.modified = True

    messages.success(request, f"Added {product.name} × {qty} to cart.")
    return redirect("cart_detail")


@require_POST
def buy_now(request, pk):
    """Buy Now: clear old cart, add only this item, and redirect to checkout."""
    product = get_object_or_404(Product, pk=pk)

    if not product.in_stock:
        messages.warning(request, f"{product.name} is out of stock.")
        return redirect("product_detail", pk=product.id)

    qty = int(request.POST.get("quantity", 1))
    qty = max(1, min(qty, product.stock))

    # ✅ Create a new Cart object AFTER clearing session
    cart = Cart(request)
    cart.clear()

    # ✅ Add this product only (replace_quantity=True ensures overwrite)
    cart.add(product, quantity=qty, replace_quantity=True)

    request.session.modified = True
    return redirect("checkout")

@csrf_exempt
@require_POST
def ajax_add_to_cart(request):
    """Add item to cart via AJAX (no redirect)."""
    cart = Cart(request)
    try:
        product_id = int(request.POST.get("product_id"))
        quantity = int(request.POST.get("quantity", 1))
        product = get_object_or_404(Product, pk=product_id)
    except Exception:
        return JsonResponse({"success": False, "message": "Invalid request."}, status=400)

    if not product.in_stock:
        return JsonResponse({"success": False, "message": f"'{product.name}' is out of stock."})

    qty = max(1, min(quantity, product.stock))
    cart.add(product, quantity=qty)
    # ✅ ensure session persists
    request.session['cart'] = cart.cart
    request.session.modified = True

    return JsonResponse({
        "success": True,
        "message": f"Added {product.name} × {qty} to cart.",
        "cart_total": len(cart)
    })




def remove_from_cart(request, pk):
    cart = Cart(request)
    product = get_object_or_404(Product, pk=pk)
    cart.remove(product)
    messages.info(request, f"Removed {product.name} from cart.")
    return redirect("cart_detail")


# -----------------------------
# CONTACT FORM
# -----------------------------
def contact(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        subject = request.POST.get("subject", "No subject")
        message = request.POST.get("message")

        ContactMessage.objects.create(name=name, email=email, subject=subject, message=message)

        send_mail(
            subject=f"[Contact Form] {subject}",
            message=f"From: {name} <{email}>\n\n{message}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=["support@animestore.dev"],
            fail_silently=True,
        )

        messages.success(request, "Thank you! Your message has been received.")
        return redirect("contact")

    return render(request, "shop/contact.html")

@csrf_exempt
@require_POST
def ajax_update_cart(request):
    """AJAX: update item quantity and persist session immediately."""
    import json
    from decimal import Decimal
    from .cart import Cart
    from .models import Product
    from django.shortcuts import get_object_or_404
    from django.http import JsonResponse

    try:
        data = json.loads(request.body)
        product_id = int(data.get("product_id"))
        quantity = int(data.get("quantity"))
    except Exception:
        return JsonResponse({"success": False, "error": "Invalid request"}, status=400)

    cart = Cart(request)
    product = get_object_or_404(Product, pk=product_id)

    # ✅ Replace quantity (don’t add)
    if quantity <= 0:
        cart.remove(product)
        line_total = 0
    else:
        cart.add(product, quantity=quantity, replace_quantity=True)
        line_total = float(product.price) * quantity

    # ✅ Force cart + session sync
    request.session["cart"] = cart.cart
    request.session.modified = True

    # ✅ Fresh totals after update
    subtotal = float(cart.get_total_price())
    total_items = sum(item["quantity"] for item in cart.cart.values())

    return JsonResponse({
        "success": True,
        "product_id": product_id,
        "quantity": quantity,
        "line_total": round(line_total, 2),
        "subtotal": round(subtotal, 2),
        "cart_count": total_items,
        "debug_cart": cart.cart  # optional — remove after testing
    })
@login_required
def checkout(request):
    cart = Cart(request)
    cart.save()
    if len(cart) == 0:
        messages.warning(request, "Your cart is empty.")
        return redirect("product_list")

    amount = cart.get_total_price()
    amount_paise = int(amount * 100)

    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    razorpay_order = client.order.create({
        "amount": amount_paise,
        "currency": "INR",
        "payment_capture": "1"
    })

    if request.method == "POST":
        payment_method = request.POST.get("payment_method")
        full_name = request.POST.get("full_name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        address = request.POST.get("address")
        city = request.POST.get("city")
        postal_code = request.POST.get("postal_code")

        if payment_method == "COD":
            for item in cart:
                Order.objects.create(
                    user=request.user,
                    product=item["product"],
                    quantity=item["quantity"],
                    payment_method="COD",
                    total_price=item["product"].price * item["quantity"],
                    full_name=full_name,
                    email=email,
                    phone=phone,
                    address=address,
                    city=city,
                    postal_code=postal_code,
                    status="Pending",
                )
                item["product"].stock -= item["quantity"]
                item["product"].save()
            cart.clear()
            messages.success(request, "✅ Your COD order has been placed successfully!")
            return redirect("my_orders")

    return render(request, "shop/checkout.html", {
        "cart": cart,
        "amount": amount,
        "amount_paise": amount_paise,
        "razorpay_order_id": razorpay_order["id"],
        "razorpay_key": settings.RAZORPAY_KEY_ID,
    })


@csrf_exempt
def payment_success(request):
    if request.method == "POST":
        cart = Cart(request)
        full_name = request.POST.get("full_name")
        email = request.POST.get("email")
        phone = request.POST.get("phone")
        address = request.POST.get("address")
        city = request.POST.get("city")
        postal_code = request.POST.get("postal_code")

        for item in cart:
            Order.objects.create(
                user=request.user,
                product=item["product"],
                quantity=item["quantity"],
                payment_method="Razorpay",
                total_price=item["product"].price * item["quantity"],
                full_name=full_name,
                email=email,
                phone=phone,
                address=address,
                city=city,
                postal_code=postal_code,
                status="Processing",
            )
            item["product"].stock -= item["quantity"]
            item["product"].save()
        cart.clear()
        messages.success(request, "💳 Payment successful! Your order has been placed.")
        return redirect("my_orders")

    return redirect("home")


# -----------------------------
# MY ORDERS
# -----------------------------
@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).select_related("product").order_by("-created_at")
    return render(request, "shop/my_orders.html", {"orders": orders})
