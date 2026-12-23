from django.shortcuts import render,redirect
from django.contrib.auth import login,authenticate,logout
from .forms import RegisterationForm,UpdateProfileForm,CustomerRegisterationForm
from django.contrib import messages
from django.db import transaction
from django.contrib.auth.forms import PasswordChangeForm
from orders.models import Shopping_Cart

# Create your views here.
def register(request):
    if request.method == 'POST':
        user_form = RegisterationForm(request.POST)
        customer_form = CustomerRegisterationForm(request.POST)
        user_valid = user_form.is_valid()
        customer_valid = customer_form.is_valid()

        print("USER ERRORS:", user_form.errors)
        print("CUSTOMER ERRORS:", customer_form.errors)


        if user_form.is_valid() and customer_form.is_valid():
            print("USER ERRORS:", user_form.errors)
            print("CUSTOMER ERRORS:", customer_form.errors)
            with transaction.atomic():
                user = user_form.save()
                customer = customer_form.save(commit=False)
                customer.user=user
                customer.save()
            login(request,user)
            messages.success(request, 'Account created successfully')
            return redirect('profile')
    else:
        user_form = RegisterationForm()
        customer_form = CustomerRegisterationForm()
    return render(request, 'html/signup.html',{'user_form': user_form,'customer_form':customer_form})

def profile(request):
    if not request.user.is_authenticated:
        messages.error(request, 'Please login first')
        return redirect('login')
    if request.user.role == 'ADMIN':
        return redirect('catalog:admin_dashboard')
    return render(request, 'html/customerDashboard.html', {'user': request.user})
       
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request,username=username,password=password)
        if user:
            login(request,user)
            messages.success(request,'loged in successfully')
            if user.role == 'ADMIN':
                return redirect('catalog:admin_dashboard')
            return redirect('profile')
        
        else:
            messages.error(request,'loged in failed!Invalid username or password')
            return redirect('login')
    else:
        return render(request,'html/login.html')

def logout_view(request):
    if request.user.is_authenticated:
        Shopping_Cart.objects.filter(user_id = request.user.pk).delete()
    logout(request)
    messages.success(request,'loged out successfully')
    return redirect('login')

def update_profile(request): 
    if not request.user.is_authenticated:
        return redirect('login')
    if request.user.role == 'ADMIN':
        return redirect('catalog:admin_dashboard')
    else:
        if request.method == 'POST':
            form = UpdateProfileForm(request.POST,instance=request.user.customer)
            if form.is_valid():
                form.save()
                messages.success(request,'Profile updated successfully!')
                return redirect('profile')
            else:
                messages.error(request,'Invalid data.Please try again!')
                return render(request, 'html/customerDashboard.html', {'form': form})
        else:
            form = UpdateProfileForm(instance=request.user.customer)
            return render(request,'html/customerDashboard.html',{'form': form} )

def change_password(request):
    if not request.user.is_authenticated:
        return redirect('login')
    
    if request.method == 'POST':
        form = PasswordChangeForm(request.user,request.POST)
        if form.is_valid():
            user=form.save()
            login(request,user)
            messages.success(request,'Password changed successfully!')
            return redirect('profile')
    else:
        form = PasswordChangeForm(request.user)
    return render(request,'html/customerDashboard.html',{'form':form}) 
                
