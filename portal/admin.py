from django.contrib import admin
from .data import DISTRICTS
from .models import Application, CardSettings, Tehsil


admin.site.site_header = 'RPSA Admin – राष्ट्रीय पत्रकार सुरक्षा आयोग'
admin.site.site_title = 'RPSA Admin'


@admin.register(CardSettings)
class CardSettingsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not CardSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('name_en', 'name_hi', 'district', 'tehsil', 'mobile', 'status', 'card_number', 'created_at')
    list_filter = ('status', 'district')
    search_fields = ('name_en', 'mobile', 'user__username')
    # approval is done only through the Main Approver dashboard
    readonly_fields = ('status', 'card_number', 'card_year', 'issue_date', 'decided_at')


@admin.register(Tehsil)
class TehsilAdmin(admin.ModelAdmin):
    list_display = ('name', 'name_hi', 'district')
    list_filter = ('district',)
    search_fields = ('name', 'district')

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def get_form(self, request, obj=None, **kwargs):
        from django import forms
        form = super().get_form(request, obj, **kwargs)
        form.base_fields['district'] = forms.ChoiceField(choices=[(d, d) for d in DISTRICTS])
        return form
