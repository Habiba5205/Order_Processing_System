from django.urls import path
from . import views
urlpatterns = [
    path('register/', views.register, name='register'),
    path('profile/', views.profile, name='profile'),
    path('login/',views.login_view,name='login'),
    path('logout/',views.logout_view,name='logout'),
    path('update_profile/',views.update_profile,name='update_profile'),
    path('change_password/',views.change_password,name='change_password'),
    path('profile-details/', views.profile_details, name='profile-details'),

]   