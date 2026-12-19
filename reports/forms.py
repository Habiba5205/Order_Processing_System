from django import forms
from catalog.models import Book, CATEGORY_CHOICES

class DateRangeForm(forms.Form):
    start_date = forms.DateField(widget = forms.DateInput(attrs={"type":"date"}, format="%Y-%m-%d"))
    end_date = forms.DateField(widget = forms.DateInput(attrs={"type":"date"}, format="%Y-%m-%d"))

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        if start and end and start > end:
            raise forms.ValidationError("Start date must not be after end date")
        return cleaned


class CategoryForm(forms.Form):
    category = forms.ChoiceField(choices = [("", "Select a Category")] + CATEGORY_CHOICES)


class BookSelectForm(forms.Form):
    book = forms.ModelChoiceField(
        queryset=Book.objects.order_by("title"), empty_label="Select a book")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["book"].label_from_instance = lambda b: f"{b.isbn} - {b.title}"