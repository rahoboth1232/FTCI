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

    # ✅ Calculate total value of all holdings
    for s in stocks:
        price_data = prices.get(s.symbol)

        # ✅ Extract price safely
        if price_data and price_data.get("price"):
            live_price = Decimal(str(price_data["price"]))
            total = live_price * Decimal(s.quantity)
            portfolio_total += total
            total_value = str(total)
        else:
            live_price = None
            total_value = None

        holdings.append({
            'symbol': s.symbol,
            'quantity': s.quantity,
            'live_price': str(live_price) if live_price else None,
            'total_value': total_value,
        })

    # ✅ Get Brokerage Account balance
    account = Account.objects.filter(
        user=request.user,
        account_type="Brokerage Account"
    ).first()

    brokerage_balance = account.amount if account else Decimal('0')

    # ✅ Net Portfolio = brokerage - total invested
    net_portfolio_value = brokerage_balance - portfolio_total

    # ✅ If insufficient balance
    if portfolio_total > brokerage_balance:
        return JsonResponse({
            'error': 'Account is not sufficient',
            'holdings': holdings,
            'portfolio_total': str(portfolio_total),
            'brokerage_balance': str(brokerage_balance),
            'raw_total': "0"
        })

    # ✅ Normal response
    return JsonResponse({
        'holdings': holdings,
        'raw_total': str(net_portfolio_value),
        'portfolio_total': str(portfolio_total),
        'brokerage_balance': str(brokerage_balance),
    })







def price_api(request, symbol):
    # Always fetch data as list input
    prices = get_live_prices([symbol])

    # THIS is the dict with price info
    price_data = prices.get(symbol)

    # If no price exists or price is None -> return error
    if not price_data or price_data.get("price") is None:
        return JsonResponse({"error": "Invalid or unsupported symbol"}, status=400)

    # Return only the clean float price
    return JsonResponse({
        "symbol": symbol,
        "price": float(price_data["price"])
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

def buy_stock(request):
    if request.method == "POST":
        symbol = request.POST.get('symbol', '').upper()
        qty = int(request.POST.get('quantity', 0))

        # Get live market price
        price = get_live_price(symbol)  # Must return float or Decimal
        if price is None:
            return JsonResponse({"error": "Invalid symbol"}, status=400)

        total_cost = price * qty

        # Brokerage account only
       
        
        

        # Save transaction
        Transaction.objects.create(
            user=request.user,
            transaction_type="BUY",
            stock_symbol=symbol,
            quantity=qty,
            price_per_share=price,
            amount=total_cost
        )

        # Update holding
        stock, created = Stock.objects.get_or_create(
            user=request.user,
            symbol=symbol
        )

        stock.quantity = stock.quantity + qty

        # If new stock, set a placeholder company_name (avoid blank)
        if created and not stock.company_name:
            stock.company_name = symbol  

        stock.save()

        return redirect("portfolio")

    return render(request, "buyStock.html")



import finnhub

client = finnhub.Client(api_key="d45gnf9r01qsugta9ai0d45gnf9r01qsugta9aig")  # <-- use your real key

def get_live_prices(symbols):
    data = {}

    for symbol in symbols:
        try:
            q = client.quote(symbol)  # Live price data
            p = client.company_profile2(symbol=symbol)  # Company name

            data[symbol] = {
                "symbol": symbol,
                "price": q.get("c"),
                "change": q.get("d"),
                "percent": q.get("dp"),
                "high": q.get("h"),
                "low": q.get("l"),
                "open": q.get("o"),
                "prev_close": q.get("pc"),
                "name": p.get("name", symbol)
            }
        except Exception:
            data[symbol] = None

    return data



def portfolio(request):
    return render(request, "portfolio.html")

