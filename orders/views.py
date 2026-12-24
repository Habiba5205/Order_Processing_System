import logging
from datetime import date
from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, connection
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from catalog.forms import normalize_isbn

logger = logging.getLogger(__name__)


def customer_required(view):
    """Logged-in, non-admin users only (admins do not have a cart)."""
    @login_required(login_url="login")
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if getattr(request.user, "role", None) == "ADMIN":
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def _dict_rows(cursor):
    cols = [c[0] for c in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


@customer_required
@require_POST
def add_to_cart(request):
    user_id = request.user.pk
    isbn = normalize_isbn(request.POST.get("ISBN"))
    if not isbn:
        messages.error(request, "Please provide an ISBN.")
        return redirect("view-cart")
    try:
        quantity = int(request.POST.get("quantity", ""))
        if quantity <= 0:
            raise ValueError
    except ValueError:
        messages.error(request, "Quantity must be a positive whole number.")
        return redirect("view-cart")

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT stock_quantity FROM book WHERE ISBN = %s", [isbn])
            book = cursor.fetchone()
            if book is None:
                messages.error(request, "Book not found.")
                return redirect("view-cart")
            stock = book[0]

            cursor.execute(
                "SELECT Cart_id, Items_no FROM Shopping_Cart "
                "WHERE user_id = %s AND ISBN = %s", [user_id, isbn])
            item = cursor.fetchone()

            new_quantity = quantity + (item[1] if item else 0)
            if new_quantity > stock:
                messages.error(
                    request, f"Not enough stock. Only {stock} copies available.")
                return redirect("view-cart")

            if item:
                cursor.execute(
                    "UPDATE Shopping_Cart SET Items_no = %s WHERE Cart_id = %s",
                    [new_quantity, item[0]])
            else:
                cursor.execute(
                    "INSERT INTO Shopping_Cart (user_id, ISBN, Items_no) "
                    "VALUES (%s, %s, %s)", [user_id, isbn, quantity])
    except DatabaseError:
        logger.exception("add_to_cart failed for user %s", user_id)
        messages.error(request, "Could not update your cart. Please try again.")
        return redirect("view-cart")

    messages.success(request, "Book added to your cart.")
    return redirect("view-cart")



@customer_required
def view_cart(request):
    # Load the same book data used by the customer dashboard
    from catalog.models import Book

    search_choice = request.GET.get('searchChoice', 'titleSearch')
    query = request.GET.get('q', '').strip()

    items = (
        Book.objects
        .select_related('publisher')
        .prefetch_related('authors')
        .order_by('title')
    )

    books = Book.objects.none()

    if query:
        books = Book.objects.select_related(
            'publisher'
        ).prefetch_related('authors')

        if search_choice == 'ISBNSearch':
            from catalog.forms import normalize_isbn
            books = books.filter(isbn__icontains=normalize_isbn(query))
        elif search_choice == 'titleSearch':
            books = books.filter(title__icontains=query)
        elif search_choice == 'categorySearch':
            books = books.filter(category__icontains=query)
        elif search_choice == 'authorSearch':
            books = books.filter(authors__author_name__icontains=query)
        elif search_choice == 'publisherSearch':
            books = books.filter(publisher__publisher_name__icontains=query)

        books = books.distinct().order_by('title')

    # Load cart items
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
        cart_items = _dict_rows(cursor)

    total = sum(item['line_total'] for item in cart_items)

    return render(request, "html/customerDashboard.html", {
        "user": request.user,
        "books": books,
        "items": items,
        "cart_items": cart_items,
        "total": total,
        "search_choice": search_choice,
        "query": query,
        "open_cart": True,
    })


@customer_required
@require_POST
def remove_item(request):
    isbn = normalize_isbn(request.POST.get("ISBN"))
    if not isbn:
        messages.error(request, "Please provide an ISBN.")
        return redirect("view-cart")
    with connection.cursor() as cursor:
        cursor.execute(
            "DELETE FROM Shopping_Cart WHERE user_id = %s AND ISBN = %s",
            [request.user.pk, isbn])
        removed = cursor.rowcount          # read while the cursor is open
    if removed:
        messages.success(request, "Book removed from your cart.")
    else:
        messages.error(request, "That book is not in your cart.")
    return redirect("view-cart")


@customer_required
@require_POST
def decrease_quantity(request):
    user_id = request.user.pk
    isbn = normalize_isbn(request.POST.get("ISBN"))
    if not isbn:
        messages.error(request, "Please provide an ISBN.")
        return redirect("view-cart")
    with connection.cursor() as cursor:
        cursor.execute(
            "UPDATE Shopping_Cart SET Items_no = Items_no - 1 "
            "WHERE user_id = %s AND ISBN = %s AND Items_no > 1",
            [user_id, isbn])
        if cursor.rowcount:
            messages.success(request, "Quantity decreased.")
        else:
            cursor.execute(
                "DELETE FROM Shopping_Cart "
                "WHERE user_id = %s AND ISBN = %s AND Items_no = 1",
                [user_id, isbn])
            if cursor.rowcount:
                messages.success(request, "Book removed from your cart.")
            else:
                messages.error(request, "That book is not in your cart.")
    return redirect("view-cart")
@customer_required
@require_POST
def increase_quantity(request):
    user_id = request.user.pk
    isbn = normalize_isbn(request.POST.get("ISBN"))
    if not isbn:
        messages.error(request, "Please provide an ISBN.")
        return redirect("view-cart")
    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE Shopping_Cart s
            JOIN book b ON b.ISBN = s.ISBN
            SET s.Items_no = s.Items_no + 1
            WHERE s.user_id = %s
            AND s.ISBN = %s
            AND s.Items_no < b.stock_quantity
            """,
            [user_id, isbn]
        )

        if cursor.rowcount:
            messages.success(request, "Quantity increased.")
        else:
            messages.error(request, "Book not found or available stock limit reached.")
    return redirect("view-cart")
DEMO_SUCCESS_CARD = "4242424242424242"
DEMO_DECLINED_CARD = "4000000000000002"

def validate_card_number(card_number):
    """Length check plus the Luhn checksum."""
    card_number = card_number.replace("-", "").replace(" ", "")
    if not (card_number.isascii() and card_number.isdigit()):
        return False
    if not 13 <= len(card_number) <= 19:
        return False
    checksum = 0
    for i, ch in enumerate(reversed(card_number)):
        digit = int(ch)
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def validate_expiry_date(expiry_date):
    """Expects YYYY-MM (what <input type="month"> sends). A card is valid
    through the end of its expiry month."""
    try:
        year_str, month_str = expiry_date.strip().split("-")
        year, month = int(year_str), int(month_str)
    except (ValueError, AttributeError):
        return False
    if not 1 <= month <= 12:
        return False
    today = date.today()
    if (year, month) < (today.year, today.month):
        return False
    return year <= today.year + 20



@customer_required
@require_POST
def checkout(request):
    user_id = request.user.pk
    card_number = request.POST.get("card_number", "").strip()
    expiry_date = request.POST.get("expiry_date", "").strip()

    # Normalize spaces and hyphens in the card number
    card_number = card_number.replace(" ", "").replace("-", "")

    # Validate required fields
    if not card_number or not expiry_date:
        messages.error(
            request,
            "Please provide the card number and expiry date."
        )
        return redirect("view-cart")

    if not validate_card_number(card_number):
        messages.error(request, "Invalid card number.")
        return redirect("view-cart")

    if not validate_expiry_date(expiry_date):
        messages.error(
            request,
            "The card has expired or the date is invalid (use YYYY-MM)."
        )
        return redirect("view-cart")
    '''
    # Accept only the two predefined demo cards.
     if card_number not in (DEMO_SUCCESS_CARD, DEMO_DECLINED_CARD):
        messages.error(
            request,
            "Please use one of the supported demo card numbers."
        )
        return redirect("view-cart")
    '''
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:

                #Retrieve cart items and lock their rows
                cursor.execute(
                    """
                    SELECT s.ISBN, s.Items_no,
                           b.selling_price, b.stock_quantity
                    FROM Shopping_Cart s
                    JOIN book b ON b.ISBN = s.ISBN
                    WHERE s.user_id = %s
                    FOR UPDATE
                    """,
                    [user_id]
                )

                rows = cursor.fetchall()

                if not rows:
                    messages.error(request, "Your cart is empty.")
                    return redirect("view-cart")

                # Group items by ISBN
                lines = {}

                for isbn, qty, price, stock in rows:
                    line = lines.setdefault(
                        isbn,
                        {
                            "qty": 0,
                            "price": price,
                            "stock": stock
                        }
                    )
                    line["qty"] += qty

                # Check available stock
                short = [
                    isbn
                    for isbn, line in lines.items()
                    if line["qty"] > line["stock"]
                ]

                if short:
                    messages.error(
                        request,
                        "Not enough stock for: " + ", ".join(short)
                    )
                    return redirect("view-cart")

                # Calculate total price
                total = sum(
                    line["qty"] * line["price"]
                    for line in lines.values()
                )

                #Create a pending payment record
                cursor.execute(
                    """
                    INSERT INTO Payments (Status)
                    VALUES (%s)
                    """,
                    ["PENDING"]
                )

                payment_id = cursor.lastrowid

                #Simulate the payment result
                if card_number == DEMO_DECLINED_CARD:

                    cursor.execute(
                        """
                        UPDATE Payments
                        SET Status = %s
                        WHERE Payment_id = %s
                        """,
                        ["FAILED", payment_id]
                    )

                    payment_failed = True

                else:
                    payment_failed = False

                    #Create the sales order after successful payment
                    cursor.execute(
                        """
                        INSERT INTO Sales_orders
                            (user_id, total_price)
                        VALUES (%s, %s)
                        """,
                        [user_id, total]
                    )

                    order_id = cursor.lastrowid

                    # Insert order details
                    # The existing database trigger deducts stock
                    for isbn, line in lines.items():
                        cursor.execute(
                            """
                            INSERT INTO Order_Details
                                (Order_id, ISBN, amount, unit_price)
                            VALUES (%s, %s, %s, %s)
                            """,
                            [
                                order_id,
                                isbn,
                                line["qty"],
                                line["price"]
                            ]
                        )

                    # Confirm and link the payment to the order
                    cursor.execute(
                        """
                        UPDATE Payments
                        SET Order_id = %s,
                            Status = %s
                        WHERE Payment_id = %s
                        """,
                        [order_id, "CONFIRMED", payment_id]
                    )

                    #Clear the customer's cart
                    cursor.execute(
                        """
                        DELETE FROM Shopping_Cart
                        WHERE user_id = %s
                        """,
                        [user_id]
                    )

        # The transaction has now committed successfully

    except DatabaseError as exc:
        logger.exception("Checkout failed for user %s", user_id)

        if "Stock quantity cannot be negative" in str(exc):
            messages.error(
                request,
                "Some books just ran out of stock. Please review your cart."
            )
        else:
            messages.error(
                request,
                "Checkout failed. Please try again."
            )

        return redirect("view-cart")

    if payment_failed:
        messages.error(
            request,
            f"Demo payment #{payment_id} was declined. "
            "Your cart has not been cleared."
        )
        return redirect("view-cart")

    messages.success(
        request,
        f"Payment confirmed! Order #{order_id} placed successfully."
    )

    return redirect("view-cart")


@customer_required
@require_GET
def view_past_orders(request):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                s.Order_id AS order_id,
                s.order_date,
                s.total_price,
                (
                    SELECT p.Status
                    FROM Payments p
                    WHERE p.Order_id = s.Order_id
                    ORDER BY p.Payment_id DESC
                    LIMIT 1
                ) AS payment_status,
                o.ISBN AS isbn,
                b.title,
                o.amount,
                o.unit_price,
                o.amount * o.unit_price AS line_total
            FROM Sales_orders s
            JOIN Order_Details o ON o.Order_id = s.Order_id
            JOIN book b ON b.ISBN = o.ISBN
            WHERE s.user_id = %s
            ORDER BY s.order_date DESC, s.Order_id DESC, b.title
            """,
            [request.user.pk]
        )
        rows = _dict_rows(cursor)

    orders = {}

    for r in rows:
        order = orders.setdefault(r["order_id"], {
            "order_id": r["order_id"],
            "order_date": r["order_date"],
            "total_price": r["total_price"],
            "payment_status": r["payment_status"],
            "items": [],
        })

        order["items"].append({
            "isbn": r["isbn"],
            "title": r["title"],
            "amount": r["amount"],
            "unit_price": r["unit_price"],
            "line_total": r["line_total"],
        })

    return render(
        request,
        "html/details.html",
        {"orders": list(orders.values())}
    )
