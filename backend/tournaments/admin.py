from django.contrib import admin

from .models import Tournament


@admin.register(Tournament)
class TournamentAdmin(admin.ModelAdmin):
    list_display = ('title', 'verein', 'kind', 'competition_type', 'date_from', 'status')
    list_filter = ('kind', 'competition_type', 'status', 'verein')
    search_fields = ('title', 'location', 'verein__name')
    readonly_fields = ('extraction', 'created_by', 'created_at', 'updated_at')
