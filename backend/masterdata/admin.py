from django.contrib import admin

from .models import AgeClass, CompetitionClass, Discipline


@admin.register(Discipline)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'sort_order')


@admin.register(AgeClass)
class AgeClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'min_age', 'max_age', 'is_youth', 'promotable', 'strength', 'sort_order')


@admin.register(CompetitionClass)
class CompetitionClassAdmin(admin.ModelAdmin):
    list_display = ('number', 'name', 'discipline', 'age_class', 'gender', 'valid_from', 'valid_until')
    list_filter = ('discipline', 'age_class', 'gender')
    search_fields = ('name', 'number')
