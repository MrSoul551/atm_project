from django.contrib import admin
from .models import Account, Transaction


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('account_number', 'user', 'balance', 'is_active', 'created_at')
    search_fields = ('account_number', 'user__first_name', 'user__last_name')
    list_filter = ('is_active',)
    readonly_fields = ('created_at',)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('account', 'transaction_type', 'amount', 'balance_after', 'timestamp')
    list_filter = ('transaction_type',)
    search_fields = ('account__account_number',)
    readonly_fields = ('timestamp',)
