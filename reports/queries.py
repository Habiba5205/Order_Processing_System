from datetime import timedelta
from django.db import connection
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from catalog.models import PublisherOrder

def _rows(cursor):
    cols = [c[0] for c in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


#Report 1: total books sold and total sales between two dates (inclusive)
def sales_summary(start, end):
    end_exclusive = end + timedelta(days=1)      # include the whole end day
    with connection.cursor() as cur:
        cur.execute("""
            SELECT COUNT(DISTINCT so.Order_id)            AS orders_count,
                   COALESCE(SUM(od.amount), 0)            AS total_books,
                   COALESCE(SUM(od.amount * od.unit_price), 0) AS total_sales
            FROM Sales_orders so
            JOIN Order_Details od ON od.Order_id = so.Order_id
            WHERE so.order_date >= %s AND so.order_date < %s
        """, [start, end_exclusive])
        summary = _rows(cur)[0]

        cur.execute("""
            SELECT DATE(so.order_date)                AS day,
                   SUM(od.amount)                     AS books_sold,
                   SUM(od.amount * od.unit_price)     AS sales
            FROM Sales_orders so
            JOIN Order_Details od ON od.Order_id = so.Order_id
            WHERE so.order_date >= %s AND so.order_date < %s
            GROUP BY DATE(so.order_date)
            ORDER BY day
        """, [start, end_exclusive])
        daily = _rows(cur)
    return summary, daily 


#Report 2: top 5 customers by purchase amount, last 3 months
def top_customers():
    with connection.cursor() as cur:
        cur.execute("""
            SELECT c.user_id, c.first_name, c.last_name, c.email,
                   COUNT(*)            AS orders_count,
                   SUM(so.total_price) AS total_purchases
            FROM Sales_orders so
            JOIN Customers c ON c.user_id = so.user_id
            WHERE so.order_date >= DATE_SUB(NOW(), INTERVAL 3 MONTH)
            GROUP BY c.user_id, c.first_name, c.last_name, c.email
            ORDER BY total_purchases DESC, c.user_id
            LIMIT 5
        """)
        return _rows(cur)


#Report 3: top 3 selling books in a category, by copies sold
def top_books(category):
    with connection.cursor() as cur:
        cur.execute("""
            SELECT b.ISBN AS isbn, b.title, b.category,
                   SUM(od.amount)                 AS copies_sold,
                   SUM(od.amount * od.unit_price) AS revenue
            FROM book b
            JOIN Order_Details od ON od.ISBN = b.ISBN
            WHERE b.category = %s
            GROUP BY b.ISBN, b.title, b.category
            ORDER BY copies_sold DESC, b.title
            LIMIT 3
        """, [category])
        return _rows(cur)


#Report 4: how many times a book was ordered from its publisher
def book_order_stats(isbn):
    qs = PublisherOrder.objects.filter(book_id=isbn)
    stats = qs.aggregate(
        times_ordered=Count("order_id"),
        total_quantity=Coalesce(Sum("quantity"), 0),
        pending=Count("order_id", filter=Q(order_status__iexact="Pending")),
        confirmed=Count("order_id", filter=Q(order_status__iexact="Confirmed")),
    )
    orders = qs.select_related("publisher").order_by("-order_date", "-order_id")
    return stats, orders


#Report 5: pending (unconfirmed) publisher orders
def pending_orders():
    return (PublisherOrder.objects.filter(order_status__iexact="Pending")
            .select_related("book", "publisher")
            .order_by("order_date", "order_id"))