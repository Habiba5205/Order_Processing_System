import re
from datetime import date

from django import forms
from django.db import transaction
from django.contrib.auth import authenticate
from .permissions import is_admin
from .models import Author, Book, BookAuthor, Publisher, CATEGORY_CHOICES


def normalize_isbn(value):
    return re.sub(r"[-\s]", "", value or "").upper()


class BookForm(forms.ModelForm):
    authors = forms.ModelMultipleChoiceField(
        queryset=Author.objects.order_by("author_name"),
        help_text="Select one or more authors.",
    )

    class Meta:
        model = Book
        fields = [
            "isbn",
            "title",
            "cover_url",
            "category",
            "publication_year",
            "selling_price",
            "stock_quantity",
            "threshold",
            "publisher",
            "authors"
        ]
        error_messages = {
            "isbn": {"unique": "A book with this ISBN already exists."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.is_editing = not self.instance._state.adding
        if self.is_editing:
            self.fields["isbn"].disabled = True          #the key is not editable
            del self.fields["stock_quantity"] 
            self.fields["authors"].initial = list(self.instance.authors.all())

    def clean_isbn(self):
        isbn = normalize_isbn(self.cleaned_data["isbn"])
        if not (re.fullmatch(r"\d{13}", isbn) or re.fullmatch(r"\d{9}[\dX]", isbn)):
            raise forms.ValidationError("ISBN must be 10 or 13 characters (digits, last may be X).")
        return isbn

    def clean_publication_year(self):
        year = self.cleaned_data["publication_year"]
        if not 1450 <= year <= date.today().year:
            raise forms.ValidationError(f"Year must be between 1450 and {date.today().year}.")
        return year

    def clean_selling_price(self):
        price = self.cleaned_data["selling_price"]
        if price <= 0:
            raise forms.ValidationError("Price must be greater than 0.")
        return price

    def clean_stock_quantity(self):
        qty = self.cleaned_data["stock_quantity"]
        if qty < 0:
            raise forms.ValidationError("Stock cannot be negative.")
        return qty

    def clean_threshold(self):
        value = self.cleaned_data["threshold"]
        if value < 0:
            raise forms.ValidationError("Threshold cannot be negative.")
        return value

    def save(self, commit=True):
        with transaction.atomic():
            book = super().save(commit=False)

            if commit:
                if self.is_editing:
                    cols = [
                        f for f in self.Meta.fields
                        if f in self.fields and f not in ("isbn", "authors")
                    ]
                    book.save(update_fields=cols)
                else:
                    book.save(force_insert=True)
                BookAuthor.objects.filter(book=book).delete()
                BookAuthor.objects.bulk_create([
                    BookAuthor(book=book, author=a)
                    for a in self.cleaned_data["authors"]
                ])
            return book


class StockUpdateForm(forms.Form):
    new_quantity = forms.IntegerField(min_value=0, label="New stock quantity")


class BookSearchForm(forms.Form):
    isbn = forms.CharField(required=False)
    title = forms.CharField(required=False)
    category = forms.ChoiceField(required=False,
                                 choices=[("", "All categories")] + CATEGORY_CHOICES)
    author = forms.CharField(required=False)
    publisher = forms.CharField(required=False)


class PublisherForm(forms.ModelForm):
    class Meta:
        model = Publisher
        fields = ["publisher_name", "address", "telephone_number"]

    def clean_publisher_name(self):
        name = self.cleaned_data["publisher_name"].strip()
        dup = Publisher.objects.filter(publisher_name__iexact=name)
        if self.instance.pk:
            dup = dup.exclude(pk=self.instance.pk)
        if dup.exists():
            raise forms.ValidationError("A publisher with this name already exists.")
        return name
    
    def clean_telephone_number(self):
        phone = self.cleaned_data["telephone_number"].strip()
        digits = re.sub(r"\D", "", phone)

        if digits.startswith("0020"):
                digits = digits[4:]
        elif digits.startswith("20"):
            digits = digits[2:]

        if digits.startswith("0"):
            digits = digits[1:]

        mobile_valid = re.fullmatch(r"1[0125]\d{8}", digits)

        landline_valid = re.fullmatch(
            r"(?:2\d{8}|3\d{7}|[456]\d{8}|[89]\d{8,9})",
            digits
        )

        if not (mobile_valid or landline_valid):
            raise forms.ValidationError(
                "Enter a valid Egyptian mobile or landline number."
            )
        return phone


class AuthorForm(forms.ModelForm):
    class Meta:
        model = Author
        fields = ["author_name"]

    def clean_author_name(self):
        name = self.cleaned_data["author_name"].strip()
        if Author.objects.filter(author_name__iexact=name).exists():
            raise forms.ValidationError("This author already exists.")
        return name


class AdminLoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = None

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        user = authenticate(username=cleaned.get("username"),
                            password=cleaned.get("password"))
        if user is None or not user.is_active:
            raise forms.ValidationError("Invalid username or password.")
        if not is_admin(user):
            raise forms.ValidationError("This account does not have admin access.")
        self.user = user
        return cleaned