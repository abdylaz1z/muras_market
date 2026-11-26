"""Forms for product management and order placement."""

from django import forms

from .models import Order, Product


class ProductForm(forms.ModelForm):
    """Form for artisans to create and edit their own products."""

    class Meta:
        model = Product
        fields = (
            'category',
            'title',
            'price',
            'region',
            'materials',
            'description',
            'cultural_history',
            'image',
            'is_active',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'cultural_history': forms.Textarea(attrs={'rows': 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name != 'is_active':
                field.widget.attrs.setdefault('class', 'form-control')


class OrderForm(forms.ModelForm):
    """Order placement form without online payment."""

    class Meta:
        model = Order
        fields = ('product', 'customer_name', 'phone', 'address', 'quantity')
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Город, улица, дом/квартира'}),
            'quantity': forms.NumberInput(attrs={'min': 1, 'value': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(
            is_active=True,
            artisan__artisan_profile__is_verified=True,
        ).select_related('category', 'artisan')
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')

    def clean_quantity(self):
        qty = self.cleaned_data.get('quantity')
        if not qty or qty < 1:
            raise forms.ValidationError('Количество должно быть не менее 1.')
        return qty


class OrderStatusForm(forms.ModelForm):
    """Form for an artisan to update an incoming order's status."""

    class Meta:
        model = Order
        fields = ('status',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].widget.attrs.setdefault('class', 'form-select')
