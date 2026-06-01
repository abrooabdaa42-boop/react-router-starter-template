from django import forms
from .models import Mark

class MarkEntryForm(forms.ModelForm):
    class Meta:
        model = Mark
        fields = ['score']
        widgets = {
            'score': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'max': 100,
                'step': '0.01',
                'placeholder': 'Score out of 100'
            })
        }