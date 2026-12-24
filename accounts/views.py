from django.shortcuts import render,redirect
from django.contrib.auth import login,authenticate,logout
from django.contrib import messages
from django.db import transaction
from django.contrib.auth.forms import PasswordChangeForm
from orders.models import Shopping_Cart
from django.db import connection
from django.contrib.auth.decorators import login_required
from catalog.models import Book
from catalog.forms import normalize_isbn
from .forms import (
    RegisterationForm,
    UpdateProfileForm,
    CustomerRegisterationForm,
    UpdateUsernameForm,
)
from django.contrib.auth import update_session_auth_hash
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
    search_choice = request.GET.get('searchChoice', 'titleSearch')
    query = request.GET.get('q', '').strip()
    items = (
        Book.objects
        .select_related('publisher')
        .prefetch_related('authors')
        .filter(stock_quantity__gt=0)
        .order_by('title')
    )
    books = Book.objects.none()
    if query:
        books = (
            Book.objects
            .select_related('publisher')
            .prefetch_related('authors')
            .filter(stock_quantity__gt=0)
        )
        if search_choice == 'ISBNSearch':
            books = books.filter(
                isbn__icontains=normalize_isbn(query)
            )
        elif search_choice == 'titleSearch':
            books = books.filter(title__icontains=query)
        elif search_choice == 'categorySearch':
            books = books.filter(category__icontains=query)
        elif search_choice == 'authorSearch':
            books = books.filter(
                authors__author_name__icontains=query
            )
        elif search_choice == 'publisherSearch':
            books = books.filter(
                publisher__publisher_name__icontains=query
            )
        books = books.distinct().order_by('title')
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT s.ISBN AS isbn,
                   b.title AS title,
                   b.category AS category,
                   s.Items_no AS quantity,
                   b.selling_price AS unit_price,
                   s.Items_no * b.selling_price AS line_total,
                   b.stock_quantity AS stock
            FROM Shopping_Cart s
            JOIN book b ON b.ISBN = s.ISBN
            WHERE s.user_id = %s
            ORDER BY b.title
            """,
            [request.user.pk]
        )
        columns = [column[0] for column in cursor.description]
        cart_items = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]
    total = sum(item['line_total'] for item in cart_items)
    return render(request, 'html/customerDashboard.html', {
        'user': request.user,
        'books': books,
        'items': items,
        'cart_items': cart_items,
        'total': total,
        'search_choice': search_choice,
        'query': query,
        'search_performed': bool(query),
    })   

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
    if request.method == 'POST':
        username_form = UpdateUsernameForm(
            request.POST,
            instance=request.user
        )
        profile_form = UpdateProfileForm(
            request.POST,
            instance=request.user.customer
        )
        print("POST DATA:", request.POST)
        print("USERNAME VALID:", username_form.is_valid())
        print("USERNAME ERRORS:", username_form.errors)
        print("PROFILE VALID:", profile_form.is_valid())
        print("PROFILE ERRORS:", profile_form.errors)
        if username_form.is_valid() and profile_form.is_valid():
            with transaction.atomic():
                updated_user = username_form.save()
                profile_form.save()

            updated_user.refresh_from_db()
            print("USERNAME AFTER SAVE:", updated_user.username)

            messages.success(request, 'Personal information updated successfully!')
            return redirect('profile')
        messages.error(request, 'Please correct the invalid information.')
        for errors in username_form.errors.values():
            for error in errors:
                messages.error(request, error)
        for errors in profile_form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect('profile')
    return redirect('profile')
def change_password(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.user.role == 'ADMIN':
        return redirect('catalog:admin_dashboard')
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully!')
            return redirect('profile')
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect('profile')
    return redirect('profile')       

@login_required
def profile_details(request):
    if request.user.role == 'ADMIN':
        return redirect('catalog:admin_dashboard')
    
    password_form = PasswordChangeForm(request.user)

    return render(request, 'html/profile.html', {
        'user': request.user,
        'customer': request.user.customer,
        'password_form': password_form,
    })