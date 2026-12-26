from django import forms
from django.contrib.auth.forms import UserCreationForm,PasswordChangeForm
from .models import User,Customer

class RegisterationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model  = User
        fields = ('username' ,)

class CustomerRegisterationForm(forms.ModelForm):
    class Meta:
        model=Customer
        fields = (
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'shipping_address',
        )

class UpdateProfileForm(forms.ModelForm):
    class Meta():
        model  = Customer
        fields = (
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'shipping_address',
        )
        
class UpdateUsernameForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('username',)

    def clean_username(self):
        username = self.cleaned_data['username']

        if User.objects.filter(username=username).exclude(
            pk=self.instance.pk
        ).exists():
            raise forms.ValidationError(
                "This username is already taken."
            )

        return username