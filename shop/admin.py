from django.contrib import admin
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.utils.html import format_html
from django.shortcuts import render
from django.urls import path
from django.db.models import Count, Sum, F
from django.utils import timezone
from datetime import timedelta
from django.utils.safestring import mark_safe
import json

from .models import Product, Category, Order, ContactMessage


# -----------------------------
# CUSTOM ADMIN SITE
# -----------------------------
class CustomAdminSite(admin.AdminSite):
    site_header = "Anime Store Administration"
    site_title = "Anime Store Dashboard"
    index_title = "Welcome to Anime Store Admin Panel"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('', self.admin_view(self.dashboard), name='index'),
            path('analytics/', self.admin_view(self.analytics_view), name='shop_analytics'),
        ]
        return custom_urls + urls

    # === DASHBOARD VIEW ===
    def dashboard(self, request):
        total_products = Product.objects.count()
        total_categories = Category.objects.count()
        total_orders = Order.objects.count()
        unread_messages = ContactMessage.objects.filter(status="new").count()

        # Recent Orders
        recent_orders = Order.objects.select_related("user", "product").order_by("-created_at")[:5]

        # 7-day Order Trend
        days = [timezone.now().date() - timedelta(days=i) for i in range(6, -1, -1)]
        order_counts = {str(day): 0 for day in days}
        order_data = (
            Order.objects.filter(created_at__date__gte=days[0])
            .values("created_at__date")
            .annotate(count=Count("id"))
        )
        for entry in order_data:
            order_counts[str(entry["created_at__date"])] = entry["count"]

        context = dict(
            self.each_context(request),
            total_products=total_products,
            total_categories=total_categories,
            total_orders=total_orders,
            unread_messages=unread_messages,
            chart_labels=mark_safe(json.dumps(list(order_counts.keys()))),
            chart_values=mark_safe(json.dumps(list(order_counts.values()))),
            recent_orders=recent_orders,
        )
        return render(request, "admin/index.html", context)

    # === SHOP ANALYTICS VIEW ===
    def analytics_view(self, request):
        # Orders by status
        orders_by_status = (
            Order.objects.values("status")
            .annotate(total=Count("id"))
            .order_by()
        )

        # Top selling products
        top_products = (
            Product.objects.annotate(total_sales=Count("order"))
            .order_by("-total_sales")[:5]
        )

        # Total revenue
        total_revenue = (
            Order.objects.aggregate(
                total=Sum(F("quantity") * F("product__price"))
            )["total"] or 0
        )

        context = dict(
            self.each_context(request),
            orders_by_status=orders_by_status,
            top_products=top_products,
            total_revenue=total_revenue,
        )
        return render(request, "admin/shop_analytics.html", context)


# Create instance
custom_admin_site = CustomAdminSite(name="custom_admin")

# -----------------------------
# AUTH MODELS REGISTRATION
# -----------------------------
custom_admin_site.register(User, UserAdmin)
custom_admin_site.register(Group, GroupAdmin)


# -----------------------------
# SHOP MODELS REGISTRATION
# -----------------------------
@admin.register(Category, site=custom_admin_site)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "created_at")
    search_fields = ("name",)
    ordering = ("name",)
    list_per_page = 15


@admin.register(Product, site=custom_admin_site)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "image_preview",
        "name",
        "category",
        "price",
        "stock",          # 👈 added stock column
        "available",
        "created_at"
    )
    list_filter = ("available", "category", "created_at")
    search_fields = ("name", "category__name")
    list_editable = ("price", "available", "stock")  # 👈 now editable from list view
    ordering = ("-created_at",)
    list_per_page = 10

    fieldsets = (
        ("Product Info", {
            "fields": ("name", "description", "category", "price", "stock", "available"),
        }),
        ("Images", {
            "fields": ("image",),
            "description": "Upload product image for preview display.",
        }),
    )

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="60" height="60" style="border-radius:8px;object-fit:cover;box-shadow:0 0 5px #aaa;">',
                obj.image.url
            )
        return "(No image)"
    image_preview.short_description = "Preview"

def stock_status(self, obj):
    if obj.stock == 0:
        color = "red"
        text = "Out of Stock"
    elif obj.stock < 5:
        color = "orange"
        text = f"Low ({obj.stock})"
    else:
        color = "green"
        text = f"In Stock ({obj.stock})"
    return format_html('<span style="color:{}; font-weight:600;">{}</span>', color, text)

stock_status.short_description = "Inventory Status"
list_display = ("image_preview", "name", "category", "price", "stock_status", "available", "created_at")


@admin.register(Order, site=custom_admin_site)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id", "user", "product", "quantity", "total_price",
        "status_badge", "payment_method", "created_at",
    )
    list_filter = ("status", "payment_method", "created_at")
    search_fields = ("user__username", "product__name", "email", "phone")
    ordering = ("-created_at",)
    list_per_page = 20
    actions = ["mark_processing", "mark_shipped", "mark_delivered", "mark_cancelled"]

    def status_badge(self, obj):
        color_map = {
            "Pending": "#ffc107",
            "Processing": "#17a2b8",
            "Shipped": "#007bff",
            "Delivered": "#28a745",
            "Cancelled": "#dc3545",
        }
        color = color_map.get(obj.status, "#6c757d")
        return format_html(
            '<span style="padding:5px 10px;border-radius:8px;color:white;background:{};">{}</span>',
            color, obj.status
        )
    status_badge.short_description = "Status"

    # === Admin Quick Actions ===
    def mark_processing(self, request, queryset):
        queryset.update(status="Processing")
    mark_processing.short_description = "🔄 Mark selected as Processing"

    def mark_shipped(self, request, queryset):
        queryset.update(status="Shipped")
    mark_shipped.short_description = "🚚 Mark selected as Shipped"

    def mark_delivered(self, request, queryset):
        queryset.update(status="Delivered")
    mark_delivered.short_description = "✅ Mark selected as Delivered"

    def mark_cancelled(self, request, queryset):
        queryset.update(status="Cancelled")
    mark_cancelled.short_description = "❌ Mark selected as Cancelled"


@admin.register(ContactMessage, site=custom_admin_site)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "status_badge", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("name", "email", "subject", "message")
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)

    def status_badge(self, obj):
        color_map = {"new": "blue", "read": "orange", "replied": "green"}
        color = color_map.get(obj.status, "gray")
        return format_html(
            '<span style="padding:4px 8px;background:{};color:white;border-radius:5px;">{}</span>',
            color, obj.status.capitalize()
        )
    status_badge.short_description = "Status"
