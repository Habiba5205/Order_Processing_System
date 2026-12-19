from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def is_admin(user):
    # The single place that decides "is this user an admin?".
    return user.is_authenticated and user.is_staff


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not is_admin(request.user):
            raise PermissionDenied          # shows a 403 page
        return view(request, *args, **kwargs)
    return wrapper