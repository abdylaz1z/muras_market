"""Forms for cultural workshop registration."""

from django import forms

from .models import WorkshopRegistration


class WorkshopRegistrationForm(forms.ModelForm):
    class Meta:
        model = WorkshopRegistration
        fields = ('applicant_name', 'phone', 'email', 'comment')
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        digits = ''.join(character for character in phone if character.isdigit())
        if len(digits) < 9:
            raise forms.ValidationError('Укажите корректный номер телефона.')
        return phone