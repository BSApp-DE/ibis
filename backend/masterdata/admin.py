from django.contrib import admin

from .models import AgeClass, ClassSetup, CompetitionClass, Discipline, Federation


@admin.register(Federation)
class FederationAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'member_no_pattern', 'is_default', 'sort_order')


@admin.register(Discipline)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'sort_order')


@admin.register(AgeClass)
class AgeClassAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'min_age', 'max_age', 'is_youth', 'promotable', 'strength', 'sort_order')


@admin.register(CompetitionClass)
class CompetitionClassAdmin(admin.ModelAdmin):
    list_display = ('number', 'name', 'discipline', 'age_class', 'gender')
    list_filter = ('discipline', 'age_class', 'gender')
    search_fields = ('name', 'number')


@admin.register(ClassSetup)
class ClassSetupAdmin(admin.ModelAdmin):
    list_display = ('competition_class', 'competition_type', 'distance_label', 'face', 'peg', 'merged_into')
    list_filter = ('competition_type', 'competition_class__discipline')
