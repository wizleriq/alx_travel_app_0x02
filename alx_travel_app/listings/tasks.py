# listings/tasks.py
from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from .models import Payment, Booking

@shared_task
def send_payment_confirmation_email(payment_id):
    try:
        payment = Payment.objects.get(pk=payment_id)
        booking = payment.booking
        user = booking.user
        subject = f"Booking #{booking.id} confirmation"
        message = render_to_string("emails/booking_confirm.html", {
            "user": user,
            "booking": booking,
            "payment": payment,
        })
        send_mail(subject, message, "noreply@yourdomain.com", [user.email], html_message=message)
        return True
    except Exception as e:
        # log error
        return False
