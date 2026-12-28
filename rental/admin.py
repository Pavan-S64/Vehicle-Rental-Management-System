from django.contrib import admin
from .models import CustomerProfile, Vehicle, Booking, Payment

@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone_number')
    search_fields = ('user__username', 'phone_number')

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('name', 'brand', 'vehicle_type', 'daily_rate', 'status')
    list_filter = ('vehicle_type', 'status', 'fuel_type')
    search_fields = ('name', 'brand')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer', 'vehicle', 'pickup_date', 'return_date', 'status', 'total_amount')
    list_filter = ('status', 'pickup_date')
    search_fields = ('customer__username', 'vehicle__name')

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'amount', 'payment_method', 'transaction_id', 'is_successful')
    search_fields = ('transaction_id', 'booking__id')