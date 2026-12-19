from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("sales/", views.sales_report, name="sales"),
    path("top-customers/", views.top_customers_report, name="top_customers"),
    path("top-books/", views.top_books_report, name="top_books"),
    path("book-orders/", views.book_orders_report, name="book_orders"),
    path("pending-orders/", views.pending_orders_report, name="pending_orders"),
]