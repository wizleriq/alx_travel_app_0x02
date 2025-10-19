from django.shortcuts import render
import uuid
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.conf import settings
from .models import Payment, Booking
from .chapa import initialize_transaction
from rest_framework import viewsets
from .serializers import ListingsSerializer, BookingSerializer
from .models import Listings, Booking
from rest_framework.permissions import AllowAny
from .chapa import verify_transaction
from .tasks import send_payment_confirmation_email


# Create your views here.
class ListingsViewSet(viewsets.ModelViewSet):
    queryset = Listings.objects.all()
    serializer_class = ListingsSerializer
    # permission_classes = [permission]

class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [AllowAny]

class InitiatePaymentAPIView(APIView):
    permission_class = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        booking_id = request.data.get("booking_id")
        try:
            booking = Booking.objects.get(pk=booking_id, user=request.user)
        except Booking.DoesNotExist:
            return Response({"detail": "Booking not found"}, status=404)
        
        tx_ref = f"booking-{booking.id}-{uuid.uuid4().hex[:8]}"
        amount = booking.total_price 

        payment = Payment.objects.create(
            booking = booking,
            amount = amount, 
            tx_ref = tx_ref
        )

        payload = {
            "tx_ref": tx_ref,
            "amount": str(amount),
            "currency": "ETB",
            "email": request.user.email,
            "first_name": request.user.first_name or "",
            "last_name": request.user.last_name or "",
            "callback_url": settings.CHAPA_CALLBACK_URL,
            "metadata": {"booking_id": booking.id},
        }

        try:
            chapa_resp = initialize_transaction(payload)
        except Exception as e:
            payment.status = Payment.STATUS_FAILED
            payment.meta = {"error": str(e)}
            payment.save()
            return Response({"detail": "Payment initialization failed", "error": str(e)}, status=500)

        # Store Chapa response (contains checkout link or reference)
        payment.meta = chapa_resp
        # Example: chapa_resp may include 'data' with 'checkout_url' and 'id'
        data = chapa_resp.get("data") or {}
        payment.chapa_transaction_id = data.get("id") or data.get("transaction_id")
        payment.save()

        # Return the checkout link (frontend redirects user to this)
        checkout_url = data.get("checkout_url") or data.get("authorization_url") or data.get("link")

        return Response({
            "checkout_url": checkout_url,
            "tx_ref": tx_ref,
            "payment_id": payment.id,
        }, status=status.HTTP_200_OK)
    
class VerifyPaymentAPIView(APIView):
    permission_classes = [permissions.AllowAny]  # or restrict to logged in

    def get(self, request, *args, **kwargs):
        tx_ref = request.query_params.get("tx_ref")  # frontend or callback passes this
        if not tx_ref:
            return Response({"detail": "tx_ref required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payment = Payment.objects.get(tx_ref=tx_ref)
        except Payment.DoesNotExist:
            return Response({"detail": "Payment not found"}, status=status.HTTP_404_NOT_FOUND)

        try:
            resp = verify_transaction(tx_ref)
        except Exception as e:
            return Response({"detail": "Verification failed", "error": str(e)}, status=500)

        # Inspect response to find status (Chapa returns data.status or data.message)
        data = resp.get("data") or {}
        status_from_chapa = data.get("status") or data.get("message") or ""
        payment.meta = resp
        # Example successful status mapping; adapt to exact Chapa response shape
        if status_from_chapa and status_from_chapa.lower() in ("success", "completed", "paid"):
            payment.status = Payment.STATUS_COMPLETED
            payment.chapa_transaction_id = data.get("id") or payment.chapa_transaction_id
            payment.save()
            # update booking as paid
            booking = payment.booking
            booking.is_paid = True
            booking.save()
            # send confirmation email async
            send_payment_confirmation_email.delay(payment.id)
            return Response({"detail": "Payment completed"}, status=200)
        else:
            payment.status = Payment.STATUS_FAILED
            payment.save()
            return Response({"detail": "Payment not successful", "raw": resp}, status=200)

# listings/views.py
from django.shortcuts import redirect
from django.urls import reverse

def chapa_return_view(request):
    tx_ref = request.GET.get("tx_ref") or request.GET.get("transaction_ref")
    # Option A: server verify and then redirect to success page
    if tx_ref:
        # call verify logic (reuse code or endpoint)
        # For brevity, redirect frontend to a page that calls /payments/verify/?tx_ref=...
        frontend_url = f"https://yourfrontend.com/payment/result/?tx_ref={tx_ref}"
        return redirect(frontend_url)
    return redirect("frontend_home")

