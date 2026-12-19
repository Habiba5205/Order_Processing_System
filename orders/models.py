from django.db import models
from django.utils import timezone

class Sales_orders(models.Model):
    Order_id = models.AutoField(primary_key=True)
    user=models.ForeignKey(
        'accounts.Customer',
        on_delete=models.RESTRICT,
        db_column='user_id'
    )
    order_date = models.DateTimeField(default=timezone.now)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        managed = False
        db_table = "Sales_orders"

class Shopping_Cart(models.Model):
    Cart_id = models.AutoField(primary_key=True)
    user=models.ForeignKey(
        'accounts.Customer',
        on_delete=models.CASCADE,
        db_column='user_id'
    )    
    book = models.ForeignKey(
        'catalog.Book',
        on_delete=models.CASCADE,
        db_column='ISBN'
    )
    Items_no = models.IntegerField()

    class Meta:
        managed = False
        db_table = "Shopping_Cart"

class Payments(models.Model):
    STATUS_CHOICES = [
            ('PENDING','Pending'),
            ('CONFIRMED','Confirmed'),
            ('FAILED','Failed')
        ]
    Payment_id = models.AutoField(primary_key=True)
    order = models.ForeignKey(
        'orders.Sales_orders',
        on_delete=models.RESTRICT,
        db_column='Order_id'
    )
    Status = models.CharField(max_length=30,choices=STATUS_CHOICES)
    Payments_date = models.DateTimeField(default=timezone.now)
    stripe_session_id = models.CharField(max_length=255,unique=True,null=True,blank=True)

    class Meta:
        managed = False
        db_table = "Payments"

