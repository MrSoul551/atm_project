from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils import timezone
from .models import Account, Transaction
from .forms import (
    LoginForm, RegisterForm, DepositForm,
    WithdrawForm, TransferForm, ChangePinForm
)
import random
import string


def generate_account_number():
    while True:
        number = ''.join(random.choices(string.digits, k=12))
        if not Account.objects.filter(account_number=number).exists():
            return number


# ── Auth ──────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.session.get('account_id'):
        return redirect('dashboard')

    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        account = form.cleaned_data['account']
        request.session['account_id'] = account.id
        request.session['account_name'] = account.user.get_full_name() or account.user.username
        messages.success(request, f"Welcome back, {account.user.first_name}!")
        return redirect('dashboard')

    return render(request, 'atm/login.html', {'form': form})


def logout_view(request):
    request.session.flush()
    messages.info(request, "You have been logged out securely.")
    return redirect('login')


def register_view(request):
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data
        from django.contrib.auth.models import User
        user = User.objects.create_user(
            username=d['username'],
            email=d['email'],
            first_name=d['first_name'],
            last_name=d['last_name'],
            password=d['pin'],
        )
        acc_no = generate_account_number()
        account = Account.objects.create(
            user=user,
            account_number=acc_no,
            pin=d['pin'],
            balance=0,
        )
        account.deposit(d['initial_deposit'])
        messages.success(request, f"Account created! Username: {d['username']} | A/C: {acc_no}. Please log in.")
        return redirect('login')

    return render(request, 'atm/register.html', {'form': form})


# ── Session guard ─────────────────────────────────────────────────────────────

def get_account_or_redirect(request):
    account_id = request.session.get('account_id')
    if not account_id:
        return None, redirect('login')
    try:
        return Account.objects.select_related('user').get(id=account_id), None
    except Account.DoesNotExist:
        request.session.flush()
        return None, redirect('login')


# ── Dashboard ─────────────────────────────────────────────────────────────────

def dashboard_view(request):
    account, redir = get_account_or_redirect(request)
    if redir:
        return redir
    recent = account.transactions.all()[:5]
    return render(request, 'atm/dashboard.html', {'account': account, 'recent': recent})


# ── Deposit ───────────────────────────────────────────────────────────────────

def deposit_view(request):
    account, redir = get_account_or_redirect(request)
    if redir:
        return redir

    form = DepositForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        amount = form.cleaned_data['amount']
        account.deposit(amount)
        messages.success(request, f"₹{amount:,.2f} deposited successfully!")
        return redirect('dashboard')

    return render(request, 'atm/deposit.html', {'form': form, 'account': account})


# ── Withdraw ──────────────────────────────────────────────────────────────────

def withdraw_view(request):
    account, redir = get_account_or_redirect(request)
    if redir:
        return redir

    form = WithdrawForm(request.POST or None, balance=account.balance)
    if request.method == 'POST' and form.is_valid():
        amount = form.cleaned_data['amount']
        try:
            account.withdraw(amount)
            messages.success(request, f"₹{amount:,.2f} withdrawn successfully!")
            return redirect('dashboard')
        except ValueError as e:
            messages.error(request, str(e))

    return render(request, 'atm/withdraw.html', {'form': form, 'account': account})


# ── Transfer ──────────────────────────────────────────────────────────────────

def transfer_view(request):
    account, redir = get_account_or_redirect(request)
    if redir:
        return redir

    form = TransferForm(request.POST or None, current_account=account)
    if request.method == 'POST' and form.is_valid():
        target = form.cleaned_data.get('target_account_obj')
        amount = form.cleaned_data['amount']
        try:
            account.transfer(target, amount)
            messages.success(request, f"₹{amount:,.2f} transferred to A/C {target.account_number}!")
            return redirect('dashboard')
        except ValueError as e:
            messages.error(request, str(e))

    return render(request, 'atm/transfer.html', {'form': form, 'account': account})


# ── Transactions ──────────────────────────────────────────────────────────────

def transactions_view(request):
    account, redir = get_account_or_redirect(request)
    if redir:
        return redir

    txns = account.transactions.all()
    return render(request, 'atm/transactions.html', {'account': account, 'transactions': txns})


# ── Change PIN ────────────────────────────────────────────────────────────────

def change_pin_view(request):
    account, redir = get_account_or_redirect(request)
    if redir:
        return redir

    form = ChangePinForm(request.POST or None, account=account)
    if request.method == 'POST' and form.is_valid():
        account.pin = form.cleaned_data['new_pin']
        account.save()
        messages.success(request, "PIN changed successfully!")
        return redirect('dashboard')

    return render(request, 'atm/change_pin.html', {'form': form, 'account': account})
