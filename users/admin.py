from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, CivilianProfile


class CivilianProfileInline(admin.StackedInline):
    model = CivilianProfile
    can_delete = False
    extra = 0

class CustomUserAdmin(UserAdmin):
    model = User

    fieldsets = UserAdmin.fieldsets + (
        ('Role Information', {'fields': ('role',)}),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Role Information', {'fields': ('role',)}),
    )


admin.site.register(User, CustomUserAdmin)
admin.site.register(CivilianProfile)
