from django.contrib import messages
from django.db import DatabaseError
from django.shortcuts import render

from catalog.permissions import admin_required

from . import queries
from .forms import BookSelectForm, CategoryForm, DateRangeForm

DB_ERROR = "Could not generate the report. Check that the sales tables exist."


@admin_required
def dashboard(request):
    return render(request, "html/admin_dashboard.html")


@admin_required
def sales_report(request):
    form = DateRangeForm(request.GET or None)
    summary = daily = None
    if form.is_valid():
        cd = form.cleaned_data
        try:
            summary, daily = queries.sales_summary(cd["start_date"], cd["end_date"])
        except DatabaseError:
            messages.error(request, DB_ERROR)
    return render(request, "html/system_reports.html",
                  {"form": form, "summary": summary, "daily": daily})


@admin_required
def top_customers_report(request):
    customers = []
    try:
        customers = queries.top_customers()
    except DatabaseError:
        messages.error(request, DB_ERROR)
    return render(request, "html/system_reports.html", {"customers": customers})


@admin_required
def top_books_report(request):
    form = CategoryForm(request.GET or None)
    books = category = None
    if form.is_valid():
        category = form.cleaned_data["category"]
        try:
            books = queries.top_books(category)
        except DatabaseError:
            messages.error(request, DB_ERROR)
    return render(request, "html/system_reports.html",
                  {"form": form, "books": books, "category": category})


@admin_required
def book_orders_report(request):
    form = BookSelectForm(request.GET or None)
    book = stats = orders = None
    if form.is_valid():
        book = form.cleaned_data["book"]
        try:
            stats, orders = queries.book_order_stats(book.isbn)
        except DatabaseError:
            messages.error(request,DB_ERROR)
    return render(request, "html/system_reports.html",
                  {"form": form, "book": book, "stats": stats, "orders": orders})


@admin_required
def pending_orders_report(request):
    orders=[]
    try:
        orders = queries.pending_orders()
    except DatabaseError:
        messages.error(request,DB_ERROR)
    return render(request, "html/system_reports.html",
                  {"orders": orders, "count": len(orders)})