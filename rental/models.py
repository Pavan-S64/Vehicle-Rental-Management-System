from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

class CustomerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

class Vehicle(models.Model):
    
    reg_no = models.CharField(max_length=20, blank=True, null=True)
    
    VEHICLE_TYPES = (
        ('car', 'Car'),
        ('bike', 'Bike'),
        ('van', 'Van'),
        ('suv', 'SUV'),
    )
    STATUS_CHOICES = (
        ('available', 'Available'),
        ('rented', 'Rented'),
        ('maintenance', 'Maintenance'),
    )

    name = models.CharField(max_length=100)
    brand = models.CharField(max_length=50)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_TYPES)
    daily_rate = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    image = models.ImageField(upload_to='vehicles/', blank=True, null=True)
    fuel_type = models.CharField(max_length=30, blank=True)
    seating_capacity = models.IntegerField(default=4)

    def __str__(self):
        return f"{self.brand} {self.name}"

    def is_available_for_dates(self, pickup_date, return_date):
        # Case-insensitive check so 'Available' and 'available' both work
        if self.status.lower() != 'available':
            return False

        overlapping_bookings = self.bookings.filter(
            status__in=['Pending', 'Approved'],
            pickup_date__lt=return_date,
            return_date__gt=pickup_date
        )
        return not overlapping_bookings.exists()

class Booking(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    )

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='bookings')
    pickup_date = models.DateField()
    return_date = models.DateField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    
    @property
    def total_days(self):
        if self.pickup_date and self.return_date:
            delta = self.return_date - self.pickup_date
            return max(delta.days, 1)
        return 0

    def clean(self):
        if self.pickup_date and self.return_date and self.return_date <= self.pickup_date:
            raise ValidationError("Return date must be after pickup date.")

    def __str__(self):
        return f"Booking #{self.id} - {self.vehicle.name} by {self.customer.username}"

class Payment(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    payment_method = models.CharField(max_length=50, default='Card')
    transaction_id = models.CharField(max_length=100, unique=True)
    is_successful = models.BooleanField(default=True)

    def __str__(self):
        return f"Payment #{self.id} for Booking #{self.booking.id}"