from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import ListingsViewSet, BookingViewSet, InitiatePaymentAPIView, VerifyPaymentAPIView


router = DefaultRouter()
router.register(r'listings', ListingsViewSet, basename='listings')
router.register(r'bookings', BookingViewSet, basename='bookings')

urlpatterns = router.urls

urlpatterns += [
    path('payments/initiate/', InitiatePaymentAPIView.as_view(), name='initiate-payment'),
    path('payments/verify/', VerifyPaymentAPIView.as_view(), name='verify-payment'),
]