from django.urls import path
from . import views
urlpatterns = [
    path('remove-item/', views.remove_item, name='remove_item'),
    path('decrease-quantity/', views.decrease_quantity, name='decrease_quantity'),
    path('view-cart/',views.view_cart,name='view-cart'),
    path('checkout/',views.checkout,name='checkout'),
    path('view-past-orders/',views.view_past_orders,name='view-past-orders'),
    path('add-to-cart/', views.add_to_cart, name='add_to_cart'),
    path('increase-quantity/', views.increase_quantity, name='increase_quantity'),
    path('checkout-page/', views.checkout_page, name='checkout-page'),

]   