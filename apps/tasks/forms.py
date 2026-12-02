from django import forms
from django.utils import timezone

from apps.accounts.models import User

from .models import Comment, Task


class BootstrapFormMixin:
    """کلاس‌های Bootstrap را به‌طور خودکار به فیلدها اضافه می‌کند."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault('class', 'form-select')
            elif isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            else:
                widget.attrs.setdefault('class', 'form-control')


class TaskForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'priority', 'due_date', 'department', 'assignee']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, allow_past_due=False, **kwargs):
        self.allow_past_due = allow_past_due
        super().__init__(*args, **kwargs)
        self.fields['assignee'].queryset = User.objects.filter(is_active=True)
        self.fields['assignee'].label_from_instance = lambda u: u.full_name or u.username

    def clean_due_date(self):
        due_date = self.cleaned_data.get('due_date')
        if due_date and not self.allow_past_due and due_date < timezone.localdate():
            raise forms.ValidationError('مهلت انجام نمی‌تواند در گذشته باشد.')
        return due_date


class AssignForm(BootstrapFormMixin, forms.Form):
    assignee = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True),
        label='مسئول انجام',
        empty_label='— انتخاب کنید —',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assignee'].label_from_instance = lambda u: u.full_name or u.username


class CommentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['body']
        widgets = {
            'body': forms.Textarea(attrs={'rows': 3, 'placeholder': 'گزارش پیشرفت یا توضیح خود را بنویسید...'}),
        }
        labels = {'body': 'یادداشت جدید'}
