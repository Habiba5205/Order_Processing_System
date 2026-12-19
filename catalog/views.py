from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import DatabaseError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import BookForm, BookSearchForm, StockUpdateForm, normalize_isbn
from .models import Book, PublisherOrder
from .permissions import admin_required


@login_required                      #customers AND admins can search
def search_books(request):
    form = BookSearchForm(request.GET)
    books = Book.objects.select_related("publisher").prefetch_related("authors")

    if form.is_valid():
        cd = form.cleaned_data
        if cd["isbn"]:
            books = books.filter(isbn__icontains=normalize_isbn(cd["isbn"]))
        if cd["title"]:
            books = books.filter(title__icontains=cd["title"])
        if cd["category"]:
            books = books.filter(category=cd["category"])
        if cd["author"]:
            books = books.filter(authors__author_name__icontains=cd["author"])
        if cd["publisher"]:
            books = books.filter(publisher__publisher_name__icontains=cd["publisher"])

    books = books.distinct().order_by("title")
    page_obj = Paginator(books, 20).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "catalog/search.html", {
        "form": form,
        "page_obj": page_obj,
        "total": page_obj.paginator.count,
        "querystring": params.urlencode(),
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
            return redirect(f"{reverse('catalog:search')}?isbn={book.isbn}")
    return render(request, "catalog/book_form.html", {"form": form, "mode": "add"})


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
            return redirect(f"{reverse('catalog:search')}?isbn={book.isbn}")
    return render(request, "catalog/book_form.html",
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
            return redirect(f"{reverse('catalog:search')}?isbn={isbn}")
    return render(request, "catalog/stock_form.html", {"form": form, "book": book})


@admin_required
def publisher_orders(request):
    status = request.GET.get("status", "").upper()
    orders = (PublisherOrder.objects.select_related("book", "publisher")
              .order_by("-order_date", "-order_id"))
    if status in ("PENDING", "CONFIRMED"):
        orders = orders.filter(order_status=status)
    return render(request, "catalog/publisher_orders.html",
                  {"orders": orders, "status": status})


@admin_required
@require_POST
def confirm_publisher_order(request, order_id):
    # Only change the status. The DB trigger adds the quantity to stock,
    # so adding it here as well would count it twice
    try:
        updated = PublisherOrder.objects.filter(
            pk=order_id, order_status="PENDING").update(order_status="CONFIRMED")
    except DatabaseError:
        messages.error(request, "The database could not confirm this order.")
    else:
        if updated:
            messages.success(request, f"Order {order_id} confirmed.")
        else:
            messages.error(request, "Order not found or already confirmed.")
    return redirect("catalog:publisher_orders")