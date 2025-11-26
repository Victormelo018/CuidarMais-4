from django.contrib import admin
from .models import ServiceCategory, ClientProfile, ProfessionalProfile, WorkPhoto, Request, Proposal, Booking, Review

@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)

@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "bio")
    search_fields = ("user__username", "bio")

class WorkPhotoInline(admin.TabularInline):
    model = WorkPhoto
    extra = 1

@admin.register(ProfessionalProfile)
class ProfessionalProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "coren_number", "certificate", "verified", "accepted_terms")
    search_fields = ("user__username", "city", "district")
    filter_horizontal = ("categories",)
    inlines = [WorkPhotoInline]
    actions = ['mark_verified', 'mark_rejected']

    @admin.action(description='Marcar como verificado')
    def mark_verified(self, request, queryset):
        queryset.update(verified=True)
        self.message_user(request, "Profissionais marcados como verificados.")

    @admin.action(description='Marcar como rejeitado')
    def mark_rejected(self, request, queryset):
        queryset.update(verified=False)
        self.message_user(request, "Profissionais marcados como rejeitados.")

@admin.register(Request)
class RequestAdmin(admin.ModelAdmin):
    list_display = ("title", "client", "category", "status", "created_at", "city", "district")
    list_filter = ("status", "category", "city")
    search_fields = ("title", "description", "client__username")

@admin.register(Proposal)
class ProposalAdmin(admin.ModelAdmin):
    list_display = ("request", "professional", "proposed_price", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("request__title", "professional__username")

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("request", "client", "professional", "agreed_price", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("request__title", "professional__username", "client__username")



@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("booking", "professional", "client", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("booking__request__title", "professional__username", "client__username")
