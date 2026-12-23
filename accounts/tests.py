import pytest
from django.urls import reverse
from django.contrib.auth import get_user_model
from accounts.models import Customer
from unittest.mock import patch
from accounts.models import Customer
from unittest.mock import patch

User = get_user_model()


@pytest.mark.django_db
def test_register_success(client):
    response = client.post(reverse('register'), {
        'username': 'testcustomer',
        'password1': 'StrongPassword123!',
        'password2': 'StrongPassword123!',
        'first_name': 'Test',
        'last_name': 'Customer',
        'email': 'test@example.com',
        'phone_number': '0123456789',
        'shipping_address': 'Alexandria',
    })

    assert response.status_code == 302
    assert User.objects.filter(username='testcustomer').exists()

    user = User.objects.get(username='testcustomer')

    assert user.check_password('StrongPassword123!')
    assert Customer.objects.filter(user=user).exists()


@pytest.mark.django_db
def test_register_duplicate_username(client):
    User.objects.create_user(
        username='existinguser',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    response = client.post(reverse('register'), {
        'username': 'existinguser',
        'password1': 'StrongPassword123!',
        'password2': 'StrongPassword123!',
        'first_name': 'Test',
        'last_name': 'Customer',
        'email': 'another@example.com',
        'phone_number': '0123456789',
        'shipping_address': 'Alexandria',
    })

    assert response.status_code == 200
    assert User.objects.filter(username='existinguser').count() == 1


@pytest.mark.django_db
def test_login_success(client):
    User.objects.create_user(
        username='loginuser',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    response = client.post(reverse('login'), {
        'username': 'loginuser',
        'password': 'StrongPassword123!',
    })

    assert response.status_code == 302
    assert response.url == reverse('profile')

    assert '_auth_user_id' in client.session


@pytest.mark.django_db
def test_login_wrong_password(client):
    User.objects.create_user(
        username='loginuser',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    response = client.post(reverse('login'), {
        'username': 'loginuser',
        'password': 'WrongPassword123!',
    })

    assert response.status_code == 302
    assert response.url == reverse('login')
    assert '_auth_user_id' not in client.session
@pytest.mark.django_db
def test_profile_authenticated_user(client):
    user = User.objects.create_user(
        username='profileuser',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    Customer.objects.create(
        user=user,
        first_name='Test',
        last_name='Customer',
        email='profile@example.com',
        phone_number='0123456789',
        shipping_address='Alexandria'
    )

    client.force_login(user)

    response = client.get(reverse('profile'))

    assert response.status_code == 200
    assert response.context['user'] == user


@pytest.mark.django_db
def test_profile_unauthenticated_user(client):
    response = client.get(reverse('profile'))

    assert response.status_code == 302
    assert response.url == reverse('login')
@pytest.mark.django_db
def test_update_profile_invalid_data(client):
    user = User.objects.create_user(
        username='invalidupdate',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    customer = Customer.objects.create(
        user=user,
        first_name='Original',
        last_name='Customer',
        email='original@example.com',
        phone_number='0123456789',
        shipping_address='Cairo'
    )

    client.force_login(user)

    response = client.post(reverse('update_profile'), {
        'first_name': '',
        'last_name': 'Customer',
        'email': 'invalid-email',
        'phone_number': '0123456789',
        'shipping_address': 'Alexandria'
    })

    assert response.status_code == 200

    customer.refresh_from_db()

    assert customer.first_name == 'Original'
    assert customer.email == 'original@example.com'
    assert customer.shipping_address == 'Cairo'
@pytest.mark.django_db
def test_change_password_success(client):
    user = User.objects.create_user(
        username='passworduser',
        password='OldPassword123!',
        role='CUSTOMER'
    )

    client.force_login(user)

    response = client.post(reverse('change_password'), {
        'old_password': 'OldPassword123!',
        'new_password1': 'NewPassword456!',
        'new_password2': 'NewPassword456!',
    })

    assert response.status_code == 302
    assert response.url == reverse('profile')

    user.refresh_from_db()
    assert user.check_password('NewPassword456!')
@pytest.mark.django_db
def test_change_password_wrong_old_password(client):
    user = User.objects.create_user(
        username='passworduser',
        password='OldPassword123!',
        role='CUSTOMER'
    )

    client.force_login(user)

    response = client.post(reverse('change_password'), {
        'old_password': 'WrongPassword123!',
        'new_password1': 'NewPassword456!',
        'new_password2': 'NewPassword456!',
    })

    assert response.status_code == 200

    user.refresh_from_db()
    assert user.check_password('OldPassword123!')
@pytest.mark.django_db
def test_register_get(client):
    response = client.get(reverse('register'))

    assert response.status_code == 200
    assert 'user_form' in response.context
    assert 'customer_form' in response.context


@pytest.mark.django_db
def test_register_invalid_data(client):
    response = client.post(reverse('register'), {
        'username': '',
        'password1': 'StrongPassword123!',
        'password2': 'DifferentPassword123!',
    })

    assert response.status_code == 200
    assert not User.objects.filter(username='').exists()


@pytest.mark.django_db
def test_login_get(client):
    response = client.get(reverse('login'))

    assert response.status_code == 200


@pytest.mark.django_db
def test_admin_login_success(client):
    User.objects.create_user(
        username='adminuser',
        password='StrongPassword123!',
        role='ADMIN'
    )

    response = client.post(reverse('login'), {
        'username': 'adminuser',
        'password': 'StrongPassword123!',
    })

    assert response.status_code == 302
    assert response.url == reverse('catalog:admin_dashboard')
    assert '_auth_user_id' in client.session
@pytest.mark.django_db
def test_profile_admin_redirect(client):
    admin = User.objects.create_user(
        username='profileadmin',
        password='StrongPassword123!',
        role='ADMIN'
    )

    client.force_login(admin)

    response = client.get(reverse('profile'))

    assert response.status_code == 302
    assert response.url == reverse('catalog:admin_dashboard')
@pytest.mark.django_db
def test_logout_authenticated_user_clears_cart(client):
    user = User.objects.create_user(
        username='logoutuser',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    client.force_login(user)

    with patch('accounts.views.Shopping_Cart.objects.filter') as mock_filter:
        response = client.get(reverse('logout'))

        mock_filter.assert_called_once_with(user_id=user.pk)
        mock_filter.return_value.delete.assert_called_once()

    assert response.status_code == 302
    assert response.url == reverse('login')
    assert '_auth_user_id' not in client.session


@pytest.mark.django_db
def test_logout_unauthenticated_user(client):
    with patch('accounts.views.Shopping_Cart.objects.filter') as mock_filter:
        response = client.get(reverse('logout'))

        mock_filter.assert_not_called()

    assert response.status_code == 302
    assert response.url == reverse('login')
@pytest.mark.django_db
def test_update_profile_unauthenticated_user(client):
    response = client.get(reverse('update_profile'))

    assert response.status_code == 302
    assert response.url == reverse('login')


@pytest.mark.django_db
def test_update_profile_admin_redirect(client):
    admin = User.objects.create_user(
        username='updateadmin',
        password='StrongPassword123!',
        role='ADMIN'
    )

    client.force_login(admin)

    response = client.get(reverse('update_profile'))

    assert response.status_code == 302
    assert response.url == reverse('catalog:admin_dashboard')


@pytest.mark.django_db
def test_update_profile_get(client):
    user = User.objects.create_user(
        username='getprofileuser',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    Customer.objects.create(
        user=user,
        first_name='Test',
        last_name='Customer',
        email='getprofile@example.com',
        phone_number='0123456789',
        shipping_address='Alexandria'
    )

    client.force_login(user)

    response = client.get(reverse('update_profile'))

    assert response.status_code == 200
    assert 'form' in response.context
@pytest.mark.django_db
def test_change_password_unauthenticated_user(client):
    response = client.get(reverse('change_password'))

    assert response.status_code == 302
    assert response.url == reverse('login')


@pytest.mark.django_db
def test_change_password_get(client):
    user = User.objects.create_user(
        username='getpassworduser',
        password='OldPassword123!',
        role='CUSTOMER'
    )

    client.force_login(user)

    response = client.get(reverse('change_password'))

    assert response.status_code == 200
    assert 'form' in response.context
@pytest.mark.django_db
def test_register_get(client):
    response = client.get(reverse('register'))

    assert response.status_code == 200
    assert 'user_form' in response.context
    assert 'customer_form' in response.context


@pytest.mark.django_db
def test_register_invalid_data(client):
    response = client.post(reverse('register'), {
        'username': '',
        'password1': 'StrongPassword123!',
        'password2': 'DifferentPassword123!',
    })

    assert response.status_code == 200
    assert not User.objects.filter(username='').exists()
@pytest.mark.django_db
def test_login_get(client):
    response = client.get(reverse('login'))

    assert response.status_code == 200


@pytest.mark.django_db
def test_admin_login_success(client):
    User.objects.create_user(
        username='adminuser',
        password='StrongPassword123!',
        role='ADMIN'
    )

    response = client.post(reverse('login'), {
        'username': 'adminuser',
        'password': 'StrongPassword123!',
    })

    assert response.status_code == 302
    assert response.url == reverse('catalog:admin_dashboard')
    assert '_auth_user_id' in client.session
@pytest.mark.django_db
def test_profile_admin_redirect(client):
    admin = User.objects.create_user(
        username='profileadmin',
        password='StrongPassword123!',
        role='ADMIN'
    )

    client.force_login(admin)

    response = client.get(reverse('profile'))

    assert response.status_code == 302
    assert response.url == reverse('catalog:admin_dashboard')
@pytest.mark.django_db
def test_logout_authenticated_user_clears_cart(client):
    user = User.objects.create_user(
        username='logoutuser',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    client.force_login(user)

    with patch('accounts.views.Shopping_Cart.objects.filter') as mock_filter:
        response = client.get(reverse('logout'))

        mock_filter.assert_called_once_with(user_id=user.pk)
        mock_filter.return_value.delete.assert_called_once()

    assert response.status_code == 302
    assert response.url == reverse('login')
    assert '_auth_user_id' not in client.session


@pytest.mark.django_db
def test_logout_unauthenticated_user(client):
    with patch('accounts.views.Shopping_Cart.objects.filter') as mock_filter:
        response = client.get(reverse('logout'))

        mock_filter.assert_not_called()

    assert response.status_code == 302
    assert response.url == reverse('login')
@pytest.mark.django_db
def test_update_profile_unauthenticated_user(client):
    response = client.get(reverse('update_profile'))

    assert response.status_code == 302
    assert response.url == reverse('login')


@pytest.mark.django_db
def test_update_profile_admin_redirect(client):
    admin = User.objects.create_user(
        username='updateadmin',
        password='StrongPassword123!',
        role='ADMIN'
    )

    client.force_login(admin)

    response = client.get(reverse('update_profile'))

    assert response.status_code == 302
    assert response.url == reverse('catalog:admin_dashboard')


@pytest.mark.django_db
def test_update_profile_get(client):
    user = User.objects.create_user(
        username='getprofileuser',
        password='StrongPassword123!',
        role='CUSTOMER'
    )

    Customer.objects.create(
        user=user,
        first_name='Test',
        last_name='Customer',
        email='getprofile@example.com',
        phone_number='0123456789',
        shipping_address='Alexandria'
    )

    client.force_login(user)

    response = client.get(reverse('update_profile'))

    assert response.status_code == 200
    assert 'form' in response.context
@pytest.mark.django_db
def test_change_password_unauthenticated_user(client):
    response = client.get(reverse('change_password'))

    assert response.status_code == 302
    assert response.url == reverse('login')


@pytest.mark.django_db
def test_change_password_get(client):
    user = User.objects.create_user(
        username='getpassworduser',
        password='OldPassword123!',
        role='CUSTOMER'
    )

    client.force_login(user)

    response = client.get(reverse('change_password'))

    assert response.status_code == 200
    assert 'form' in response.context