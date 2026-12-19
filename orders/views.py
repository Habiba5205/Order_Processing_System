from django.shortcuts import render,redirect
from django.contrib import messages
from django.db import connection,transaction
from datetime import date




def add_to_cart(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user_id = request.user.pk
    if not user_id:
        return redirect('login')
    if request.method == 'POST':
        isbn = request.POST.get('ISBN')
        quantity = request.POST.get('quantity')
    else:
        messages.error(request,'Invalid request method')
        return redirect('view-cart')
    if not isbn or not quantity:
        messages.error(request, 'Please provide ISBN and quantity')
        return redirect('view-cart')
    try:
        quantity = int(quantity)
        if quantity <= 0:
            raise ValueError
    except ValueError:
        messages.error(request,'Quantity must be a posistive integer')
        return redirect('view-cart')
    with connection.cursor() as cursor:
        cursor.execute(
            "Select ISBN, title,stock_quantity from book where ISBn = %s",[isbn]
        )
        book = cursor.fetchone()
    if book is None:
        messages.error(request, 'Book not found')
        return redirect('view-cart')
    if quantity > book[2]:
        messages.error(request,'No enough stock')
        return redirect('view-cart')
    with connection.cursor() as cursor:
        cursor.execute(
            "Select Cart_id,Items_no from Shopping_Cart where user_id = %s and ISBN = %s",[user_id,isbn]
        )
        cart_item = cursor.fetchone()
    if cart_item:
        new_quantity = cart_item[1] + quantity
        if new_quantity > book[2]:
            messages.error(request,'No enough stock')
            return redirect('view-cart')
        with connection.cursor() as cursor:
                cursor.execute(
                    "Update Shopping_Cart set Items_no = %s where Cart_id = %s",[new_quantity,cart_item[0]]
                )
        messages.success(request,'Added to cart successfully')
        return redirect('view-cart')
    else:
        with connection.cursor() as cursor:
                cursor.execute(
                    "Insert into Shopping_Cart(user_id,ISBN,Items_no) Values (%s,%s,%s)",[user_id,isbn,quantity]
                )
        messages.success(request,'Book added to cart successfully')
        return redirect('view-cart')

def view_cart(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user_id = request.user.pk
    if not user_id:
        return redirect('login')
    with connection.cursor() as cursor:
        cursor.execute(
            "select s.ISBN,b.title,s.Items_no,b.selling_price from Shopping_Cart s join book b on s.ISBN = b.ISBN where s.user_id = %s ",[user_id]
        )
        cart_items = cursor.fetchall()
    total = 0
    for item in cart_items:
        total += item[2]*item[3]
    return render(request, 'orders/cart.html',{
        'cart_items' : cart_items,
        'total':total
    })

def remove_item(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user_id = request.user.pk
    if not user_id:
        return redirect('login')
    if request.method == 'POST':
        isbn = request.POST.get('ISBN')

    else:
        messages.error(request,'Invalid request method')
        return redirect('view-cart')
    if not isbn:
        messages.error(request, 'Please provide ISBN')
        return redirect('view-cart')
    with connection.cursor() as cursor:
        cursor.execute(
            "Delete from Shopping_Cart where user_id = %s and ISBN = %s",[user_id,isbn]
        )
    if cursor.rowcount == 0:
        messages.error(request,'Book not in your cart!')
    else:
        messages.success(request,'Book removed successfully')
    return redirect('view-cart')

def decrease_quantity(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user_id = request.user.pk
    if not user_id:
        return redirect('login')
    if request.method == 'POST':
        isbn = request.POST.get('ISBN')

    else:
        messages.error(request,'Invalid request method')
        return redirect('view-cart')
    if not isbn:
        messages.error(request, 'Please provide ISBN')
        return redirect('view-cart')
    with connection.cursor() as cursor:
        cursor.execute(
            "select Items_no from Shopping_Cart where user_id = %s and ISBN = %s",[user_id,isbn]
        )
        cart_item = cursor.fetchone()
    if cart_item is None:
        messages.error(request,'Book not found in your cart')
        return redirect('view-cart')
    if cart_item[0] == 1:
        with connection.cursor() as cursor:
            cursor.execute(
                "Delete from Shopping_Cart where user_id = %s and ISBN = %s",[user_id,isbn]
            )
            messages.success(request,'Book removed from cart')
    else:
        with connection.cursor() as cursor:
            cursor.execute(
                "update Shopping_Cart set Items_no = Items_no-1 where user_id = %s and ISBN =%s",[user_id,isbn]
            )
        messages.success(request,'Quantity decreased successfully!')
    return redirect('view-cart')

def validate_card_number(card_number):
    card_number = card_number.replace('-','').replace(' ','')
    if not card_number.isdigit() or not 13 <= len(card_number) <= 19:
        return False
    digits = [int(digit) for digit in card_number]
    checksum = 0

    for i, digit in enumerate(reversed(digits)):
        if i % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9

        checksum += digit

    return checksum % 10 == 0
def validate_expiry_date(expiry_date):
    try:
        year,month = map(int, expiry_date.split('-'))
        if month < 1 or month > 12 :
            return False
        td = date.today()
        if year < td.year or (year == td.year and month < td.month):
            return False
        return True
    except(ValueError,AttributeError):
        return False
    
def checkout(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user_id = request.user.pk
    if not user_id:
        return redirect('login')
    if request.method != 'POST':
        messages.error(request,'Invalid request method')
        return redirect('view-cart')
    card_number = request.POST.get('card_number')
    expiry_date = request.POST.get('expiry_date')
    if not card_number or not expiry_date:
        messages.error(request,'Please provide card number and expiry date')
        return redirect('view-cart')
    if not validate_card_number(card_number) or not validate_expiry_date(expiry_date):
        messages.error(request,'Inavlid card number or expriry date')
        return redirect('view-cart')
    with connection.cursor() as cursor:
        cursor.execute(
        "select s.ISBN,s.Items_no,b.selling_price,b.stock_quantity from Shopping_Cart s join book b on s.ISBN = b.ISBN where s.user_id = %s",[user_id]
        )
        cart_items=cursor.fetchall()
    if not cart_items:
        messages.error(request,'Your cart is empty!')
        return redirect('view-cart')
    for item in cart_items:
        quantity = item[1]
        stock = item[3]
        if quantity > stock:
            messages.error(request,f'No enough stock for{item[0]}')
            return redirect('view-cart')
    total = 0
    for item in cart_items:
        total += item[1]*item[2]
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "Insert into Sales_orders(user_id,total_price) values(%s,%s)",[user_id,total]
                )
                order_id = cursor.lastrowid #last is generated
                for item in cart_items:
                    isbn = item[0]
                    quantity = item[1]
                    price = item[2]
                    cursor.execute(
                        "Insert into Order_Details(order_id,ISBN,amount,unit_price) values(%s,%s,%s,%s)",[order_id,isbn,quantity,price]
                    )
                cursor.execute(
                    "Insert into Payments(Order_id,Status) values(%s,%s)",[order_id,'CONFIRMED']
                )
                cursor.execute(
                    "Delete from Shopping_Cart where user_id = %s",[user_id]
                )
    except Exception:
        messages.error(request,'Checkout failed.Please try again')
        return redirect('view-cart')
    messages.success(request,'Order placed successfully!')
    return redirect ('view-cart')

def view_past_orders(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user_id = request.user.pk
    if not user_id:
        return redirect('login')
    if request.method != 'GET':
        messages.error(request,'Invalid request method')
        return redirect('view-cart')
    with connection.cursor() as cursor:
        cursor.execute(
            "select o.Order_id,s.order_date,o.ISBN,b.title,o.amount,o.unit_price,s.total_price from book b join Order_Details o on b.ISBN = o.ISBN join Sales_orders s on s.order_id = o.order_id  where s.user_id = %s order by s.order_date desc",[user_id]
        )
        details = cursor.fetchall()
    return render(request, 'orders/details.html',{
            'details' : details,
        })
    