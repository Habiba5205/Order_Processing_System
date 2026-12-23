from datetime import date
import pytest
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import RequestFactory
from orders.views import add_to_cart
from orders.views import view_past_orders

from orders.views import validate_card_number, validate_expiry_date
from unittest.mock import MagicMock
from django.http import HttpResponse
from django.test import RequestFactory
from accounts.models import User
from orders.views import remove_item

from orders.views import decrease_quantity
from orders.views import checkout
from contextlib import nullcontext
from unittest.mock import MagicMock, call
from django.db import DatabaseError
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseNotAllowed
from orders.views import (
    add_to_cart,
    view_cart,
    remove_item,
    decrease_quantity,
    checkout,
    view_past_orders,
    validate_card_number,
    validate_expiry_date,
    _dict_rows,
    DEMO_DECLINED_CARD,
)


def test_checkout_missing_card_details():
    request = make_customer_request(data={
        'card_number': '',
        'expiry_date': ''
    })

    response = checkout(request)

    assert response.status_code == 302

def test_checkout_invalid_card_number():
    request = make_customer_request(data={
        'card_number': '1234567890123456',
        'expiry_date': '2027-12'
    })

    response = checkout(request)

    assert response.status_code == 302


def test_checkout_expired_card():
    request = make_customer_request(data={
        'card_number': '4532015112830366',
        'expiry_date': '2025-01'
    })

    response = checkout(request)

    assert response.status_code == 302


def test_decrease_quantity_success(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157'}
    )

    cursor = MagicMock()
    cursor.rowcount = 1

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    response = decrease_quantity(request)

    assert response.status_code == 302
    assert cursor.execute.call_count == 1
    assert 'UPDATE Shopping_Cart' in cursor.execute.call_args[0][0]


def test_decrease_quantity_removes_item(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157'}
    )

    cursor = MagicMock()
    cursor.rowcount = 0

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    response = decrease_quantity(request)

    assert response.status_code == 302
    assert cursor.execute.call_count == 2
    assert 'DELETE FROM Shopping_Cart' in cursor.execute.call_args[0][0]


def test_decrease_quantity_item_not_found(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157'}
    )

    cursor = MagicMock()
    cursor.rowcount = 0

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    response = decrease_quantity(request)

    assert response.status_code == 302
    assert cursor.execute.call_count == 2


def test_decrease_quantity_invalid_isbn():
    request = make_customer_request(data={'ISBN': ''})

    response = decrease_quantity(request)

    assert response.status_code == 302


def test_valid_card_number():
    assert validate_card_number('4532015112830366') is True


def test_invalid_card_number():
    assert validate_card_number('1234567890123456') is False


def test_card_number_with_spaces_and_dashes():
    assert validate_card_number('4532-0151-1283-0366') is True
    assert validate_card_number('4532 0151 1283 0366') is True


def test_card_number_invalid_characters():
    assert validate_card_number('4532abcd12830366') is False


def test_card_number_invalid_length():
    assert validate_card_number('123456789') is False


def test_valid_expiry_date():
    future_date = date.today().replace(day=1)

    if future_date.month == 12:
        future_date = future_date.replace(
            year=future_date.year + 1, month=1
        )
    else:
        future_date = future_date.replace(month=future_date.month + 1)

    expiry = future_date.strftime('%Y-%m')

    assert validate_expiry_date(expiry) is True


def test_expired_card():
    past_date = date.today().replace(day=1)

    if past_date.month == 1:
        past_date = past_date.replace(
            year=past_date.year - 1, month=12
        )
    else:
        past_date = past_date.replace(month=past_date.month - 1)

    expiry = past_date.strftime('%Y-%m')

    assert validate_expiry_date(expiry) is False


@pytest.mark.parametrize('expiry', [
    '2025-13',
    '2025-00',
    'invalid',
    '',
    '2025',
])
def test_invalid_expiry_date(expiry):
    assert validate_expiry_date(expiry) is False
def test_view_cart(monkeypatch):
    request = RequestFactory().get('/orders/cart/')

    request.user = User(
        user_id=1,
        username='customer1',
        role='CUSTOMER'
    )

    cursor = MagicMock()
    cursor.description = [
        ('isbn',), ('title',), ('quantity',),
        ('unit_price',), ('line_total',), ('stock',)
    ]
    cursor.fetchall.return_value = [
        ('9781234567890', 'Book A', 2, 50, 100, 10),
        ('9789876543210', 'Book B', 1, 30, 30, 5)
    ]

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    captured = {}

    def fake_render(request, template, context):
        captured['template'] = template
        captured['context'] = context
        return HttpResponse('OK')

    monkeypatch.setattr('orders.views.render', fake_render)

    from orders.views import view_cart

    response = view_cart(request)

    assert response.status_code == 200
    assert captured['template'] == 'orders/cart.html'
    assert len(captured['context']['cart_items']) == 2
    assert captured['context']['total'] == 130
def make_customer_request(method='POST', data=None):
    factory = RequestFactory()

    if method == 'POST':
        request = factory.post('/orders/add-to-cart/', data=data)
    else:
        request = factory.get('/orders/add-to-cart/')

    request.user = User(
        user_id=1,
        username='customer1',
        role='CUSTOMER'
    )
    request.session = {}
    request._messages = FallbackStorage(request)

    return request
def mock_cursor(monkeypatch, cursor):
    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    return cursor_context
def test_add_to_cart_success(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': '2'}
    )

    cursor = MagicMock()
    cursor.fetchone.side_effect = [
        (10,),  # Available stock
        None    # Book is not already in the cart
    ]

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    response = add_to_cart(request)

    assert response.status_code == 302
    assert cursor_context.__enter__.return_value.execute.call_count == 3

def test_add_to_cart_exceeds_stock(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': '11'}
    )

    cursor = MagicMock()
    cursor.fetchone.side_effect = [
        (10,),
        None
    ]

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    response = add_to_cart(request)

    assert response.status_code == 302
    assert cursor_context.__enter__.return_value.execute.call_count == 2


def test_add_to_cart_invalid_isbn():
    request = make_customer_request(
        data={'ISBN': '', 'quantity': '2'}
    )

    response = add_to_cart(request)

    assert response.status_code == 302

def test_remove_item_success(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157'}
    )

    cursor = MagicMock()
    cursor.rowcount = 1

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    response = remove_item(request)

    assert response.status_code == 302
    cursor.execute.assert_called_once()
    assert 'DELETE FROM Shopping_Cart' in cursor.execute.call_args[0][0]


def test_remove_item_not_found(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157'}
    )

    cursor = MagicMock()
    cursor.rowcount = 0

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    response = remove_item(request)

    assert response.status_code == 302
    cursor.execute.assert_called_once()


def test_remove_item_invalid_isbn():
    request = make_customer_request(data={'ISBN': ''})

    response = remove_item(request)

    assert response.status_code == 302
def test_checkout_empty_cart(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4532015112830366',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.fetchall.return_value = []

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302
    cursor.execute.assert_called_once()

    # No order or payment should be created.
    assert 'SELECT' in cursor.execute.call_args[0][0]

def test_checkout_insufficient_stock(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4532015112830366',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.fetchall.return_value = [
        ('9780306406157', 5, 50, 3)
    ]

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302

    # Only the cart SELECT should execute.
    cursor.execute.assert_called_once()

    query = cursor.execute.call_args[0][0]
    assert 'SELECT' in query
    assert 'INSERT' not in query
    assert 'DELETE' not in query
def test_view_past_orders(monkeypatch):
    request = RequestFactory().get('/orders/past-orders/')
    request.user = User(
        user_id=1,
        username='customer1',
        role='CUSTOMER'
    )

    cursor = MagicMock()
    cursor.description = [
        ('order_id',), ('order_date',), ('total_price',),
        ('payment_status',), ('isbn',), ('title',),
        ('amount',), ('unit_price',), ('line_total',)
    ]
    cursor.fetchall.return_value = [
        (42, '2026-12-10', 130, 'CONFIRMED',
         '9780306406157', 'Book A', 2, 50, 100),

        (42, '2026-12-10', 130, 'CONFIRMED',
        '9789876543210', 'Book B', 1, 30, 30),

        (43, '2026-12-15', 80, 'FAILED',
        '9780306406157', 'Book A', 1, 80, 80)
    ]
    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )
   

    captured = {}

    def fake_render(request, template, context):
        captured['template'] = template
        captured['context'] = context
        return HttpResponse('OK')

    monkeypatch.setattr('orders.views.render', fake_render)

    response = view_past_orders(request)

    orders = captured['context']['orders']

    assert response.status_code == 200
    assert captured['template'] == 'orders/details.html'

    # Two orders should be returned.
    assert len(orders) == 2

    # First order has two books.
    assert orders[0]['order_id'] == 42
    assert len(orders[0]['items']) == 2
    assert orders[0]['total_price'] == 130

    # Second order has one book.
    assert orders[1]['order_id'] == 43
    assert len(orders[1]['items']) == 1
    orders = captured['context']['orders']

    assert orders[0]['payment_status'] == 'CONFIRMED'
    assert orders[1]['payment_status'] == 'FAILED'
def test_add_to_cart_existing_item(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': '2'}
    )

    cursor = MagicMock()
    cursor.fetchone.side_effect = [
        (10,),  # Available stock
        (7, 3)   # Existing Cart_id and Items_no
    ]

    cursor_context = MagicMock()
    cursor_context.__enter__.return_value = cursor

    monkeypatch.setattr(
        'orders.views.connection.cursor',
        lambda: cursor_context
    )

    response = add_to_cart(request)

    assert response.status_code == 302
    assert cursor.execute.call_count == 3

    # Existing quantity 3 + requested quantity 2 = 5
    update_params = cursor.execute.call_args_list[2].args[1]

    assert update_params == [5, 7]
    assert 'UPDATE Shopping_Cart' in (
        cursor.execute.call_args_list[2].args[0]
    )
@pytest.mark.parametrize('quantity', [
    '0',
    '-1',
    'abc',
    '',
    '2.5',
])
def test_add_to_cart_invalid_quantity(quantity):
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': quantity}
    )

    response = add_to_cart(request)

    assert response.status_code == 302
def test_admin_cannot_access_cart():
    request = make_customer_request()
    request.user.role = 'ADMIN'

    with pytest.raises(PermissionDenied):
        view_cart(request)


def test_admin_cannot_add_to_cart():
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': '1'}
    )
    request.user.role = 'ADMIN'

    with pytest.raises(PermissionDenied):
        add_to_cart(request)


def test_admin_cannot_checkout():
    request = make_customer_request(data={
        'card_number': '4242424242424242',
        'expiry_date': '2027-12'
    })
    request.user.role = 'ADMIN'

    with pytest.raises(PermissionDenied):
        checkout(request)


def test_add_to_cart_rejects_get():
    request = make_customer_request(method='GET')

    response = add_to_cart(request)

    assert response.status_code == 405


def test_remove_item_rejects_get():
    request = make_customer_request(method='GET')

    response = remove_item(request)

    assert response.status_code == 405


def test_decrease_quantity_rejects_get():
    request = make_customer_request(method='GET')

    response = decrease_quantity(request)

    assert response.status_code == 405


def test_checkout_rejects_get():
    request = make_customer_request(method='GET')

    response = checkout(request)

    assert response.status_code == 405


def test_view_past_orders_rejects_post():
    request = make_customer_request(method='POST')

    response = view_past_orders(request)

    assert response.status_code == 405
def test_dict_rows_converts_results():
    cursor = MagicMock()

    cursor.description = [
        ('isbn',),
        ('title',),
        ('quantity',)
    ]

    cursor.fetchall.return_value = [
        ('123', 'Book A', 2),
        ('456', 'Book B', 3)
    ]

    result = _dict_rows(cursor)

    assert result == [
        {
            'isbn': '123',
            'title': 'Book A',
            'quantity': 2
        },
        {
            'isbn': '456',
            'title': 'Book B',
            'quantity': 3
        }
    ]


def test_dict_rows_empty_results():
    cursor = MagicMock()
    cursor.description = [
        ('isbn',),
        ('title',)
    ]
    cursor.fetchall.return_value = []

    assert _dict_rows(cursor) == []
def test_add_to_cart_book_not_found(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': '2'}
    )

    cursor = MagicMock()
    cursor.fetchone.return_value = None

    mock_cursor(monkeypatch, cursor)

    response = add_to_cart(request)

    assert response.status_code == 302
    cursor.execute.assert_called_once()


def test_add_to_cart_database_error(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': '2'}
    )

    cursor = MagicMock()
    cursor.execute.side_effect = DatabaseError('Database unavailable')

    mock_cursor(monkeypatch, cursor)

    response = add_to_cart(request)

    assert response.status_code == 302
    assert cursor.execute.call_count == 1


def test_add_to_cart_existing_item_exceeds_stock(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': '8'}
    )

    cursor = MagicMock()
    cursor.fetchone.side_effect = [
        (10,),
        (5, 5)
    ]

    mock_cursor(monkeypatch, cursor)

    response = add_to_cart(request)

    assert response.status_code == 302
    assert cursor.execute.call_count == 2


def test_add_to_cart_inserts_new_item(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '9780306406157', 'quantity': '3'}
    )

    cursor = MagicMock()
    cursor.fetchone.side_effect = [
        (10,),
        None
    ]

    mock_cursor(monkeypatch, cursor)

    response = add_to_cart(request)

    assert response.status_code == 302

    insert_call = cursor.execute.call_args_list[2]

    assert 'INSERT INTO Shopping_Cart' in insert_call.args[0]
    assert insert_call.args[1] == [1, '9780306406157', 3]
def test_view_cart_empty(monkeypatch):
    request = make_customer_request(method='GET')

    cursor = MagicMock()
    cursor.description = [
        ('isbn',), ('title',), ('quantity',),
        ('unit_price',), ('line_total',), ('stock',)
    ]
    cursor.fetchall.return_value = []

    mock_cursor(monkeypatch, cursor)

    captured = {}

    def fake_render(request, template, context):
        captured['context'] = context
        return HttpResponse('OK')

    monkeypatch.setattr('orders.views.render', fake_render)

    response = view_cart(request)

    assert response.status_code == 200
    assert captured['context']['cart_items'] == []
    assert captured['context']['total'] == 0
def test_remove_item_normalizes_isbn(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '978-0306406157'}
    )

    cursor = MagicMock()
    cursor.rowcount = 1

    mock_cursor(monkeypatch, cursor)

    response = remove_item(request)

    assert response.status_code == 302

    params = cursor.execute.call_args.args[1]

    assert params == [1, '9780306406157']
def test_decrease_quantity_normalizes_isbn(monkeypatch):
    request = make_customer_request(
        data={'ISBN': '978-0306406157'}
    )

    cursor = MagicMock()
    cursor.rowcount = 1

    mock_cursor(monkeypatch, cursor)

    response = decrease_quantity(request)

    assert response.status_code == 302

    params = cursor.execute.call_args.args[1]

    assert params == [1, '9780306406157']
@pytest.mark.parametrize('card_number', [
    'abcdefghijklmnop',
    '123456789012',
    '123456789012345678901',
    '１２３４５６７８９０１２３４５６',
    '4532abcd12830366',
])
def test_card_number_rejects_invalid_values(card_number):
    assert validate_card_number(card_number) is False


def test_card_number_accepts_demo_success_card():
    assert validate_card_number('4242424242424242') is True


def test_card_number_accepts_demo_declined_card():
    assert validate_card_number(DEMO_DECLINED_CARD) is True


def test_card_number_accepts_spaces_and_dashes_combined():
    assert validate_card_number('4242-4242 4242-4242') is True
@pytest.mark.parametrize('expiry', [
    None,
    '2027/12',
    '2027-12-01',
    '2027-abc',
    '2027--12',
    '2027-',
    '-12',
    '2027-99',
])
def test_expiry_rejects_malformed_values(expiry):
    assert validate_expiry_date(expiry) is False


def test_expiry_accepts_current_month():
    expiry = date.today().strftime('%Y-%m')

    assert validate_expiry_date(expiry) is True


def test_expiry_rejects_more_than_twenty_years_ahead():
    year = date.today().year + 21
    expiry = f'{year}-12'

    assert validate_expiry_date(expiry) is False


def test_expiry_accepts_twenty_years_ahead():
    year = date.today().year + 20
    expiry = f'{year}-12'

    assert validate_expiry_date(expiry) is True
def test_checkout_missing_card_number():
    request = make_customer_request(data={
        'card_number': '',
        'expiry_date': '2027-12'
    })

    response = checkout(request)

    assert response.status_code == 302
def test_checkout_missing_expiry_date():
    request = make_customer_request(data={
        'card_number': '4242424242424242',
        'expiry_date': ''
    })

    response = checkout(request)

    assert response.status_code == 302
def test_checkout_declined_payment_preserves_cart(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4000000000000002',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.fetchall.return_value = [
        ('9780306406157', 2, 50, 10)
    ]
    cursor.lastrowid = 100

    mock_cursor(monkeypatch, cursor)

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302
    assert cursor.execute.call_count == 3

    queries = [
        c.args[0] for c in cursor.execute.call_args_list
    ]

    assert 'SELECT' in queries[0]
    assert 'INSERT INTO Payments' in queries[1]
    assert 'UPDATE Payments' in queries[2]

    assert cursor.execute.call_args_list[1].args[1] == ['PENDING']
    assert cursor.execute.call_args_list[2].args[1] == [
        'FAILED', 100
    ]

    assert not any('DELETE FROM Shopping_Cart' in q for q in queries)
    assert not any('INSERT INTO Sales_orders' in q for q in queries)
def test_checkout_multiple_books(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4242424242424242',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.fetchall.return_value = [
        ('9780306406157', 2, 50, 10),
        ('9789876543210', 3, 30, 10)
    ]
    cursor.lastrowid = 42

    mock_cursor(monkeypatch, cursor)

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302

    queries = [
        c.args[0] for c in cursor.execute.call_args_list
    ]

    assert len(queries) == 7

    assert 'INSERT INTO Payments' in queries[1]
    assert 'INSERT INTO Sales_orders' in queries[2]
    assert 'INSERT INTO Order_Details' in queries[3]
    assert 'INSERT INTO Order_Details' in queries[4]
    assert 'UPDATE Payments' in queries[5]
    assert 'DELETE FROM Shopping_Cart' in queries[6]

    order_params = cursor.execute.call_args_list[2].args[1]

    # (2 * 50) + (3 * 30) = 190
    assert order_params == [1, 190]

    first_details = cursor.execute.call_args_list[3].args[1]
    second_details = cursor.execute.call_args_list[4].args[1]

    assert first_details == [42, '9780306406157', 2, 50]
    assert second_details == [42, '9789876543210', 3, 30]
def test_checkout_groups_duplicate_isbn_rows(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4242424242424242',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.fetchall.return_value = [
        ('9780306406157', 2, 50, 10),
        ('9780306406157', 3, 50, 10)
    ]
    cursor.lastrowid = 42

    mock_cursor(monkeypatch, cursor)

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302

    # Total quantity is 5, so total price is 250.
    order_params = cursor.execute.call_args_list[2].args[1]
    assert order_params == [1, 250]

    # Only one order detail should be inserted.
    details_calls = [
        c for c in cursor.execute.call_args_list
        if 'INSERT INTO Order_Details' in c.args[0]
    ]

    assert len(details_calls) == 1
    assert details_calls[0].args[1] == [
        42, '9780306406157', 5, 50
    ]
def test_checkout_multiple_books_insufficient_stock(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4242424242424242',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.fetchall.return_value = [
        ('9780306406157', 2, 50, 10),
        ('9789876543210', 5, 30, 3)
    ]

    mock_cursor(monkeypatch, cursor)

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302
    cursor.execute.assert_called_once()

    assert 'SELECT' in cursor.execute.call_args.args[0]
def test_checkout_database_error(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4242424242424242',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.execute.side_effect = DatabaseError('Database unavailable')

    mock_cursor(monkeypatch, cursor)

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302
    cursor.execute.assert_called_once()
def test_checkout_negative_stock_database_error(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4242424242424242',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.fetchall.return_value = [
        ('9780306406157', 2, 50, 10)
    ]

    def execute_side_effect(query, params=None):
        if 'INSERT INTO Order_Details' in query:
            raise DatabaseError('Stock quantity cannot be negative')

    cursor.execute.side_effect = execute_side_effect

    mock_cursor(monkeypatch, cursor)

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302
def test_checkout_accepts_other_valid_luhn_card(monkeypatch):
    request = make_customer_request(data={
        'card_number': '4532015112830366',
        'expiry_date': '2027-12'
    })

    cursor = MagicMock()
    cursor.fetchall.return_value = [
        ('9780306406157', 1, 50, 10)
    ]
    cursor.lastrowid = 42

    mock_cursor(monkeypatch, cursor)

    monkeypatch.setattr(
        'orders.views.transaction.atomic',
        nullcontext
    )

    response = checkout(request)

    assert response.status_code == 302

    queries = [
        c.args[0] for c in cursor.execute.call_args_list
    ]

    assert any('INSERT INTO Sales_orders' in q for q in queries)
def test_view_past_orders_empty(monkeypatch):
    request = make_customer_request(method='GET')

    cursor = MagicMock()
    cursor.description = [
        ('order_id',), ('order_date',), ('total_price',),
        ('payment_status',), ('isbn',), ('title',),
        ('amount',), ('unit_price',), ('line_total',)
    ]
    cursor.fetchall.return_value = []

    mock_cursor(monkeypatch, cursor)

    captured = {}

    def fake_render(request, template, context):
        captured['context'] = context
        return HttpResponse('OK')

    monkeypatch.setattr('orders.views.render', fake_render)

    response = view_past_orders(request)

    assert response.status_code == 200
    assert captured['context']['orders'] == []

def test_view_past_orders_null_payment_status(monkeypatch):
    request = make_customer_request(method='GET')

    cursor = MagicMock()
    cursor.description = [
        ('order_id',), ('order_date',), ('total_price',),
        ('payment_status',), ('isbn',), ('title',),
        ('amount',), ('unit_price',), ('line_total',)
    ]

    cursor.fetchall.return_value = [
        (
            42, '2026-12-10', 100, None,
            '9780306406157', 'Book A', 2, 50, 100
        )
    ]

    mock_cursor(monkeypatch, cursor)

    captured = {}

    def fake_render(request, template, context):
        captured['context'] = context
        return HttpResponse('OK')

    monkeypatch.setattr('orders.views.render', fake_render)

    response = view_past_orders(request)

    assert response.status_code == 200

    orders = captured['context']['orders']

    assert len(orders) == 1
    assert orders[0]['payment_status'] is None