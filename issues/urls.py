from django.urls import path
from . import views

urlpatterns = [
    path('submit/', views.submit_issue, name='submit_issue'),
    path('admin-issues/', views.admin_issue_list, name='admin_issue_list'),
    path('update-status/<int:issue_id>/', views.update_issue_status, name='update_issue_status'),
    path('issues/', views.issue_list, name='issue_list'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('issues/<int:issue_id>/withdraw/', views.withdraw_issue, name='withdraw_issue'),
    path('edit/<int:issue_id>/', views.edit_issue, name='edit_issue'),
    path('my/', views.my_issues, name='my_issues'),
    path('all/', views.all_issues, name='all_issues'),
    path('vote/<int:pk>/', views.vote_issue, name='vote_issue'),
    path('issues/<int:issue_id>/assign/', views.assign_issue, name='assign_issue'),  # NEW
    path('field-officers/', views.field_officer_list, name='field_officer_list'),
    path('field-officers/add/', views.add_field_officer, name='add_field_officer'),
    path('field-officers/<int:field_officer_id>/reset-password/', views.reset_field_officer_password, name='reset_field_officer_password'),
    path('field-officers/<int:field_officer_id>/edit-department/', views.edit_field_officer_department, name='edit_field_officer_department'),
    path('departments/', views.manage_departments, name='manage_departments'),
    path('departments/add/', views.add_department, name='add_department'),
    path('departments/<int:department_id>/delete/', views.delete_department, name='delete_department'),
    path('detail/<int:issue_id>/', views.issue_detail, name='issue_detail'),
    path('delete-field-officer/<int:field_officer_id>/', views.delete_field_officer, name='delete_field_officer'),
    path('issues/<int:issue_id>/submit-resolution/', views.submit_resolution, name='submit_resolution'),
    path('admin/resolution-reports/<int:report_id>/review/', views.review_resolution, name='review_resolution'),
    path('admin/resolution-reports/', views.admin_resolution_list, name='admin_resolution_list'),
    ]