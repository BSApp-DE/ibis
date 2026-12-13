from django.contrib import admin

from .models import Result


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('registration', 'value_1', 'value_2', 'status', 'updated_at')
    list_filter = ('status',)
    raw_id_fields = ('registration', 'entered_by')
