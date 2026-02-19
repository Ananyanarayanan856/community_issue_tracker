from django.contrib import admin
from django.db.models import OuterRef, Subquery, Count, IntegerField, Value, Case, When
from .models import Issue

class IssueAdmin(admin.ModelAdmin):
    list_display = ('title', 'pincode', 'city', 'priority_count', 'assigned_field_officer', 'status', 'created_at')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        sub = Issue.objects.filter(
            title=OuterRef('title'),
            pincode=OuterRef('pincode'),
            city=OuterRef('city')
        ).values('title').annotate(cnt=Count('pk')).values('cnt')
        return qs.annotate(
            priority_count=Subquery(sub, output_field=IntegerField()),
            assigned_flag=Case(When(assigned_field_officer__isnull=True, then=Value(0)), default=Value(1), output_field=IntegerField())
        ).order_by('assigned_flag', '-priority_count', '-created_at')

    def priority_count(self, obj):
        return getattr(obj, 'priority_count', 0) or 0
    priority_count.admin_order_field = 'priority_count'

admin.site.register(Issue, IssueAdmin)