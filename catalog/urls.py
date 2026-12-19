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
    path("publishers/", views.publisher_list, name="publisher_list"),
    path("publishers/add/", views.add_publisher, name="add_publisher"),
    path("publishers/<int:publisher_id>/edit/", views.edit_publisher, name="edit_publisher"),
    path("authors/add/", views.add_author, name="add_author"),
    path("admin-panel/login/", views.admin_login, name="admin_login"),
    path("admin-panel/logout/", views.admin_logout, name="admin_logout"),
    path("admin-panel/", views.admin_dashboard, name="admin_dashboard"),
]