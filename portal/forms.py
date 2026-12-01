import re
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from PIL import Image
from .data import DISTRICTS, DISTRICT_HI
from .models import Application, Tehsil

User = get_user_model()
W = lambda **k: forms.TextInput(attrs=k)


class RegistrationForm(forms.ModelForm):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    state = forms.CharField(initial='Uttar Pradesh', disabled=True, required=False)
    district = forms.ChoiceField(label='District / जिला',
                                 choices=[('', '— Select district / जिला चुनें —')] + [(d, f'{d} / {DISTRICT_HI[d]}') for d in DISTRICTS])
    tehsil = forms.CharField(label='Tehsil / तहसील', max_length=80)

    class Meta:
        model = Application
        fields = ['name_en', 'name_hi', 'designation_en', 'designation_hi', 'address_en', 'address_hi',
                  'district', 'tehsil', 'pincode', 'mobile', 'photo']
        widgets = {'address_en': forms.Textarea(attrs={'rows': 3}), 'address_hi': forms.Textarea(attrs={'rows': 3}),
                   'pincode': W(maxlength=6, inputmode='numeric'), 'mobile': W(maxlength=10, inputmode='numeric')}

    field_order = ['username', 'password', 'confirm_password', 'state', 'name_en', 'name_hi', 'designation_en',
                   'designation_hi', 'address_en', 'address_hi', 'district', 'tehsil', 'pincode',
                   'mobile', 'photo']

    def clean_username(self):
        u = self.cleaned_data['username']
        if User.objects.filter(username__iexact=u).exists():
            raise forms.ValidationError('This username is already taken.')
        return u

    def clean_photo(self):
        f = self.cleaned_data['photo']
        if f.size > 2 * 1024 * 1024:
            raise forms.ValidationError('Photo must be 2 MB or smaller.')
        try:
            img = Image.open(f); img.verify(); fmt = img.format
        except Exception:
            raise forms.ValidationError('Upload a valid image file.')
        if fmt not in ('JPEG', 'PNG'):
            raise forms.ValidationError('Only JPG or PNG photos are allowed.')
        f.seek(0)
        return f

    def clean(self):
        d = super().clean()
        if d.get('password') != d.get('confirm_password'):
            self.add_error('confirm_password', 'Passwords do not match.')
        elif d.get('password'):
            try:
                validate_password(d['password'])
            except forms.ValidationError as e:
                self.add_error('password', e)
        dist, teh = d.get('district'), d.get('tehsil')
        if dist and teh:
            if not Tehsil.objects.filter(district=dist, name=teh).exists():
                self.add_error('tehsil', 'इस जिले की सूची से तहसील चुनें। / Select a tehsil from the list.')
        return d

    def save(self, commit=True):
        user = User.objects.create_user(self.cleaned_data['username'], password=self.cleaned_data['password'])
        app = super().save(commit=False)
        app.user, app.state = user, 'Uttar Pradesh'
        app.district_hi = DISTRICT_HI[app.district]
        app.tehsil_hi = Tehsil.objects.get(district=app.district, name=app.tehsil).name_hi
        app.save()
        return app


class RejectForm(forms.Form):
    reason = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), max_length=500)
