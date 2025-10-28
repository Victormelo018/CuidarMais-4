from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q

from .models import ServiceCategory, ProfessionalProfile, Request, Proposal, Booking, Review
from .forms import RequestForm, ProposalForm, ReviewForm


def home(request):
    return render(request, "home.html")


def professionals_list(request):
    q = request.GET.get("q", "")
    category_id = request.GET.get("cat")

    qs = ProfessionalProfile.objects.select_related("user").prefetch_related("categories").all()

    if q:
        qs = qs.filter(
            Q(user__username__icontains=q) |
            Q(city__icontains=q) |
            Q(district__icontains=q)
        )

    if category_id:
        qs = qs.filter(categories__id=category_id)

    categories = ServiceCategory.objects.all().order_by("name")
    context = {
        "professionals": qs.order_by("user__username"),
        "categories": categories,
        "q": q,
        "category_id": category_id,
    }
    return render(request, "professionals_list.html", context)


@login_required
def request_create(request):
    if request.method == "POST":
        form = RequestForm(request.POST)
        if form.is_valid():
            req = form.save(commit=False)
            req.client = request.user
            req.save()
            return redirect('my_requests')
    else:
        form = RequestForm()
    return render(request, "request_create.html", {"form": form})


@login_required
def my_requests(request):
    qs = Request.objects.filter(client=request.user).select_related('category').order_by('-created_at')
    return render(request, "my_requests.html", {"requests": qs})


@login_required
def open_requests(request):
    # Só profissionais podem ver
    if not hasattr(request.user, 'professional_profile'):
        return render(request, "not_professional.html", status=403)

    qs = Request.objects.filter(status="ABERTA").select_related("category", "client").order_by("-created_at")
    return render(request, "open_requests.html", {"requests": qs})


@login_required
def propose_to_request(request, request_id: int):
    # Só profissionais podem enviar proposta
    if not hasattr(request.user, 'professional_profile'):
        return render(request, "not_professional.html", status=403)

    req = get_object_or_404(Request, id=request_id, status="ABERTA")

    if request.method == "POST":
        form = ProposalForm(request.POST)
        if form.is_valid():
            proposal = form.save(commit=False)
            proposal.request = req
            proposal.professional = request.user
            proposal.save()
            return redirect("open_requests")
    else:
        base = getattr(request.user.professional_profile, "base_price", 0)
        form = ProposalForm(initial={"proposed_price": base})

    return render(request, "proposal_create.html", {"form": form, "req": req})


@login_required
def request_detail(request, request_id: int):
    # só o dono da solicitação pode ver
    req = get_object_or_404(Request, id=request_id, client=request.user)
    proposals = req.proposals.select_related("professional").order_by("-created_at")
    return render(request, "request_detail.html", {"req": req, "proposals": proposals})


@login_required
def accept_proposal(request, proposal_id: int):
    # só o dono da solicitação pode aceitar
    prop = get_object_or_404(Proposal, id=proposal_id, request__client=request.user)
    if request.method == "POST":
        # aceita essa e recusa as demais
        prop.status = "ACEITA"
        prop.save()
        Proposal.objects.filter(request=prop.request).exclude(id=prop.id).update(status="RECUSADA")
        prop.request.status = "CONTRATADA"
        prop.request.save()

        # cria agendamento se ainda não existir
        Booking.objects.get_or_create(
            request=prop.request,
            defaults={
                "professional": prop.professional,
                "client": prop.request.client,
                "agreed_price": prop.proposed_price,
                "status": "PENDENTE",
            },
        )
        return redirect("bookings_list")

    # tela de confirmação
    return render(request, "proposal_accept_confirm.html", {"prop": prop})


@login_required
def bookings_list(request):
    if hasattr(request.user, 'professional_profile'):
        qs = Booking.objects.filter(professional=request.user)
    else:
        qs = Booking.objects.filter(client=request.user)
    return render(request, "bookings_list.html", {"bookings": qs})

from django.http import HttpResponseForbidden

@login_required
def booking_set_status(request, booking_id: int, status: str):
    booking = get_object_or_404(Booking, id=booking_id)

    # só cliente ou profissional daquele booking podem mexer
    if booking.client != request.user and booking.professional != request.user:
        return HttpResponseForbidden("Você não tem acesso a este agendamento.")

    # status permitidos
    allowed = {"CONFIRMADO", "CONCLUIDO", "CANCELADO"}
    if request.method == "POST" and status in allowed:
        booking.status = status
        booking.save()
        return redirect("bookings_list")

    # telinha simples de confirmação
    return render(request, "booking_status_confirm.html", {"booking": booking, "new_status": status})

@login_required
def review_create(request, booking_id: int):
    booking = get_object_or_404(Booking, id=booking_id)

    # só o cliente pode avaliar, booking precisa estar concluído e sem avaliação
    if booking.client != request.user or booking.status != "CONCLUIDO":
        return HttpResponseForbidden("Você não pode avaliar este agendamento.")
    if hasattr(booking, "review"):
        return redirect("bookings_list")

    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            rv = form.save(commit=False)
            rv.booking = booking
            rv.professional = booking.professional
            rv.client = booking.client
            rv.save()
            return redirect("bookings_list")
    else:
        form = ReviewForm()

    return render(request, "review_create.html", {"form": form, "booking": booking})
