from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Sum, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.http import HttpResponseForbidden
from .forms import CustomerRegisterForm,CustomerLoginForm, BookingForm, CustomerProfileForm, VehicleForm
from .models import Vehicle, Booking, Payment, CustomerProfile
import uuid
from django.shortcuts import render, redirect, get_object_or_404


def home(request):
    """Public landing page. Shows a few available vehicles as a preview."""
    featured_vehicles = Vehicle.objects.filter(status='Available')[:6]
    return render(request, 'home.html', {'featured_vehicles': featured_vehicles})


def register_view(request):
    """Customer self-registration."""
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = CustomerRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful. Welcome!')
            return redirect('home')
    else:
        form = CustomerRegisterForm()

    return render(request, 'register.html', {'form': form})


class CustomerLoginView(LoginView):
    """Custom login view routing admins to dashboard and customers to home."""
    template_name = 'login.html'
    authentication_form = CustomerLoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.is_staff:
            return '/admin-dashboard/'
        return '/'

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')


def vehicle_list(request):
    """
    Browsable vehicle listing using actual model field names:
    - vehicle_type
    - daily_rate
    - seating_capacity
    """
    vehicles = Vehicle.objects.filter(status='Available')

    query = request.GET.get('q', '').strip()
    if query:
        vehicles = vehicles.filter(
            Q(name__icontains=query) |
            Q(brand__icontains=query)
        )

    vehicle_type = request.GET.get('type', '')
    if vehicle_type:
        vehicles = vehicles.filter(vehicle_type__iexact=vehicle_type)

    brand = request.GET.get('brand', '')
    if brand:
        vehicles = vehicles.filter(brand__iexact=brand)

    fuel_type = request.GET.get('fuel_type', '')
    if fuel_type:
        vehicles = vehicles.filter(fuel_type=fuel_type)

    min_price = request.GET.get('min_price', '')
    if min_price:
        vehicles = vehicles.filter(daily_rate__gte=min_price)

    max_price = request.GET.get('max_price', '')
    if max_price:
        vehicles = vehicles.filter(daily_rate__lte=max_price)

    seats = request.GET.get('seats', '')
    if seats:
        vehicles = vehicles.filter(seating_capacity__gte=seats)

    # Fetch choices safely based on actual field name
    all_types = Vehicle.objects.values_list('vehicle_type', flat=True).distinct()
    all_brands = Vehicle.objects.values_list('brand', flat=True).distinct()

    context = {
        'vehicles': vehicles,
        'all_types': all_types,
        'all_brands': all_brands,
        'fuel_choices': getattr(Vehicle, 'FUEL_CHOICES', []),
        'query': query,
    }
    return render(request, 'vehicles.html', context)


def vehicle_detail(request, pk):
    """Single vehicle detail page."""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    return render(request, 'vehicle_detail.html', {'vehicle': vehicle})


@login_required
def book_vehicle(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)

    if request.method == 'POST':
        form = BookingForm(request.POST, vehicle=vehicle)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.customer = request.user
            booking.vehicle = vehicle

            # Calculate total days from form dates
            days = (booking.return_date - booking.pickup_date).days
            
            # Fetch daily rate from vehicle model safely
            rent = getattr(vehicle, 'daily_rate', 0) or getattr(vehicle, 'rent_per_day', 0)
            
            # Set total_amount (do NOT set booking.total_days)
            booking.total_amount = days * rent

            booking.save()
            messages.success(request, 'Booking request submitted successfully.')
            return redirect('vehicle_detail', pk=vehicle.pk)
    else:
        form = BookingForm(vehicle=vehicle)

    return render(request, 'booking.html', {'form': form, 'vehicle': vehicle})

@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(customer=request.user).select_related('vehicle').order_by('-created_at')
    return render(request, 'bookings.html', {'bookings': bookings})


@login_required
def cancel_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk)

    if booking.customer != request.user:
        return HttpResponseForbidden("You are not allowed to cancel this booking.")

    if booking.status in ['Pending', 'Approved']:
        booking.status = 'Cancelled'
        booking.save()
        messages.success(request, 'Booking cancelled successfully.')
    else:
        messages.error(request, 'This booking cannot be cancelled.')

    return redirect('my_bookings')


@login_required
def my_payments(request):
    payments = Payment.objects.filter(
        booking__customer=request.user
    ).select_related('booking', 'booking__vehicle').order_by('-payment_date')
    return render(request, 'payments.html', {'payments': payments})


@login_required
def profile_view(request):
    """
    Lets a logged-in customer view/edit their own profile.
    """
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = CustomerProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            # Save profile fields (phone, address, picture, etc.)
            form.save()

            # Update User model fields if included in your form
            user = request.user
            user.first_name = form.cleaned_data.get('first_name', user.first_name)
            user.last_name = form.cleaned_data.get('last_name', user.last_name)
            user.email = form.cleaned_data.get('email', user.email)
            user.save()

            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
    else:
        # Pre-fill initial User values if fields exist on the form
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }
        form = CustomerProfileForm(instance=profile, initial=initial_data)

    return render(request, 'profile.html', {'form': form, 'profile': profile})


# ==================================================
# ADMIN VIEWS
# ==================================================

@login_required
def admin_dashboard(request):
    """
    Admin dashboard with summary statistics.
    Uses is_successful=True to calculate revenue.
    """
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to view this page.")

    total_vehicles = Vehicle.objects.count()
    available_vehicles = Vehicle.objects.filter(status='Available').count()
    booked_vehicles = Booking.objects.filter(status='Approved').values('vehicle').distinct().count()
    total_customers = User.objects.filter(is_staff=False).count()
    total_bookings = Booking.objects.count()
    pending_bookings = Booking.objects.filter(status='Pending').count()
    
    # Updated: matches Payment.is_successful
    total_revenue = Payment.objects.filter(is_successful=True).aggregate(
        total=Sum('amount')
    )['total'] or 0

    context = {
        'total_vehicles': total_vehicles,
        'available_vehicles': available_vehicles,
        'booked_vehicles': booked_vehicles,
        'total_customers': total_customers,
        'total_bookings': total_bookings,
        'pending_bookings': pending_bookings,
        'total_revenue': total_revenue,
    }
    return render(request, 'dashboard.html', context)

@login_required
def manage_vehicles(request):
    """
    Lists all vehicles (any status) and handles adding a new vehicle.
    """
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to view this page.")

    if request.method == 'POST':
        form = VehicleForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Vehicle added successfully.')
            return redirect('manage_vehicles')
    else:
        form = VehicleForm()

    # Fixed: Order by '-id' instead of '-created_at'
    vehicles = Vehicle.objects.all().order_by('-id')
    return render(request, 'manage_vehicles.html', {'vehicles': vehicles, 'form': form})

@login_required
def edit_vehicle(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to view this page.")

    vehicle = get_object_or_404(Vehicle, pk=pk)

    if request.method == 'POST':
        form = VehicleForm(request.POST, request.FILES, instance=vehicle)
        if form.is_valid():
            form.save()
            messages.success(request, 'Vehicle updated successfully.')
            return redirect('manage_vehicles')
    else:
        form = VehicleForm(instance=vehicle)

    return render(request, 'edit_vehicle.html', {'form': form, 'vehicle': vehicle})


@login_required
def delete_vehicle(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to perform this action.")

    vehicle = get_object_or_404(Vehicle, pk=pk)

    if request.method == 'POST':
        vehicle.delete()
        messages.success(request, 'Vehicle deleted successfully.')

    return redirect('manage_vehicles')


@login_required
def manage_bookings(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to view this page.")

    bookings = Booking.objects.select_related('customer', 'vehicle').order_by('-created_at')
    return render(request, 'manage_bookings.html', {'bookings': bookings})


@login_required
def approve_booking(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to perform this action.")

    booking = get_object_or_404(Booking, pk=pk)

    if request.method == 'POST' and booking.status == 'Pending':
        booking.status = 'Approved'
        booking.save()
        messages.success(request, f'Booking #{booking.id} approved.')

    return redirect('manage_bookings')


@login_required
def reject_booking(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to perform this action.")

    booking = get_object_or_404(Booking, pk=pk)

    if request.method == 'POST' and booking.status == 'Pending':
        booking.status = 'Rejected'
        booking.save()
        messages.success(request, f'Booking #{booking.id} rejected.')

    return redirect('manage_bookings')


@login_required
def manage_customers(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to view this page.")

    customers = User.objects.filter(is_staff=False).select_related('profile').order_by('-date_joined')
    return render(request, 'manage_customers.html', {'customers': customers})


@login_required
def manage_payments(request):
    """Lists all payments across all bookings for admin review."""
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to view this page.")

    payments = Payment.objects.select_related('booking', 'booking__customer', 'booking__vehicle').order_by('-payment_date')
    return render(request, 'manage_payments.html', {'payments': payments})


@login_required
def update_payment_status(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to perform this action.")

    payment = get_object_or_404(Payment, pk=pk)

    if request.method == 'POST':
        new_status = request.POST.get('payment_status')
        valid_statuses = [choice[0] for choice in getattr(Payment, 'STATUS_CHOICES', [])]
        if new_status in valid_statuses:
            payment.payment_status = new_status
            payment.save()
            messages.success(request, f'Payment #{payment.id} marked as {new_status}.')
        else:
            messages.error(request, 'Invalid payment status.')

    return redirect('manage_payments')


@login_required
def reports(request):
    """
    Simple admin reports.
    Uses is_successful=True and 'bookings' reverse relationship.
    """
    if not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to view this page.")

    current_year = timezone.now().year

    total_bookings = Booking.objects.count()
    total_revenue = Payment.objects.filter(is_successful=True).aggregate(
        total=Sum('amount')
    )['total'] or 0

    monthly_bookings = (
        Booking.objects.filter(created_at__year=current_year)
        .annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )

    monthly_revenue = (
        Payment.objects.filter(is_successful=True, payment_date__year=current_year)
        .annotate(month=TruncMonth('payment_date'))
        .values('month')
        .annotate(total=Sum('amount'))
        .order_by('month')
    )

    # Fixed: Changed 'booking' to 'bookings' to match model choices
    most_rented = (
        Vehicle.objects.annotate(booking_count=Count('bookings'))
        .filter(booking_count__gt=0)
        .order_by('-booking_count')[:5]
    )

    context = {
        'total_bookings': total_bookings,
        'total_revenue': total_revenue,
        'monthly_bookings': list(monthly_bookings),
        'monthly_revenue': list(monthly_revenue),
        'most_rented': most_rented,
        'current_year': current_year,
    }
    return render(request, 'reports.html', context)

# ... keep all your existing views ...

@login_required
def process_payment(request, pk):
    booking = get_object_or_404(Booking, pk=pk, customer=request.user)
    
    if booking.status != 'Approved':
        messages.error(request, "Payment is only available for approved bookings.")
        return redirect('my_bookings')

    if request.method == 'POST':
        payment_method = request.POST.get('payment_method', 'Card')
        
        # Create Payment Record
        Payment.objects.create(
            booking=booking,
            amount=booking.total_amount,
            payment_method=payment_method,
            transaction_id=f"TXN-{uuid.uuid4().hex[:8].upper()}",
            is_successful=True
        )

        # Update Booking and Vehicle Status
        booking.status = 'Completed'
        booking.save()

        vehicle = booking.vehicle
        vehicle.status = 'rented'
        vehicle.save()

        messages.success(request, f"Payment of ₹{booking.total_amount} successful!")
        return redirect('my_payments')

    return render(request, 'payment.html', {'booking': booking})


@login_required
def payment_history(request):
    payments = Payment.objects.filter(booking__customer=request.user).order_by('-payment_date')
    return render(request, 'payments.html', {'payments': payments})