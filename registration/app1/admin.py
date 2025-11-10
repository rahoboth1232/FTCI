
# Register your models here.
from django.contrib import admin
from .models import UserProfile, Transaction,Stock




from django.contrib import admin
from .models import Transaction

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    readonly_fields = ('amount',)
    list_display = ('user', 'transaction_type', 'stock_symbol','quantity','price_per_share', 'amount', 'date')
    search_fields = ('user__username', 'stock_symbol', 'transaction_type')
    list_filter = ('transaction_type', 'date')


# app/admin.py
from django.contrib import admin
from .models import Account 

@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'account_type', 'account_number', 'amount')
    list_filter = ('user', 'account_type')
    search_fields = ('name', 'account_number', 'user__username')


from django.contrib import admin
from django.core.exceptions import ValidationError
from django import forms
from .models import UserProfile

class UserProfileAdminForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = '__all__'

    def clean_mobile(self):
        mobile = self.cleaned_data.get('mobile')
        
        import re
        pattern = r'^\+?[\d\s\-\(\)]{10,15}$'
        if not re.match(pattern, mobile):
            raise ValidationError("Enter a valid phone number (e.g. +1 (212) 555-1234 or 9876543210).")
        return mobile

    def clean_ssn(self):
        ssn = self.cleaned_data.get('ssn')
        if not ssn.isdigit():
            raise ValidationError("SSN must contain digits only.")
        if len(ssn) != 9:
            raise ValidationError("SSN must be exactly 9 digits.")
        return ssn


class UserProfileAdmin(admin.ModelAdmin):
    form = UserProfileAdminForm
    list_display = ('user', 'full_name', 'mobile', 'email', 'ssn', 'updated_at')
    search_fields = ('user__username', 'mobile', 'email')

    def show_masked_ssn(self, obj):
        """Shows masked SSN in admin list but full in edit form"""
        return obj.masked_ssn()
    show_masked_ssn.short_description = "Masked SSN"


admin.site.register(UserProfile, UserProfileAdmin)

from django.contrib import admin
from .models import Message

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'date', 'is_read')
    list_filter = ('is_read', 'date')
    search_fields = ('title', 'body', 'user__username')
    ordering = ('-date',)

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ("company_name", "symbol", "quantity", "user")
    search_fields = ("company_name", "symbol")
    list_filter = ("user",)
