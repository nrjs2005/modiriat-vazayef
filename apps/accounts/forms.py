from django import forms
from django.contrib.auth.forms import UserCreationForm

from apps.departments.models import Department

from .models import User


class SignupForm(UserCreationForm):
    """فرم ثبت‌نام؛ نقش کاربر همیشه «کارمند» است و از فرم قابل انتخاب نیست."""

    full_name = forms.CharField(label='نام و نام خانوادگی', max_length=150)
    email = forms.EmailField(label='ایمیل', required=False)
    phone = forms.CharField(label='شماره تماس', max_length=20, required=False)
    department = forms.ModelChoiceField(
        label='واحد سازمانی',
        queryset=Department.objects.all(),
        required=False,
        empty_label='— انتخاب کنید —',
    )

    class Meta:
        model = User
        fields = ('username', 'full_name', 'email', 'phone', 'department')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            elif isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            else:
                widget.attrs.setdefault('class', 'form-control')

        self.fields['username'].help_text = 'فقط حروف انگلیسی، عدد و نویسه‌های @ . + - _'
        self.fields['password1'].help_text = 'حداقل ۸ کاراکتر و نه کاملاً عددی.'
        self.fields['password2'].help_text = ''

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.EMPLOYEE
        if commit:
            user.save()
        return user
