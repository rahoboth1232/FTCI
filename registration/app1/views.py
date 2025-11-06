from django.shortcuts import render, HttpResponse, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from rest_framework import generics, permissions
from .models import UserProfile   # make sure Holding is imported
from .models import Account
from django.shortcuts import render, get_object_or_404
from .models import UserProfile
from.serializers import UserProfileSerializer
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view
from .models import Transaction


# from .views import ActivityLogListView
# ===============================
# BASIC AUTHENTICATION VIEWS
# ===============================

@login_required(login_url='login')
def HomePage(request):
    return render(request, 'home.html')


def SignupPage(request):
    if request.method == 'POST':
        uname = request.POST.get('username')
        email = request.POST.get('email')
        pass1 = request.POST.get('password1')
        pass2 = request.POST.get('password2')

        if pass1 != pass2:
            return HttpResponse("Your password and confirm password are not the same!")
        else:
            my_user = User.objects.create_user(uname, email, pass1)
            my_user.save()
            return redirect('login')

    return render(request, 'signup.html')
def LoginPage(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        pass1 = request.POST.get('pass1')
        user = authenticate(request, username=username, password=pass1)
        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            return HttpResponse("Username or Password is incorrect!!!")
    return render(request, 'login.html')
def LogoutPage(request):
    logout(request)
    return redirect('login')
# ===============================
# DASHBOARD + OTHER PAGES
# ===============================
@login_required(login_url='login')
def DashboardPage(request):
    accounts = Account.objects.all()
    total = sum(a.amount for a in accounts)
    return render(request, 'dashboard.html', {'accounts': accounts, 'total': total})
# ===============================
# HOLDINGS PAGE (from model)
# ===============================
@login_required(login_url='login')
def holdings_view(request):
    accounts = Account.objects.filter(user=request.user)
    total = sum(a.amount for a in accounts)
    return render(request, 'holdings.html', {'accounts': accounts, 'total': total})



from .models import Stock
@login_required(login_url='login')
def stock_view(request):
    stocks = Stock.objects.all()
    total_stocks = sum(s.amount for s in stocks)
    return render(request, 'stocks.html', {'stocks': stocks, 'total_stocks': total_stocks})


@login_required(login_url='login')
def transactions(request):
    if request.method == 'POST':
        transaction_type = request.POST.get('transaction_type')
        stock_symbol = request.POST.get('stock_symbol') or ''
        quantity = request.POST.get('quantity') or 0
        price_per_share = request.POST.get('price_per_share') or 0
        amount = request.POST.get('amount') or 0
        notes = request.POST.get('notes') or ''
        Transaction.objects.create_transaction(
            user=request.user,
            transaction_type=transaction_type,
            stock_symbol=stock_symbol,
            quantity=quantity,
            price_per_share=price_per_share,
            amount=amount,
            notes=notes
        )
        return redirect('transactions')
    user_transactions = Transaction.objects.filter(user=request.user)
    return render(request, 'transactions.html', {'transactions': user_transactions})
# ===============================
# API VIEWS (DRF)
# ===============================
def get_profile(request, user_id):
    profile = get_object_or_404(UserProfile, user_id=user_id)
    return render(request, 'profile.html', {'profile': profile})


@api_view(['POST'])
def update_profile(request, user_id):
    try:
        profile = UserProfile.objects.get(user_id=user_id)
    except UserProfile.DoesNotExist:
        serializer = UserProfileSerializer(data=request.data)
    else:
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
    
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
from django.shortcuts import render, get_object_or_404
from .models import Message
def message_list(request):
    messages = Message.objects.filter(user=request.user).order_by('-date')
    return render(request, 'messages.html', {'messages': messages})
def message_detail(request, pk):
    message = get_object_or_404(Message, pk=pk, user=request.user)
    # mark as read
    if not message.is_read:
        message.is_read = True
        message.save()
    return render(request, 'message_detail.html', {'message': message})
def compose_page(request):
    return render(request, "compose.html")




# views.py
from django.http import JsonResponse
from decimal import Decimal
from .models import Stock
from .utils.prices import get_live_prices

def holdings_api(request):
    stocks = Stock.objects.filter(user=request.user)
    symbols = [s.symbol for s in stocks]
    prices = get_live_prices(symbols)

    holdings = []
    portfolio_total = Decimal('0')

    for s in stocks:
        price = prices.get(s.symbol)
        if price:
            total = price * s.quantity
            portfolio_total += total
            total = str(total)
        else:
            total = None

        holdings.append({
            'symbol': s.symbol,
            'quantity': s.quantity,
            'live_price': str(price) if price else None,
            'total_value': total,
        })

    # ✅ RETURN AFTER the loop, NOT inside it
    return JsonResponse({
        'holdings': holdings,
        'portfolio_total': str(portfolio_total)
    })



from django.shortcuts import redirect, render
from decimal import Decimal
from .models import Stock, Transaction
from .utils.prices import get_live_price  # finnhub live price
from django.shortcuts import redirect, render
from decimal import Decimal
from .models import Stock, Transaction, Account
from .utils.prices import get_live_price
from django.http import JsonResponse


# Buy Stock
def buy_stock(request):
    if request.method == "POST":
        symbol = request.POST['symbol'].upper()
        qty = Decimal(request.POST['quantity'])
        price = get_live_price(symbol)

        if price is None:
            return JsonResponse({"error": "Invalid symbol"}, status=400)

        total_cost = price * qty

        # ✅ Select ONLY brokerage account
        account = Account.objects.filter(
            user=request.user,
            account_type="Brokerage Account"
        ).first()

        if account is None:
            return JsonResponse({"error": "No Brokerage Account found"}, status=400)

        if account.amount < total_cost:
            return JsonResponse({"error": "Insufficient balance"}, status=400)

        # ✅ Deduct balance
        account.amount -= total_cost
        account.save()

        # ✅ Save transaction
        Transaction.objects.create(
            user=request.user,
            transaction_type="BUY",
            stock_symbol=symbol,
            quantity=qty,
            price_per_share=price,
            amount=total_cost
        )

        # ✅ Update holdings
        stock, created = Stock.objects.get_or_create(
            user=request.user,
            symbol=symbol
        )
        stock.quantity += qty
        stock.save()

        return redirect("portfolio")

    return render(request, "buyStock.html")



def portfolio(request):
    return render(request, "portfolio.html")
    