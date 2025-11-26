from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.db.models import Q, Avg
from django.http import JsonResponse

from .models import ServiceCategory, ProfessionalProfile, Request, Proposal, Booking, Review, ClientProfile, WorkPhoto, Notification
from .forms import RequestForm, ProposalForm, ReviewForm, CustomUserCreationForm, ClientProfileForm, ProfessionalProfileForm, ProfessionalBioForm, WorkPhotoFormSet


def home(request):
    context = {}
    if request.user.is_authenticated:
        if hasattr(request.user, 'professional_profile'):
            # Painel do Profissional
            context.update({
                'user_type': 'professional',
                'pending_bookings': Booking.objects.filter(professional=request.user, status="PENDENTE").count(),
                'confirmed_bookings': Booking.objects.filter(professional=request.user, status="CONFIRMADO").count(),
                'completed_bookings': Booking.objects.filter(professional=request.user, status="CONCLUIDO").count(),
            })
        else:
            # Painel do Cliente
            context.update({
                'user_type': 'client',
                'open_requests': Request.objects.filter(client=request.user, status="ABERTA").count(),
                'completed_bookings': Booking.objects.filter(client=request.user, status="CONCLUIDO").count(),
            })
        # Add unread notifications count
        context['unread_notifications'] = Notification.objects.filter(user=request.user, is_read=False).count()
    return render(request, "home.html", context)


def professionals_list(request):
    q = request.GET.get("q", "")
    category_id = request.GET.get("cat")

    qs = ProfessionalProfile.objects.select_related("user").prefetch_related("categories").all()

    qs = qs.filter(verified=True) # Only show verified professionals
    if q:
        qs = qs.filter(
            Q(user__username__icontains=q) |
            Q(city__icontains=q) |
            Q(district__icontains=q)
        )

    if category_id:
        qs = qs.filter(categories__id=category_id)

    professionals = qs.order_by("user__username")

    # Calcular média de avaliações para cada profissional
    for p in professionals:
        reviews = Review.objects.filter(professional=p.user)
        p.review_count = reviews.count()
        if reviews.exists():
            avg_rating = reviews.aggregate(avg=Avg('rating'))['avg']
            p.avg_rating = round(avg_rating, 1)
        else:
            p.avg_rating = None

    categories = ServiceCategory.objects.all().order_by("name")
    context = {
        "professionals": professionals,
        "categories": categories,
        "q": q,
        "category_id": category_id,
    }
    return render(request, "professionals_list.html", context)


@login_required
def request_create(request):
    # Only clients can create requests
    if not hasattr(request.user, 'client_profile'):
        return redirect('home')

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
    if hasattr(request.user, 'professional_profile'):
        # Professionals see all open requests
        qs = Request.objects.filter(status="ABERTA").select_related("category", "client", "client__client_profile").order_by("-created_at")
        return render(request, "open_requests.html", {"requests": qs})
    else:
        # Clients see their own open requests
        qs = Request.objects.filter(client=request.user, status="ABERTA").select_related('category').order_by('-created_at')
        return render(request, "my_requests.html", {"requests": qs})


@login_required
def propose_to_request(request, request_id: int):
    # Só profissionais podem enviar proposta
    if not hasattr(request.user, 'professional_profile'):
        return redirect('home')

    # Prevent unverified professionals from sending proposals
    if not request.user.professional_profile.verified:
        messages.error(request, "Seu cadastro está em análise. Você ainda não pode enviar propostas.")
        return redirect('home') # Or a specific page for unverified professionals
    req = get_object_or_404(Request, id=request_id, status="ABERTA")

    # Verificar se o profissional já enviou uma proposta para esta solicitação
    existing_proposal = Proposal.objects.filter(request=req, professional=request.user).exists()
    if existing_proposal:
        return render(request, "proposal_create.html", {"form": None, "req": req, "already_proposed": True})

    if request.method == "POST":
        form = ProposalForm(request.POST)
        if form.is_valid():
            proposal = form.save(commit=False)
            proposal.request = req
            proposal.professional = request.user
            proposal.save()

            # Create notification for the client
            Notification.objects.create(
                user=req.client,
                message="Você tem 1 nova proposta recebida.",
                redirect_url=f"/requests/{req.id}/"
            )

            return redirect("open_requests")
    else:
        base = getattr(request.user.professional_profile, "base_price", 0)
        form = ProposalForm(initial={"proposed_price": base})

    return render(request, "proposal_create.html", {"form": form, "req": req})


@login_required
def request_detail(request, request_id: int):
    req = get_object_or_404(Request, id=request_id)

    # Allow access if user is the client or has submitted a proposal to this request
    if req.client != request.user and not req.proposals.filter(professional=request.user).exists():
        return redirect('home')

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

        # Create notification for the professional
        Notification.objects.create(
            user=prop.professional,
            message="Sua proposta foi aceita! Verifique a solicitação.",
            redirect_url=f"/requests/{prop.request.id}/"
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

@login_required
def history_list(request):
    if hasattr(request.user, 'professional_profile'):
        qs = Booking.objects.filter(professional=request.user, status="CONCLUIDO")
    else:
        qs = Booking.objects.filter(client=request.user, status="CONCLUIDO")
    qs = qs.order_by('-created_at')
    return render(request, "history_list.html", {"bookings": qs})


@login_required
def complete_profile(request):
    # Only clients can edit profile via this view
    if not hasattr(request.user, 'client_profile'):
        return redirect('edit_profile')

    profile = request.user.client_profile
    if request.method == 'POST':
        form = ClientProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, '✅ Perfil atualizado com sucesso!')
            return redirect('home')
    else:
        form = ClientProfileForm(instance=profile)

    return render(request, 'complete_profile.html', {'form': form})


def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            user_type = form.cleaned_data['user_type']
            if user_type == 'cliente':
                ClientProfile.objects.create(user=user)
                return redirect('register_success')
            elif user_type == 'profissional':
                ProfessionalProfile.objects.create(
                    user=user,
                    city=form.cleaned_data.get('city'),
                    district=form.cleaned_data.get('district'),
                    base_price=form.cleaned_data.get('base_price'),
                    coren_number=form.cleaned_data.get('coren_number'),
                    certificate=form.cleaned_data.get('certificate'),
                    accepted_terms=form.cleaned_data.get('accepted_terms')
                )
                return redirect('verification_pending')
    else:
        form = CustomUserCreationForm()
    return render(request, 'register.html', {'form': form})


def custom_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            if hasattr(user, 'professional_profile') and not user.professional_profile.verified:
                return render(request, 'verification_pending.html')
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, "Credenciais inválidas.")
    return render(request, 'registration/login.html')


def professional_detail(request, pk: int):
    professional = get_object_or_404(ProfessionalProfile, id=pk)
    reviews = Review.objects.filter(professional=professional.user).select_related('client').order_by('-created_at')
    review_count = reviews.count()
    if reviews.exists():
        avg_rating = reviews.aggregate(avg=Avg('rating'))['avg']
        avg_rating = round(avg_rating, 1)
    else:
        avg_rating = None

    # Count completed bookings for the professional
    completed_services_count = Booking.objects.filter(
        professional=professional.user,
        status="CONCLUIDO"
    ).count()

    # Check if the logged-in user (client) has a completed booking with this professional
    completed_booking = False
    if request.user.is_authenticated and hasattr(request.user, 'client_profile'):
        completed_booking = Booking.objects.filter(
            client=request.user,
            professional=professional.user,
            status="CONCLUIDO"
        ).exists()

    context = {
        'professional': professional,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'review_count': review_count,
        'completed_services_count': completed_services_count,
        'completed_booking': completed_booking,
    }
    return render(request, 'professional_detail.html', context)

@login_required
def edit_profile(request):
    if hasattr(request.user, 'professional_profile'):
        # Lógica para profissionais
        profile = request.user.professional_profile
        if request.method == 'POST':
            if request.FILES.get('profile_picture'):
                # Handle profile picture upload
                image = request.FILES['profile_picture']
                profile.profile_picture = image
                profile.save()

                # Se for AJAX, devolve JSON para o fetch()
                if request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.POST.get('ajax') == 'true':
                    return JsonResponse({
                        'success': True,
                        'image_url': profile.profile_picture.url
                    })
                else:
                    messages.success(request, 'Foto de perfil atualizada com sucesso!')
                    return redirect('edit_profile')
            else:
                # Handle bio and photos
                bio_form = ProfessionalBioForm(request.POST, instance=profile)
                photo_formset = WorkPhotoFormSet(request.POST, request.FILES, instance=profile, queryset=WorkPhoto.objects.filter(professional=profile))

                if bio_form.is_valid():
                    bio_form.save()
                if photo_formset.is_valid():
                    instances = photo_formset.save(commit=False)
                    for instance in instances:
                        instance.professional = profile
                        instance.save()
                    photo_formset.save_m2m()  # Embora não haja m2m, para consistência
                messages.success(request, 'Perfil atualizado com sucesso!')
                return redirect('home')

        # Se não for POST, renderiza normalmente
        bio_form = ProfessionalBioForm(instance=profile)
        photo_formset = WorkPhotoFormSet(instance=profile, queryset=WorkPhoto.objects.filter(professional=profile))
        return render(request, 'profile_edit.html', {
            'bio_form': bio_form,
            'photo_formset': photo_formset,
            'professional': profile,
        })
    else:
        # Lógica para clientes
        profile = request.user.client_profile
        if request.method == 'POST':
            form = ClientProfileForm(request.POST, request.FILES, instance=profile)
            if form.is_valid():
                form.save()
                messages.success(request, 'Perfil atualizado com sucesso!')
                return redirect('home')
        else:
            form = ClientProfileForm(instance=profile)
        return render(request, 'complete_profile.html', {'form': form})

@login_required
def save_photo(request, photo_id):
    if request.method == 'POST':
        photo = get_object_or_404(WorkPhoto, id=photo_id, professional__user=request.user)
        caption = request.POST.get('caption', '')
        photo.caption = caption
        photo.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)

@login_required
def save_new_photo(request):
    if request.method == 'POST':
        professional = get_object_or_404(ProfessionalProfile, user=request.user)
        image = request.FILES.get('image')
        caption = request.POST.get('caption', '')
        if image:
            photo = WorkPhoto.objects.create(professional=professional, image=image, caption=caption)
            return JsonResponse({'success': True, 'photo_id': photo.id, 'image_url': photo.image.url, 'caption': photo.caption})
        return JsonResponse({'success': False, 'error': 'Imagem não fornecida'})
    return JsonResponse({'success': False}, status=400)


@login_required
def delete_photo(request, photo_id):
    if request.method == 'POST':
        photo = get_object_or_404(WorkPhoto, id=photo_id, professional__user=request.user)
        photo.delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


@login_required
def delete_profile_picture(request):
    if request.method == 'POST':
        professional = get_object_or_404(ProfessionalProfile, user=request.user)
        if professional.profile_picture:
            professional.profile_picture.delete()
            professional.profile_picture = None
            professional.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


@login_required
def client_detail(request, pk: int):
    client = get_object_or_404(ClientProfile, id=pk)
    # Check if the professional has a completed booking with this client
    completed_booking = Booking.objects.filter(
        professional=request.user,
        client=client.user,
        status="CONCLUIDO"
    ).exists()
    context = {
        'client': client,
        'completed_booking': completed_booking,
    }
    return render(request, 'client_detail.html', context)


@login_required
def notifications_list(request):
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    # Mark all as read when viewing
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'notifications_list.html', {'notifications': notifications})

@login_required
def mark_notification_read(request, notification_id):
    if request.method == 'POST':
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)
        notification.is_read = True
        notification.save()

        # Use the stored redirect_url
        redirect_url = notification.redirect_url or '/'

        return JsonResponse({'success': True, 'redirect_url': redirect_url})
    return JsonResponse({'success': False}, status=400)


def verification_pending(request):
    return render(request, 'verification_pending.html')

def register_success(request):
    return render(request, 'register_success.html')
