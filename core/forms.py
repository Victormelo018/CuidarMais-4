
from django import forms
from .models import Request, Review

class RequestForm(forms.ModelForm):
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