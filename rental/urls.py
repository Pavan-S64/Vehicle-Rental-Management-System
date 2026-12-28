# Replace your current urls.py content with this:

from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.CustomerLoginView.as_view(), name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('vehicles/', views.vehicle_list, name='vehicle_list'),
    path('vehicles/<int:pk>/', views.vehicle_detail, name='vehicle_detail'),
    path('vehicles/<int:pk>/book/', views.book_vehicle, name='book_vehicle'),

    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('my-bookings/<int:pk>/cancel/', views.cancel_booking, name='cancel_booking'),

    path('my-payments/', views.my_payments, name='my_payments'),
    path('bookings/<int:pk>/pay/', views.process_payment, name='process_payment'),

    path('profile/', views.profile_view, name='profile'),

    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/vehicles/', views.manage_vehicles, name='manage_vehicles'),
    path('admin-dashboard/vehicles/<int:pk>/edit/', views.edit_vehicle, name='edit_vehicle'),
    path('admin-dashboard/vehicles/<int:pk>/delete/', views.delete_vehicle, name='delete_vehicle'),

    path('admin-dashboard/bookings/', views.manage_bookings, name='manage_bookings'),
    path('admin-dashboard/bookings/<int:pk>/approve/', views.approve_booking, name='approve_booking'),
    path('admin-dashboard/bookings/<int:pk>/reject/', views.reject_booking, name='reject_booking'),

    path('admin-dashboard/customers/', views.manage_customers, name='manage_customers'),

    path('admin-dashboard/payments/', views.manage_payments, name='manage_payments'),
    path('admin-dashboard/payments/<int:pk>/update/', views.update_payment_status, name='update_payment_status'),

    path('admin-dashboard/reports/', views.reports, name='reports'),
]