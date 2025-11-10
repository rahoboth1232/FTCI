
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator, EmailValidator

mobile_validator = RegexValidator(
    regex=r'^\(\d{3}\)-\d{3}-\d{4}$',
    message="Phone number must be in the format (123)-456-7890"
)
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100, blank=True)
    mobile = models.CharField(max_length=15, validators=[mobile_validator])
    email = models.EmailField(
        max_length=100,
        validators=[EmailValidator(message="Enter a valid email address")],
        unique=True
    )
    ssn = models.CharField(
        max_length=9,
        validators=[
            RegexValidator(r'^\d{9}$', message="SSN must be exactly 9 digits")
        ],
        verbose_name="Social Security Number"
    )
    def masked_ssn(self):
        """Return SSN with first 6 digits masked for frontend/profile view"""
        if self.ssn and len(self.ssn) == 9:
            return "XXX-XXX-" + self.ssn[-3:]
    def __str__(self):
        return self.full_name or self.user.username
    updated_at = models.DateTimeField(auto_now=True)
    def save(self, *args, **kwargs):
        if not self.full_name and self.user:
            self.full_name = f"{self.user.first_name} {self.user.last_name}".strip() or self.user.username
        super().save(*args, **kwargs)
    def __str__(self):
        return self.full_name or self.user.username

class Account(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)  # ✅ temporary
    name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=20)
    account_type = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.name} - {self.account_type} - {self.amount}"


 

       
class TransactionManager(models.Manager):
    def create_transaction(self, user, transaction_type, stock_symbol=None,
                           quantity=0, price_per_share=0, amount=0, notes=''):
        # Ensure numeric values are valid
        quantity = quantity or 0
        price_per_share = price_per_share or 0
        amount = amount or 0
        if amount is None:
            amount = quantity * price_per_share
        return self.create(
            user=user,
            transaction_type=transaction_type,
            stock_symbol=stock_symbol,
            quantity=quantity,
            price_per_share=price_per_share,
            amount=amount,
            notes=notes
        )
class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('BUY', 'Buy'),
        ('SELL', 'Sell'),
        ('DEPOSIT', 'Deposit'),
        ('WITHDRAW', 'Withdraw'),
        ('DIVIDEND', 'Dividend'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPES)
    stock_symbol = models.CharField(max_length=10, blank=True, null=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    price_per_share = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, blank=True, null=True)
    date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)
    objects = TransactionManager()  # ✅ attach custom manager
    class Meta:
        ordering = ['-date']
    def _str_(self):
        return f"{self.user.username} - {self.transaction_type} - {self.amount}"

    def total_value(self):
        return (self.quantity or 0) * (self.price_per_share or 0)
from django.db import models
from django.contrib.auth.models import User

class Message(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    body = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    def __str__(self):
        return self.title
    
class Stock(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    company_name = models.CharField(max_length=255)
    symbol = models.CharField(max_length=10)
    quantity = models.PositiveIntegerField(default=0)
    account = models.ForeignKey('Account', on_delete=models.CASCADE, null=True, blank=True)
    def __str__(self):
        return f"{self.company_name} ({self.symbol}) - {self.quantity}"
    