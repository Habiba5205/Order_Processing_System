from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import DatabaseError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.contrib.auth import login, logout
from django.db.models import F
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import (AdminLoginForm, AuthorForm, BookForm, BookSearchForm,
                    PublisherForm, StockUpdateForm, normalize_isbn)
from .models import Book, Publisher, PublisherOrder
from .permissions import admin_required, is_admin


@login_required                      #customers AND admins can search

def search_books(request):
    search_choice = request.GET.get("searchChoice", "ISBNSearch")
    query = request.GET.get("q", "").strip()

    books = (
        Book.objects.select_related("publisher")
        .prefetch_related("authors")
    )

    # Hide out-of-stock books from customers only,admins can still see all books.
    if not is_admin(request.user):
        books = books.filter(stock_quantity__gt=0)

    if query:
        if search_choice == "ISBNSearch":
            books = books.filter(isbn__icontains=normalize_isbn(query))

        elif search_choice == "titleSearch":
            books = books.filter(title__icontains=query)

        elif search_choice == "categorySearch":
            books = books.filter(category__icontains=query)

        elif search_choice == "authorSearch":
            books = books.filter(authors__author_name__icontains=query)

        elif search_choice == "publisherSearch":
            books = books.filter(publisher__publisher_name__icontains=query)

    books = books.distinct().order_by("title")

    page_obj = Paginator(books, 20).get_page(request.GET.get("page"))

    return render(request, "html/search.html", {
        "search_choice": search_choice,
        "query": query,
        "page_obj": page_obj,
        "total": page_obj.paginator.count,
    })


@admin_required
def add_book(request):
    form = BookForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            book = form.save()
        except DatabaseError:
            messages.error(request, "The database rejected this book. Check the values and try again.")
        else:
            messages.success(request, f"Book {book.isbn} was added.")
            return redirect("catalog:admin_dashboard")
    print("BOOK FORM ERRORS:", form.errors)
    return render(request, "html/book_form.html", {"form": form, "mode": "add"})


@admin_required
def edit_book(request, isbn):
    book = get_object_or_404(Book, pk=isbn)
    form = BookForm(request.POST or None, instance=book)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except DatabaseError:
            messages.error(request, "The database rejected these changes.")
        else:
            messages.success(request, f"Book {book.isbn} was updated.")
            return redirect("catalog:admin_dashboard")
    return render(request, "html/book_form.html",
                  {"form": form, "mode": "edit", "book": book})


@admin_required
def update_stock(request, isbn):
    book = get_object_or_404(Book, pk=isbn)
    form = StockUpdateForm(request.POST or None,
                           initial={"new_quantity": book.stock_quantity})
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                # .update() sends a real UPDATE, so the DB triggers fire
                Book.objects.filter(pk=isbn).update(
                    stock_quantity=form.cleaned_data["new_quantity"])
        except DatabaseError:
            messages.error(request, "Stock update rejected: quantity cannot become negative.")
        else:
            messages.success(request, "Stock updated.")
            return redirect("catalog:admin_dashboard")
    return render(request, "html/stock_form.html", {"form": form, "book": book})


@admin_required
def publisher_orders(request):
    status = request.GET.get("status", "").upper()
    orders = (PublisherOrder.objects.select_related("book", "publisher")
              .order_by("-order_date", "-order_id"))
    if status in ("PENDING", "CONFIRMED"):
        orders = orders.filter(order_status__iexact=status)
    return render(request, "html/publisher_orders.html",
                  {"orders": orders, "status": status})


@admin_required
@require_POST
def confirm_publisher_order(request, order_id):
    try:
        updated = PublisherOrder.objects.filter(
            pk=order_id, order_status__iexact="Pending").update(order_status="Confirmed")
    except DatabaseError:
        messages.error(request, "The database could not confirm this order.")
    else:
        if updated:
            messages.success(request, f"Order {order_id} confirmed.")
        else:
            messages.error(request, "Order not found or already confirmed.")
    return redirect("catalog:publisher_orders")


@admin_required
def publisher_list(request):
    return render(request, "html/publisher_list.html",
                  {"publishers": Publisher.objects.order_by("publisher_name")})


@admin_required
def add_publisher(request):
    form = PublisherForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except DatabaseError:
            messages.error(request, "The database rejected this publisher.")
        else:
            messages.success(request, "Publisher added.")
            return redirect("catalog:publisher_list")
    return render(request, "html/publisher_form.html", {"form": form, "mode": "add"})


@admin_required
def edit_publisher(request, publisher_id):
    publisher = get_object_or_404(Publisher, pk=publisher_id)
    form = PublisherForm(request.POST or None, instance=publisher)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except DatabaseError:
            messages.error(request, "The database rejected these changes.")
        else:
            messages.success(request, "Publisher updated.")
            return redirect("catalog:publisher_list")
    return render(request, "html/publisher_form.html",
                  {"form": form, "mode": "edit", "publisher": publisher})


@admin_required
def add_author(request):
    form = AuthorForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            author = form.save()
        except DatabaseError:
            messages.error(request, "The database rejected this author.")
        else:
            messages.success(request, "Author added.")
            return redirect(
                f"{reverse('catalog:add_book')}?resume=1&author_id={author.pk}"
            )
    return render(request, "html/author_form.html", {"form": form})



def admin_login(request):
    if request.user.is_authenticated and is_admin(request.user):
        return redirect("catalog:admin_dashboard")

    form = AdminLoginForm(request.POST or None)

    next_url = request.POST.get("next") or request.GET.get("next") or ""

    # Validate next_url before using it anywhere.
    if next_url and not url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure()
    ):
        next_url = ""

    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        if next_url:
            return redirect(next_url)
        return redirect("catalog:admin_dashboard")

    return render(
        request,
        "html/login.html",
        {"form": form, "next": next_url}
    )



@require_POST
def admin_logout(request):
    logout(request)
    return redirect("catalog:admin_login")


@admin_required
def admin_dashboard(request):
    low_stock = (Book.objects.filter(stock_quantity__lte=F("threshold"))
                 .select_related("publisher").order_by("stock_quantity")[:10])
    return render(request, "html/admin_dashboard.html", {
        "book_count": Book.objects.count(),
        "pending_orders": PublisherOrder.objects.filter(
            order_status__iexact="Pending").count(),
        "low_stock_books": low_stock,
    })