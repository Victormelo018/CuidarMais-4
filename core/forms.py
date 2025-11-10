
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Request, Review, ClientProfile, ProfessionalProfile, ServiceCategory, WorkPhoto

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label="E-mail")
    user_type = forms.ChoiceField(choices=[('cliente', 'Cliente'), ('profissional', 'Profissional')], label="Tipo de usuário")
    city = forms.CharField(max_length=100, required=False, label="Cidade")
    district = forms.CharField(max_length=100, required=False, label="Bairro")
    base_price = forms.DecimalField(max_digits=10, decimal_places=2, required=False, label="Preço base")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize help texts and error messages in Portuguese
        self.fields['username'].help_text = "Obrigatório. 150 caracteres ou menos. Apenas letras, dígitos e ./+/-/_."
        self.fields['password1'].help_text = "Sua senha não pode ser muito similar às suas outras informações pessoais. Sua senha deve conter pelo menos 8 caracteres. Sua senha não pode ser uma senha comumente usada. Sua senha não pode ser inteiramente numérica."
        self.fields['password2'].help_text = "Digite a mesma senha de antes, para verificação."

        # Customize error messages
        self.fields['username'].error_messages = {
            'unique': "Um usuário com este nome já existe.",
            'invalid': "Este valor pode conter apenas letras, números e os caracteres ./+/-/_ .",
            'required': "Este campo é obrigatório.",
            'max_length': "Certifique-se de que este valor tenha no máximo 150 caracteres.",
        }

        self.fields['password1'].error_messages = {
            'password_too_similar': "Sua senha é muito similar às suas outras informações pessoais.",
            'password_too_short': "Sua senha deve conter pelo menos 8 caracteres.",
            'password_too_common': "Sua senha não pode ser uma senha comumente usada.",
            'password_entirely_numeric': "Sua senha não pode ser inteiramente numérica.",
        }

        self.fields['password2'].error_messages = {
            'password_mismatch': "As duas senhas não coincidem.",
        }

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'user_type', 'city', 'district', 'base_price')
        labels = {
            'username': 'Nome de usuário',
            'password1': 'Senha',
            'password2': 'Confirmação de senha',
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user

class ClientProfileForm(forms.ModelForm):
    class Meta:
        model = ClientProfile
        fields = ['bio', 'profile_picture']

class ProfessionalProfileForm(forms.ModelForm):
    categories = forms.ModelMultipleChoiceField(
        queryset=ServiceCategory.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )

    class Meta:
        model = ProfessionalProfile
        fields = ['city', 'district', 'base_price', 'categories', 'profile_picture']

class RequestForm(forms.ModelForm):
    preferred_dates = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        label="Data/horário preferido"
    )

    class Meta:
        model = Request
        fields = ['category', 'title', 'description', 'city', 'district', 'preferred_dates', 'budget_hint']

from .models import Proposal

class ProposalForm(forms.ModelForm):
    class Meta:
        model = Proposal
        fields = ['message', 'proposed_price']

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "comment"]

class ProfessionalBioForm(forms.ModelForm):
    whatsapp_number = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '+55'}),
        label="Número do WhatsApp"
    )
    categories = forms.ModelMultipleChoiceField(
        queryset=ServiceCategory.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Categorias de Serviço"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['profile_picture'].widget.initial_text = ''

    class Meta:
        model = ProfessionalProfile
        fields = ['bio', 'profile_picture', 'whatsapp_number', 'categories']

class WorkPhotoForm(forms.ModelForm):
    class Meta:
        model = WorkPhoto
        fields = ['image', 'caption']

WorkPhotoFormSet = forms.inlineformset_factory(ProfessionalProfile, WorkPhoto, form=WorkPhotoForm, extra=1, can_delete=True)
