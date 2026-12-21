from django.db import models
from django.utils import timezone

CATEGORIES = ["Science", "Art", "Religion", "History", "Geography"]
CATEGORY_CHOICES = [(c, c) for c in CATEGORIES]


class Publisher(models.Model):
    publisher_id = models.AutoField(primary_key=True)
    publisher_name = models.CharField(max_length=150)
    address = models.CharField(max_length=255)
    telephone_number = models.CharField(max_length=20)

    class Meta:
        managed = False
        db_table = "Publisher"

    def __str__(self):
        return self.publisher_name


class Author(models.Model):
    author_id = models.AutoField(primary_key=True)
    author_name = models.CharField(max_length=150)

    class Meta:
        managed = False
        db_table = "Authors"

    def __str__(self):
        return self.author_name


class Book(models.Model):
    isbn = models.CharField(max_length=20, primary_key=True, db_column="ISBN")
    title = models.CharField(max_length=255)
    cover_url = models.URLField(
        max_length=500,
        blank=True,
        null=True
    )
    category = models.CharField(max_length=100, choices=CATEGORY_CHOICES)
    publication_year = models.IntegerField()
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.IntegerField()
    threshold = models.IntegerField()
    publisher = models.ForeignKey(
        Publisher, on_delete=models.DO_NOTHING, db_column="publisher_id")
    authors = models.ManyToManyField(Author, through="BookAuthor")

    class Meta:
        managed = False
        db_table = "book"

    def __str__(self):
        return f"{self.isbn} - {self.title}"


class BookAuthor(models.Model):
    # The table has a composite key (ISBN, author_id). Django 4.2 can't
    # represent that, so one column is marked as primary_key for Django's sake.
    book = models.ForeignKey(
        Book, on_delete=models.DO_NOTHING, db_column="ISBN", primary_key=True)
    author = models.ForeignKey(
        Author, on_delete=models.DO_NOTHING, db_column="author_id")

    class Meta:
        managed = False
        db_table = "Book_Authors"


class PublisherOrder(models.Model):
    order_id = models.AutoField(primary_key=True, db_column="Order_id")
    publisher = models.ForeignKey(
        Publisher, on_delete=models.DO_NOTHING, db_column="publisher_id")
    book = models.ForeignKey(
        Book, on_delete=models.DO_NOTHING, db_column="ISBN")
    quantity = models.IntegerField()
    order_status = models.CharField(max_length=20)    # 'PENDING' or 'CONFIRMED'
    order_date = models.DateTimeField(default=timezone.now)

    class Meta:
        managed = False
        db_table = "Publisher_orders"