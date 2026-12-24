
from datetime import date, datetime
from unittest.mock import MagicMock, call

import pytest
from django.db.models import QuerySet

from reports import queries
from catalog.models import PublisherOrder
from types import SimpleNamespace

from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory
from django.contrib.messages.storage.fallback import FallbackStorage


# --------------------------------------------------
# Report 1: Sales summary
# --------------------------------------------------

def test_sales_summary_calculations(monkeypatch):
    cursor = MagicMock()
    cursor.description = [
        ("orders_count",),
        ("total_books",),
        ("total_sales",),
    ]
    cursor.fetchone.return_value = (3, 10, 250.00)

    # _rows() uses fetchall(), so provide results for both queries.
    cursor.fetchall.side_effect = [
        [(3, 10, 250.00)],
        [
            (date(2026, 1, 1), 4, 100.00),
            (date(2026, 1, 2), 6, 150.00),
        ],
    ]

    cursor.description = [
        ("orders_count",),
        ("total_books",),
        ("total_sales",),
    ]
    cursor = MagicMock()

    cursor.fetchall.side_effect = [
        [(3, 10, 250.00)],
        [
            (date(2026, 1, 1), 4, 100.00),
            (date(2026, 1, 2), 6, 150.00),
        ],
    ]

    cursor.description = [
        ("orders_count",),
        ("total_books",),
        ("total_sales",),
    ]

    def execute_side_effect(sql, params):
        if "GROUP BY DATE" in sql:
            cursor.description = [
                ("day",),
                ("books_sold",),
                ("sales",),
            ]

    cursor.execute.side_effect = execute_side_effect

def test_sales_summary_includes_entire_end_date(monkeypatch):
    cursor = MagicMock()
    cursor.description = [
        ("orders_count",),
        ("total_books",),
        ("total_sales",),
    ]
    cursor.fetchall.side_effect = [
        [(1, 2, 50.00)],
        [],
    ]

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        "reports.queries.connection.cursor",
        lambda: cursor_context,
    )

    queries.sales_summary(
        date(2026, 1, 1),
        date(2026, 1, 5),
    )

    first_query_params = cursor.execute.call_args_list[0].args[1]
    second_query_params = cursor.execute.call_args_list[1].args[1]

    assert first_query_params == [
        date(2026, 1, 1),
        date(2026, 1, 6),
    ]

    assert second_query_params == [
        date(2026, 1, 1),
        date(2026, 1, 6),
    ]


# --------------------------------------------------
# Report 2: Top 5 customers
# --------------------------------------------------

def test_top_customers_returns_rows(monkeypatch):
    expected = [
        {
            "user_id": 1,
            "first_name": "Ali",
            "last_name": "Ahmed",
            "email": "ali@example.com",
            "orders_count": 4,
            "total_purchases": 500,
        },
        {
            "user_id": 2,
            "first_name": "Sara",
            "last_name": "Mohamed",
            "email": "sara@example.com",
            "orders_count": 2,
            "total_purchases": 300,
        },
    ]

    cursor = MagicMock()
    cursor.description = [(key,) for key in expected[0].keys()]
    cursor.fetchall.return_value = [
        tuple(row.values()) for row in expected
    ]

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        "reports.queries.connection.cursor",
        lambda: cursor_context,
    )

    result = queries.top_customers()

    assert result == expected

    sql = cursor.execute.call_args.args[0].upper()
    assert "LIMIT 5" in sql
    assert "INTERVAL 3 MONTH" in sql


# --------------------------------------------------
# Report 3: Top 3 selling books
# --------------------------------------------------

def test_top_books_filters_category_and_returns_rows(monkeypatch):
    expected = [
        {
            "isbn": "9780306406157",
            "title": "Book A",
            "category": "Science",
            "copies_sold": 20,
            "revenue": 400,
        },
        {
            "isbn": "9780306406158",
            "title": "Book B",
            "category": "Science",
            "copies_sold": 15,
            "revenue": 300,
        },
    ]

    cursor = MagicMock()
    cursor.description = [(key,) for key in expected[0].keys()]
    cursor.fetchall.return_value = [
        tuple(row.values()) for row in expected
    ]

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        "reports.queries.connection.cursor",
        lambda: cursor_context,
    )

    result = queries.top_books("Science")

    assert result == expected

    cursor.execute.assert_called_once()
    assert cursor.execute.call_args.args[1] == ["Science"]

    sql = cursor.execute.call_args.args[0].upper()
    assert "LIMIT 3" in sql
    assert "ORDER BY COPIES_SOLD DESC" in sql


# --------------------------------------------------
# Report 4: Publisher order statistics
# --------------------------------------------------

@pytest.mark.django_db
def test_book_order_stats_returns_correct_aggregates(monkeypatch):
    class FakePublisherOrders:
        def __init__(self):
            self.filtered_isbn = None

        def filter(self, **kwargs):
            self.filtered_isbn = kwargs.get("book_id")
            return self

        def aggregate(self, **kwargs):
            return {
                "times_ordered": 4,
                "total_quantity": 25,
                "pending": 2,
                "confirmed": 2,
            }

        def select_related(self, *args):
            return self

        def order_by(self, *args):
            return ["order1", "order2"]

    fake_qs = FakePublisherOrders()

    monkeypatch.setattr(
        "reports.queries.PublisherOrder.objects",
        fake_qs,
    )

    stats, orders = queries.book_order_stats("9780306406157")

    assert stats == {
        "times_ordered": 4,
        "total_quantity": 25,
        "pending": 2,
        "confirmed": 2,
    }

    assert fake_qs.filtered_isbn == "9780306406157"
    assert orders == ["order1", "order2"]


# --------------------------------------------------
# Report 5: Pending publisher orders
# --------------------------------------------------

@pytest.mark.django_db
def test_pending_orders_filters_and_orders_results(monkeypatch):
    class FakePublisherOrders:
        def __init__(self):
            self.filter_kwargs = None
            self.related_fields = None
            self.ordering = None

        def filter(self, **kwargs):
            self.filter_kwargs = kwargs
            return self

        def select_related(self, *args):
            self.related_fields = args
            return self

        def order_by(self, *args):
            self.ordering = args
            return ["pending1", "pending2"]

    fake_qs = FakePublisherOrders()

    monkeypatch.setattr(
        "reports.queries.PublisherOrder.objects",
        fake_qs,
    )

    result = queries.pending_orders()

    assert result == ["pending1", "pending2"]

    assert fake_qs.filter_kwargs == {
        "order_status__iexact": "Pending"
    }

    assert fake_qs.related_fields == ("book", "publisher")

    assert fake_qs.ordering == ("order_date", "order_id")

# --------------------------------------------------
# Report views: Access control
# --------------------------------------------------

@pytest.fixture
def request_factory():
    return RequestFactory()


@pytest.fixture
def admin_user():
    return SimpleNamespace(
        is_authenticated=True,
        role="ADMIN",
    )


@pytest.fixture
def customer_user():
    return SimpleNamespace(
        is_authenticated=True,
        role="CUSTOMER",
    )


def test_report_views_redirect_unauthenticated_users(request_factory):
    from reports import views

    report_views = [
        views.dashboard,
        views.sales_report,
        views.top_customers_report,
        views.top_books_report,
        views.book_orders_report,
        views.pending_orders_report,
    ]

    for view in report_views:
        request = request_factory.get("/reports/")
        request.user = SimpleNamespace(is_authenticated=False)

        response = view(request)

        assert response.status_code == 302
        assert response.url.startswith("/")


def test_report_views_deny_customer_access(
    request_factory,
    customer_user,
):
    from reports import views

    report_views = [
        views.dashboard,
        views.sales_report,
        views.top_customers_report,
        views.top_books_report,
        views.book_orders_report,
        views.pending_orders_report,
    ]

    for view in report_views:
        request = request_factory.get("/reports/")
        request.user = customer_user

        with pytest.raises(PermissionDenied):
            view(request)


# --------------------------------------------------
# Report views: Admin access
# --------------------------------------------------

def test_admin_can_access_all_report_views(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    # Prevent actual database queries.
    monkeypatch.setattr(
        views.queries,
        "top_customers",
        lambda: [],
    )

    monkeypatch.setattr(
        views.queries,
        "pending_orders",
        lambda: [],
    )

    # Prevent template rendering during these view tests.
    monkeypatch.setattr(
        "reports.views.render",
        lambda request, template, context=None: HttpResponse(
            status=200
        ),
    )

    report_views = [
        views.dashboard,
        views.sales_report,
        views.top_customers_report,
        views.top_books_report,
        views.book_orders_report,
        views.pending_orders_report,
    ]

    for view in report_views:
        request = request_factory.get("/reports/")
        request.user = admin_user

        response = view(request)

        assert response.status_code == 200

# --------------------------------------------------
# Report 1: Sales report view
# --------------------------------------------------

def test_sales_report_valid_dates(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    expected_summary = {
        "orders_count": 3,
        "total_books": 10,
        "total_sales": 250,
    }

    expected_daily = [
        {
            "day": date(2026, 1, 1),
            "books_sold": 4,
            "sales": 100,
        }
    ]

    called_with = {}

    def fake_sales_summary(start, end):
        called_with["dates"] = (start, end)
        return expected_summary, expected_daily

    monkeypatch.setattr(
        views.queries,
        "sales_summary",
        fake_sales_summary,
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["template"] = template
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get(
        "/reports/sales/",
        {
            "start_date": "2026-01-01",
            "end_date": "2026-01-31",
        },
    )
    request.user = admin_user

    response = views.sales_report(request)

    assert response.status_code == 200
    assert called_with["dates"] == (
        date(2026, 1, 1),
        date(2026, 1, 31),
    )
    assert captured["template"] == "html/system_reports.html"
    assert captured["context"]["summary"] == expected_summary
    assert captured["context"]["daily"] == expected_daily


def test_sales_report_invalid_date_range(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    def unexpected_query(*args):
        pytest.fail("Sales query should not execute for invalid dates")

    monkeypatch.setattr(
        views.queries,
        "sales_summary",
        unexpected_query,
    )

    monkeypatch.setattr(
        "reports.views.render",
        lambda request, template, context=None: HttpResponse(status=200),
    )

    request = request_factory.get(
        "/reports/sales/",
        {
            "start_date": "2026-02-01",
            "end_date": "2026-01-01",
        },
    )
    request.user = admin_user

    response = views.sales_report(request)

    assert response.status_code == 200


def test_sales_report_database_error(
    request_factory,
    admin_user,
    monkeypatch,
):
    from django.db import DatabaseError
    from reports import views

    def failing_query(*args):
        raise DatabaseError("Database unavailable")

    monkeypatch.setattr(
        views.queries,
        "sales_summary",
        failing_query,
    )

    monkeypatch.setattr(
        "reports.views.render",
        lambda request, template, context=None: HttpResponse(status=200),
    )

    request = request_factory.get(
        "/reports/sales/",
        {
            "start_date": "2026-01-01",
            "end_date": "2026-01-31",
        },
    )
    request.user = admin_user
    request.session = {}
    request._messages = FallbackStorage(request)

    response = views.sales_report(request)

    assert response.status_code == 200

# --------------------------------------------------
# Report 2: Top customers view
# --------------------------------------------------

def test_top_customers_report_success(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    expected_customers = [
        {
            "user_id": 1,
            "first_name": "Ali",
            "last_name": "Ahmed",
            "email": "ali@example.com",
            "orders_count": 4,
            "total_purchases": 500,
        }
    ]

    monkeypatch.setattr(
        views.queries,
        "top_customers",
        lambda: expected_customers,
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["template"] = template
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get("/reports/top-customers/")
    request.user = admin_user

    response = views.top_customers_report(request)

    assert response.status_code == 200
    assert captured["template"] == "html/system_reports.html"
    assert captured["context"]["customers"] == expected_customers


def test_top_customers_report_database_error(
    request_factory,
    admin_user,
    monkeypatch,
):
    from django.db import DatabaseError
    from django.contrib.messages.storage.fallback import FallbackStorage
    from reports import views

    def failing_query():
        raise DatabaseError("Database unavailable")

    monkeypatch.setattr(
        views.queries,
        "top_customers",
        failing_query,
    )

    monkeypatch.setattr(
        "reports.views.render",
        lambda request, template, context=None: HttpResponse(status=200),
    )

    request = request_factory.get("/reports/top-customers/")
    request.user = admin_user
    request.session = {}
    request._messages = FallbackStorage(request)

    response = views.top_customers_report(request)

    assert response.status_code == 200

# --------------------------------------------------
# Report 3: Top books view
# --------------------------------------------------

def test_top_books_report_success(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    expected_books = [
        {
            "isbn": "9780306406157",
            "title": "Book A",
            "category": "Science",
            "copies_sold": 20,
            "revenue": 400,
        }
    ]

    called_with = {}

    def fake_top_books(category):
        called_with["category"] = category
        return expected_books

    monkeypatch.setattr(
        views.queries,
        "top_books",
        fake_top_books,
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["template"] = template
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get(
        "/reports/top-books/",
        {"category": "Science"},
    )
    request.user = admin_user

    response = views.top_books_report(request)

    assert response.status_code == 200
    assert called_with["category"] == "Science"
    assert captured["template"] == "html/system_reports.html"
    assert captured["context"]["books"] == expected_books
    assert captured["context"]["category"] == "Science"


def test_top_books_report_missing_category(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    def unexpected_query(*args):
        pytest.fail("Top books query should not run without a category")

    monkeypatch.setattr(
        views.queries,
        "top_books",
        unexpected_query,
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get("/reports/top-books/")
    request.user = admin_user

    response = views.top_books_report(request)

    assert response.status_code == 200
    assert captured["context"]["books"] is None
    assert captured["context"]["category"] is None


def test_top_books_report_database_error(
    request_factory,
    admin_user,
    monkeypatch,
):
    from django.db import DatabaseError
    from django.contrib.messages.storage.fallback import FallbackStorage
    from reports import views

    def failing_query(category):
        raise DatabaseError("Database unavailable")

    monkeypatch.setattr(
        views.queries,
        "top_books",
        failing_query,
    )

    monkeypatch.setattr(
        "reports.views.render",
        lambda request, template, context=None: HttpResponse(status=200),
    )

    request = request_factory.get(
        "/reports/top-books/",
        {"category": "Science"},
    )
    request.user = admin_user
    request.session = {}
    request._messages = FallbackStorage(request)

    response = views.top_books_report(request)

    assert response.status_code == 200

# --------------------------------------------------
# Report 4: Book publisher orders view
# --------------------------------------------------

def test_book_orders_report_success(
    request_factory,
    admin_user,
    monkeypatch,
):
    from types import SimpleNamespace
    from reports import views

    selected_book = SimpleNamespace(
        isbn="9780306406157",
        title="Book A",
    )

    class FakeForm:
        def __init__(self, data=None):
            self.cleaned_data = {"book": selected_book}

        def is_valid(self):
            return True

    monkeypatch.setattr(
        views,
        "BookSelectForm",
        FakeForm,
    )

    expected_stats = {
        "times_ordered": 4,
        "total_quantity": 25,
        "pending": 2,
        "confirmed": 2,
    }

    expected_orders = ["order1", "order2"]

    called_with = {}

    def fake_book_order_stats(isbn):
        called_with["isbn"] = isbn
        return expected_stats, expected_orders

    monkeypatch.setattr(
        views.queries,
        "book_order_stats",
        fake_book_order_stats,
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["template"] = template
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get(
        "/reports/book-orders/",
        {"book": "9780306406157"},
    )
    request.user = admin_user

    response = views.book_orders_report(request)

    assert response.status_code == 200
    assert called_with["isbn"] == "9780306406157"

    assert captured["template"] == "html/system_reports.html"
    assert captured["context"]["book"] == selected_book
    assert captured["context"]["stats"] == expected_stats
    assert captured["context"]["orders"] == expected_orders


def test_book_orders_report_invalid_form(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    class FakeForm:
        def __init__(self, data=None):
            pass

        def is_valid(self):
            return False

    monkeypatch.setattr(
        views,
        "BookSelectForm",
        FakeForm,
    )

    def unexpected_query(*args):
        pytest.fail("Publisher order query should not execute for invalid form")

    monkeypatch.setattr(
        views.queries,
        "book_order_stats",
        unexpected_query,
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get("/reports/book-orders/")
    request.user = admin_user

    response = views.book_orders_report(request)

    assert response.status_code == 200
    assert captured["context"]["book"] is None
    assert captured["context"]["stats"] is None
    assert captured["context"]["orders"] is None

# --------------------------------------------------
# Report 5: Pending publisher orders view
# --------------------------------------------------

def test_pending_orders_report_success(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    expected_orders = [
        {
            "order_id": 10,
            "isbn": "9780306406157",
            "quantity": 5,
            "order_date": date(2026, 1, 10),
            "order_status": "Pending",
        },
        {
            "order_id": 11,
            "isbn": "9780306406158",
            "quantity": 3,
            "order_date": date(2026, 1, 12),
            "order_status": "Pending",
        },
    ]

    monkeypatch.setattr(
        views.queries,
        "pending_orders",
        lambda: expected_orders,
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["template"] = template
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get("/reports/pending-orders/")
    request.user = admin_user

    response = views.pending_orders_report(request)

    assert response.status_code == 200
    assert captured["template"] == "html/system_reports.html"
    assert captured["context"]["orders"] == expected_orders
    assert captured["context"]["count"] == 2


def test_pending_orders_report_empty_results(
    request_factory,
    admin_user,
    monkeypatch,
):
    from reports import views

    monkeypatch.setattr(
        views.queries,
        "pending_orders",
        lambda: [],
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get("/reports/pending-orders/")
    request.user = admin_user

    response = views.pending_orders_report(request)

    assert response.status_code == 200
    assert captured["context"]["orders"] == []
    assert captured["context"]["count"] == 0



def test_book_orders_report_database_error(
    request_factory,
    admin_user,
    monkeypatch,
):
    from types import SimpleNamespace
    from django.db import DatabaseError
    from django.contrib.messages.storage.fallback import FallbackStorage
    from reports import views

    selected_book = SimpleNamespace(isbn="9780306406157")

    class FakeForm:
        def __init__(self, data=None):
            self.cleaned_data = {"book": selected_book}

        def is_valid(self):
            return True

    monkeypatch.setattr(views, "BookSelectForm", FakeForm)

    def failing_query(isbn):
        raise DatabaseError("Database unavailable")

    monkeypatch.setattr(
        views.queries,
        "book_order_stats",
        failing_query,
    )

    captured = {}

    def fake_render(request, template, context=None):
        captured["context"] = context
        return HttpResponse(status=200)

    monkeypatch.setattr("reports.views.render", fake_render)

    request = request_factory.get("/reports/book-orders/")
    request.user = admin_user
    request.session = {}
    request._messages = FallbackStorage(request)

    response = views.book_orders_report(request)

    assert response.status_code == 200
    assert captured["context"]["book"] == selected_book
    assert captured["context"]["stats"] is None
    assert captured["context"]["orders"] is None


def test_pending_orders_report_database_error(
    request_factory,
    admin_user,
    monkeypatch,
):
    from django.db import DatabaseError
    from django.contrib.messages.storage.fallback import FallbackStorage
    from reports import views

    def failing_query():
        raise DatabaseError("Database unavailable")

    monkeypatch.setattr(
        views.queries,
        "pending_orders",
        failing_query,
    )

    monkeypatch.setattr(
        "reports.views.render",
        lambda request, template, context=None: HttpResponse(status=200),
    )

    request = request_factory.get("/reports/pending-orders/")
    request.user = admin_user
    request.session = {}
    request._messages = FallbackStorage(request)

    response = views.pending_orders_report(request)

    assert response.status_code == 200
