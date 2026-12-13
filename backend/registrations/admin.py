from django.contrib import admin

from .models import Archer, ArcherContact, Registrant, Registration


@admin.register(Registrant)
class RegistrantAdmin(admin.ModelAdmin):
    list_display = ('email', 'created_at', 'last_login_at')
    search_fields = ('email',)


@admin.register(Archer)
class ArcherAdmin(admin.ModelAdmin):
    list_display = ('last_name', 'first_name', 'birth_year', 'gender', 'federation', 'member_no', 'promotion_target')
    search_fields = ('last_name', 'first_name', 'member_no')
    list_filter = ('federation', 'gender')


@admin.register(ArcherContact)
class ArcherContactAdmin(admin.ModelAdmin):
    list_display = ('registrant', 'last_name', 'first_name', 'archer')


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('id', 'tournament', 'snapshot_last_name', 'snapshot_first_name', 'competition_class', 'status')
    list_filter = ('status', 'tournament')
