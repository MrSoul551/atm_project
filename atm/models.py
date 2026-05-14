from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Account(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='account')
    account_number = models.CharField(max_length=12, unique=True)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    pin = models.CharField(max_length=4)
    created_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} — A/C: {self.account_number}"

    def deposit(self, amount):
        self.balance += amount
        self.save()
        Transaction.objects.create(
            account=self,
            transaction_type='DEPOSIT',
            amount=amount,
            balance_after=self.balance,
        )

    def withdraw(self, amount):
        if amount > self.balance:
            raise ValueError("Insufficient balance.")
        self.balance -= amount
        self.save()
        Transaction.objects.create(
            account=self,
            transaction_type='WITHDRAWAL',
            amount=amount,
            balance_after=self.balance,
        )

    def transfer(self, target_account, amount):
        if amount > self.balance:
            raise ValueError("Insufficient balance.")
        self.balance -= amount
        self.save()
        target_account.balance += amount
        target_account.save()
        Transaction.objects.create(
            account=self,
            transaction_type='TRANSFER_OUT',
            amount=amount,
            balance_after=self.balance,
            note=f"To A/C {target_account.account_number}",
        )
        Transaction.objects.create(
            account=target_account,
            transaction_type='TRANSFER_IN',
            amount=amount,
            balance_after=target_account.balance,
            note=f"From A/C {self.account_number}",
        )


class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('DEPOSIT', 'Deposit'),
        ('WITHDRAWAL', 'Withdrawal'),
        ('TRANSFER_OUT', 'Transfer Out'),
        ('TRANSFER_IN', 'Transfer In'),
    ]

    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    note = models.CharField(max_length=200, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.transaction_type} ₹{self.amount} on {self.timestamp:%d %b %Y %H:%M}"

    @property
    def is_credit(self):
        return self.transaction_type in ('DEPOSIT', 'TRANSFER_IN')
