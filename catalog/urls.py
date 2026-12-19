from django.urls import path
from . import views

app_name = "catalog"

urlpatterns = [
    path("search/", views.search_books, name="search"),
    path("books/add/", views.add_book, name="add_book"),
    path("books/<str:isbn>/edit/", views.edit_book, name="edit_book"),
    path("books/<str:isbn>/stock/", views.update_stock, name="update_stock"),
    path("publisher-orders/", views.publisher_orders, name="publisher_orders"),
    path("publisher-orders/<int:order_id>/confirm/", views.confirm_publisher_order,
         name="confirm_publisher_order"),
]