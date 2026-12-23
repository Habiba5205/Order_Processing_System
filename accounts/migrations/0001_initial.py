
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.CreateModel(
            name='User',
            fields=[
                (
                    'user_id',
                    models.AutoField(
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                (
                    'password',
                    models.CharField(max_length=128),
                ),
                (
                    'username',
                    models.CharField(max_length=100, unique=True),
                ),
                (
                    'role',
                    models.CharField(
                        choices=[
                            ('CUSTOMER', 'Customer'),
                            ('ADMIN', 'Admin'),
                        ],
                        default='CUSTOMER',
                        max_length=20,
                    ),
                ),
            ],
            options={
                'db_table': 'Users',
            },
        ),
    ]
