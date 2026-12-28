// ==========================================================
// Vehicle Rental Management System - small UX helpers
// Note: all real validation (dates, availability, amounts)
// happens server-side in forms.py / views.py. Nothing here
// is relied upon for correctness or security.
// ==========================================================

document.addEventListener('DOMContentLoaded', function () {

    // Auto-dismiss message alerts after 5 seconds
    document.querySelectorAll('.alert').forEach(function (alertEl) {
        setTimeout(function () {
            const alert = bootstrap.Alert.getOrCreateInstance(alertEl);
            alert.close();
        }, 5000);
    });

    // On the booking form, prevent picking a return date before pickup
    // date directly in the date picker. This is a convenience only -
    // BookingForm.clean() enforces the real rule on the server.
    const pickupInput = document.querySelector('input[name="pickup_date"]');
    const returnInput = document.querySelector('input[name="return_date"]');

    if (pickupInput && returnInput) {
        pickupInput.addEventListener('change', function () {
            if (pickupInput.value) {
                returnInput.min = pickupInput.value;
            }
        });
    }

});
