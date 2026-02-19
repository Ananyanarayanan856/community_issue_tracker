from django.urls import path
from . import views

urlpatterns = [
    path('field-officer-dashboard/', views.field_officer_dashboard, name='field_officer_dashboard'),
    path('field-officer-issue/<int:issue_id>/', views.field_officer_issue_detail, name='field_officer_issue_detail'),
    path('civilian-dashboard/', views.civilian_dashboard, name='civilian_dashboard'),
    path('notifications/', views.notifications, name='notifications'),
    path('rules/', views.view_rules, name='view_rules'),
    path('rules/<str:department_name>/', views.view_rules, name='view_rules_detail'),

]