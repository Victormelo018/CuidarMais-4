from django.db import models
from django.contrib.auth.models import User

class ServiceCategory(models.Model):
    name = models.CharField("Nome", max_length=100, unique=True)
    description = models.TextField("Descrição", blank=True)

    class Meta:
        verbose_name = "Categoria de Serviço"
        verbose_name_plural = "Categorias de Serviço"
        ordering = ["name"]

    def __str__(self):
        return self.name


class ClientProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="client_profile")
    bio = models.TextField("Bio", blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)

    class Meta:
        verbose_name = "Perfil de Cliente"
        verbose_name_plural = "Perfis de Cliente"

    def __str__(self):
        return f"Cliente: {self.user.username}"


class ProfessionalProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="professional_profile")
    categories = models.ManyToManyField(ServiceCategory, related_name="professionals", blank=True)
    bio = models.TextField("Bio", blank=True)
    base_price = models.DecimalField("Preço base (R$)", max_digits=10, decimal_places=2, default=0)
    city = models.CharField("Cidade", max_length=100, blank=True)
    district = models.CharField("Bairro", max_length=100, blank=True)
    availability_notes = models.CharField("Disponibilidade", max_length=200, blank=True)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    whatsapp_number = models.CharField("Número do WhatsApp", max_length=20, blank=True, null=True)
    coren_number = models.CharField(max_length=50, blank=True)
    certificate = models.FileField(upload_to='certificates/', blank=True)
    accepted_terms = models.BooleanField(default=False)
    verified = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Perfil de Profissional"
        verbose_name_plural = "Perfis de Profissional"

    def __str__(self):
        return f"Profissional: {self.user.username}"


class WorkPhoto(models.Model):
    professional = models.ForeignKey(ProfessionalProfile, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="professionals/")
    caption = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = "Foto de Trabalho"
        verbose_name_plural = "Fotos de Trabalho"

    def __str__(self):
        return f"Foto de {self.professional.user.username}: {self.caption or 'Sem legenda'}"


class Request(models.Model):
    STATUS_CHOICES = [
        ("ABERTA", "Aberta"),
        ("EM_NEGOCIACAO", "Em negociação"),
        ("CONTRATADA", "Contratada"),
        ("CANCELADA", "Cancelada"),
        ("CONCLUIDA", "Concluída"),
    ]

    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name="requests")
    category = models.ForeignKey(ServiceCategory, on_delete=models.PROTECT, related_name="requests")
    title = models.CharField("Título", max_length=120)
    description = models.TextField("Descrição")
    city = models.CharField("Cidade", max_length=100, blank=True)
    district = models.CharField("Bairro", max_length=100, blank=True)
    preferred_dates = models.DateTimeField("Data/horário preferido", null=True, blank=True)
    budget_hint = models.DecimalField("Orçamento sugerido (R$)", max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField("Status", max_length=20, choices=STATUS_CHOICES, default="ABERTA")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Solicitação"
        verbose_name_plural = "Solicitações"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.client.username})"


class Proposal(models.Model):
    STATUS_CHOICES = [
        ("ENVIADA", "Enviada"),
        ("ACEITA", "Aceita"),
        ("RECUSADA", "Recusada"),
    ]

    request = models.ForeignKey(Request, on_delete=models.CASCADE, related_name="proposals")
    professional = models.ForeignKey(User, on_delete=models.CASCADE, related_name="proposals")
    message = models.TextField("Mensagem")
    proposed_price = models.DecimalField("Preço proposto (R$)", max_digits=10, decimal_places=2)
    status = models.CharField("Status", max_length=20, choices=STATUS_CHOICES, default="ENVIADA")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Proposta"
        verbose_name_plural = "Propostas"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Proposta de {self.professional.username} para {self.request.title}"


class Booking(models.Model):
    STATUS_CHOICES = [
        ("PENDENTE", "Pendente"),
        ("CONFIRMADO", "Confirmado"),
        ("CONCLUIDO", "Concluído"),
        ("CANCELADO", "Cancelado"),
    ]

    request = models.OneToOneField(Request, on_delete=models.CASCADE, related_name="booking")
    professional = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings_as_professional")
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bookings_as_client")
    agreed_price = models.DecimalField("Preço acordado (R$)", max_digits=10, decimal_places=2)
    date_time = models.CharField("Data/horário combinado", max_length=100, blank=True)
    status = models.CharField("Status", max_length=12, choices=STATUS_CHOICES, default="PENDENTE")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Agendamento"
        verbose_name_plural = "Agendamentos"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Agendamento #{self.id} - {self.request.title}"


class Review(models.Model):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]  # 1..5

    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="review")
    professional = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reviews_received")
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reviews_made")
    rating = models.PositiveSmallIntegerField("Nota", choices=RATING_CHOICES)
    comment = models.TextField("Comentário", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Avaliação"
        verbose_name_plural = "Avaliações"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Avaliação {self.rating}/5 de {self.client.username} para {self.professional.username}"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    redirect_url = models.CharField(max_length=255, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Notificação"
        verbose_name_plural = "Notificações"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Notificação para {self.user.username}: {self.message}"
