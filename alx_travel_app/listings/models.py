from django.db import models
from django.conf import settings

# Create your models here.
class Listings(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    location = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title


class Booking(models.Model):
    listings = models.ForeignKey(Listings, on_delete=models.CASCADE, related_name='bookings')
    customer_name = models.CharField(max_length=200)
    date = models.DateField()
    guests = models.PositiveBigIntegerField(default=1)

    def __str__(self):
        return f"{self.listings.title} - {self.customer_name}"

class Payment(models.Model):
    STATUS_PENDING = "pending"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
    ]

    booking = models.ForeignKey("Booking", on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="ETB")
    tx_ref = models.CharField(max_length=255, unique=True)
    chapa_transaction_id = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    meta = models.JSONField(blank=True, null=True)

    def __str__(self):
        return f"{self.booking} - {self.amount} {self.currency} - {self.status}"
