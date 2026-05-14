from django import forms
from django.contrib.auth.models import User
from .models import Account
import random


class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={'placeholder': 'Username', 'autofocus': True})
    )
    pin = forms.CharField(
        max_length=4,
        widget=forms.PasswordInput(attrs={'placeholder': 'PIN (4 digits)', 'maxlength': '4'})
    )

    def clean(self):
        cleaned = super().clean()
        username = cleaned.get('username')
        pin = cleaned.get('pin')
        if username and pin:
            try:
                user = User.objects.get(username__iexact=username)
                account = Account.objects.select_related('user').get(user=user)
                if account.pin != pin:
                    raise forms.ValidationError("Invalid PIN. Please try again.")
                if not account.is_active:
                    raise forms.ValidationError("This account is inactive.")
                cleaned['account'] = account
            except (User.DoesNotExist, Account.DoesNotExist):
                raise forms.ValidationError("Invalid username or PIN.")
        return cleaned


class RegisterForm(forms.Form):
    first_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'placeholder': 'Last Name'}))
    username = forms.CharField(max_length=30, widget=forms.TextInput(attrs={'placeholder': 'Choose a Username'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'Email'}))
    pin = forms.CharField(
        max_length=4, min_length=4,
        widget=forms.PasswordInput(attrs={'placeholder': '4-digit PIN', 'maxlength': '4'})
    )
    confirm_pin = forms.CharField(
        max_length=4, min_length=4,
        widget=forms.PasswordInput(attrs={'placeholder': 'Confirm PIN', 'maxlength': '4'})
    )
    initial_deposit = forms.DecimalField(
        min_value=500, max_digits=10, decimal_places=2,
        widget=forms.NumberInput(attrs={'placeholder': 'Min Rs.500'})
    )

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already taken.")
        if not username.replace('_', '').isalnum():
            raise forms.ValidationError("Username can only contain letters, numbers, and underscores.")
        return username.lower()

    def clean_pin(self):
        pin = self.cleaned_data.get('pin')
        if not pin.isdigit():
            raise forms.ValidationError("PIN must be numeric.")
        return pin

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('pin') != cleaned.get('confirm_pin'):
            raise forms.ValidationError("PINs do not match.")
        return cleaned


class DepositForm(forms.Form):
    amount = forms.DecimalField(
        min_value=1, max_digits=10, decimal_places=2,
        widget=forms.NumberInput(attrs={'placeholder': 'Enter amount'})
    )


class WithdrawForm(forms.Form):
    amount = forms.DecimalField(
        min_value=1, max_digits=10, decimal_places=2,
        widget=forms.NumberInput(attrs={'placeholder': 'Enter amount'})
    )

    def __init__(self, *args, balance=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.balance = balance

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if self.balance is not None and amount > self.balance:
            raise forms.ValidationError(f"Insufficient balance. Available: Rs.{self.balance:,.2f}")
        return amount


class TransferForm(forms.Form):
    target_account = forms.CharField(
        max_length=12,
        widget=forms.TextInput(attrs={'placeholder': 'Recipient Account Number'})
    )
    amount = forms.DecimalField(
        min_value=1, max_digits=10, decimal_places=2,
        widget=forms.NumberInput(attrs={'placeholder': 'Enter amount'})
    )

    def __init__(self, *args, current_account=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.current_account = current_account

    def clean_target_account(self):
        acc_no = self.cleaned_data.get('target_account')
        if self.current_account and acc_no == self.current_account.account_number:
            raise forms.ValidationError("Cannot transfer to your own account.")
        try:
            account = Account.objects.get(account_number=acc_no, is_active=True)
            self.cleaned_data['target_account_obj'] = account
        except Account.DoesNotExist:
            raise forms.ValidationError("Recipient account not found.")
        return acc_no

    def clean(self):
        cleaned = super().clean()
        amount = cleaned.get('amount')
        if self.current_account and amount and amount > self.current_account.balance:
            raise forms.ValidationError(f"Insufficient balance. Available: Rs.{self.current_account.balance:,.2f}")
        return cleaned


class ChangePinForm(forms.Form):
    current_pin = forms.CharField(max_length=4, widget=forms.PasswordInput(attrs={'placeholder': 'Current PIN'}))
    new_pin = forms.CharField(max_length=4, min_length=4, widget=forms.PasswordInput(attrs={'placeholder': 'New PIN'}))
    confirm_pin = forms.CharField(max_length=4, widget=forms.PasswordInput(attrs={'placeholder': 'Confirm New PIN'}))

    def __init__(self, *args, account=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.account = account

    def clean_current_pin(self):
        pin = self.cleaned_data.get('current_pin')
        if self.account and self.account.pin != pin:
            raise forms.ValidationError("Current PIN is incorrect.")
        return pin

    def clean_new_pin(self):
        pin = self.cleaned_data.get('new_pin')
        if not pin.isdigit():
            raise forms.ValidationError("PIN must be numeric.")
        return pin

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('new_pin') != cleaned.get('confirm_pin'):
            raise forms.ValidationError("New PINs do not match.")
        return cleaned
