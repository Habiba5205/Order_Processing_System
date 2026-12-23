import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from catalog.models import Publisher

User = get_user_model()


@pytest.mark.django_db
def test_admin_login_redirects_authenticated_admin(client):
    admin = User.objects.create_user(
        username="alreadyadmin",
        password="StrongPassword123!",
        role="ADMIN",
    )
    client.force_login(admin)

    response = client.get(reverse("catalog:admin_login"))

    assert response.status_code == 302
    assert response.url == reverse("catalog:admin_dashboard")


@pytest.mark.django_db
def test_admin_login_preserves_next_on_get(client):
    response = client.get(
        reverse("catalog:admin_login"),
        {"next": "/orders/"},
    )

    assert response.status_code == 200
    assert response.context["next"] == "/orders/"


@pytest.mark.django_db
def test_admin_login_rejects_external_next_url(client):
    response = client.post(
        reverse("catalog:admin_login"),
        {
            "username": "someadmin",
            "password": "StrongPassword123!",
            "next": "https://malicious.example.com",
        },
    )

    # An invalid next URL must never become the redirect destination.
    assert response.status_code == 200
    assert "malicious.example.com" not in response.content.decode()


@pytest.mark.django_db
def test_admin_logout_unauthenticated_user(client):
    response = client.post(reverse("catalog:admin_logout"))

    assert response.status_code == 302
    assert response.url == reverse("catalog:admin_login")


@pytest.mark.django_db
def test_admin_logout_rejects_get_request(client):
    response = client.get(reverse("catalog:admin_logout"))

    assert response.status_code == 405


@pytest.mark.django_db
def test_publisher_list_orders_publishers_by_name(client):
    admin = User.objects.create_user(
        username="publisherlistadmin",
        password="StrongPassword123!",
        role="ADMIN",
    )
    client.force_login(admin)

    Publisher.objects.create(
        publisher_name="Zebra Publishing",
        address="Alexandria",
        telephone_number="01234567890",
    )
    Publisher.objects.create(
        publisher_name="Alpha Publishing",
        address="Cairo",
        telephone_number="01123456789",
    )

    response = client.get(reverse("catalog:publisher_list"))

    assert response.status_code == 200

    publishers = list(response.context["publishers"])

    assert publishers[0].publisher_name == "Alpha Publishing"
    assert publishers[1].publisher_name == "Zebra Publishing"