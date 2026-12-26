from django.db import models
from django.contrib.auth.models import AbstractBaseUser,BaseUserManager


# Create your models here.
class UserManager(BaseUserManager):
    def create_user(self,username,password=None,role='CUSTOMER'):
        if not username:
            raise ValueError('Username is required')
        user = self.model(username = username ,role = role)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        return self.create_user(username, password = password, role = 'ADMIN')

class User(AbstractBaseUser):
    last_login = None
    ROLE_CHOICES = [
        ('CUSTOMER','Customer'),
        ('ADMIN','Admin')
    ]
    user_id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=100,unique = True)
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default = 'CUSTOMER'
    )
    objects = UserManager() 
    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []
    class Meta:
        managed = False
        db_table = "Users"
    def __str__(self):
        return self.username

        
class Customer(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column='user_id',
        related_name='customer'
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email=models.EmailField(max_length=150,unique=True)
    phone_number = models.CharField(max_length=20)
    shipping_address = models.CharField(max_length=255)

    class Meta:
        managed = False
        db_table = "Customers"
    def __str__(self):
        return f"{self.first_name} {self.last_name}"