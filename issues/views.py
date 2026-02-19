from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .forms import IssueForm
from django.db import models
from users.models import User, Department
from .forms import FieldOfficerForm, DepartmentForm, AssignDepartmentForm, UpdateFieldOfficerPasswordForm, AssignIssueForm
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.contrib import messages
from django.utils import timezone
from .models import Issue, ResolutionReport, Vote
from .forms import ResolutionReportForm
@login_required
def submit_issue(request):
    if request.method == "POST":
        form = IssueForm(request.POST, request.FILES)
        if form.is_valid():
            issue = form.save(commit=False)

            # Basic duplicate-check: same title + pincode + city by same civilian
            title = form.cleaned_data.get('title', '').strip()
            pincode = form.cleaned_data.get('pincode', '').strip()
            city = form.cleaned_data.get('city', '').strip()

            duplicate_exists = Issue.objects.filter(
                title__iexact=title,
                pincode=pincode,
                city__iexact=city,
                civilian=request.user,
                is_withdrawn=False
            ).exists()

            if duplicate_exists:
                messages.error(request, "You have already submitted the same complaint for this location.")
                return render(request, 'issues/submit_issue.html', {'form': form})

            issue.created_by = request.user
            issue.civilian = request.user
            issue.save()
            return redirect('civilian_dashboard')
    else:
        form = IssueForm()

    return render(request, 'issues/submit_issue.html', {'form': form})
def admin_issue_list(request):
    issues = Issue.objects.all().annotate(vote_count=models.Count('votes'))
    
    # Add sorting by priority (vote count)
    sort = request.GET.get('sort', '')
    if sort == 'priority':
        issues = issues.order_by('-vote_count', '-created_at')
    elif sort == 'title':
        issues = issues.order_by('title')
    
    # Check which issues can be assigned (no higher priority unassigned issues exist)
    unresolved = Issue.objects.filter(
        status__in=['pending', 'in_progress'],
        is_withdrawn=False
    ).annotate(vote_count=models.Count('votes'))
    
    assignable_issues = set()
    for issue in issues:
        higher_unassigned = unresolved.filter(
            assigned_field_officer__isnull=True,
            vote_count__gt=issue.vote_count
        ).exclude(id=issue.id)
        if not higher_unassigned.exists():
            assignable_issues.add(issue.id)
    
    context = {
        'issues': issues,
        'assignable_issues': assignable_issues
    }
    return render(request, 'issues/admin_issue_list.html', context)
@login_required
def update_issue_status(request, issue_id):
    if request.user.role != 'admin':
        return redirect('home')

    issue = get_object_or_404(Issue, id=issue_id)

    if issue.is_withdrawn:
        messages.error(request, "This issue is withdrawn and cannot be modified.")
        return redirect('admin_issue_list')

    if request.method == 'POST':
        new_status = request.POST.get('status', '').strip()
        
        # Validate status is one of the allowed choices
        valid_statuses = [choice[0] for choice in Issue.STATUS_CHOICES if choice[0] != 'withdrawn']
        
        if not new_status:
            messages.error(request, "Please select a valid status.")
            return render(request, 'issues/update_issue_status.html', {'issue': issue})
        
        if new_status not in valid_statuses:
            messages.error(request, "Invalid status selected.")
            return render(request, 'issues/update_issue_status.html', {'issue': issue})
        
        try:
            issue.status = new_status
            issue.save()
            messages.success(request, f"Issue status updated to {issue.get_status_display()}!")
            return redirect('admin_issue_list')
        except Exception as e:
            messages.error(request, f"Error updating status: {str(e)}")
            return render(request, 'issues/update_issue_status.html', {'issue': issue})

    return render(request, 'issues/update_issue_status.html', {'issue': issue})

@login_required
def admin_dashboard(request):
    if request.user.role != 'admin':
        return redirect('home')

    total_issues = Issue.objects.count()
    pending_count = Issue.objects.filter(status='pending').count()
    in_progress_count = Issue.objects.filter(status='in_progress').count()
    resolved_count = Issue.objects.filter(status='resolved').count()

    context = {
        'total_issues': total_issues,
        'pending_count': pending_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
    }

    return render(request, 'issues/admin_dashboard.html', context)




@login_required
def withdraw_issue(request, issue_id):
    issue = get_object_or_404(Issue, id=issue_id, civilian=request.user)

    if issue.is_withdrawn:
        messages.warning(request, "Issue already withdrawn.")
        return redirect('issue_list')

    issue.is_withdrawn = True
    issue.status = "withdrawn"
    issue.save()

    messages.success(request, "Issue withdrawn successfully.")
    return redirect('issue_list')


@login_required
def edit_issue(request, issue_id):
    issue = Issue.objects.get(pk=issue_id)

    # Allow only owner to edit
    if issue.civilian != request.user:
        return HttpResponseForbidden("Not allowed")

    if issue.status == "withdrawn":
        return HttpResponseForbidden("Withdrawn issues cannot be edited")

    if request.method == "POST":
        form = IssueForm(request.POST, instance=issue)
        if form.is_valid():
            form.save()
            return redirect('my_issues')
    else:
        form = IssueForm(instance=issue)

    return render(request, 'issues/edit_issue.html', {'form': form})


@login_required
def my_issues(request):
    issues = Issue.objects.filter(civilian=request.user)
    return render(request, 'issues/my_issues.html', {'issues': issues})

@login_required
def all_issues(request):
    issues = Issue.objects.filter(is_withdrawn=False).prefetch_related('votes')
    
    # Search functionality
    search_query = request.GET.get('q', '').strip()
    if search_query:
        issues = issues.filter(
            models.Q(title__icontains=search_query) | 
            models.Q(description__icontains=search_query) |
            models.Q(category__icontains=search_query)
        )
    
    # Add a flag to each issue indicating if user has voted
    for issue in issues:
        issue.user_voted = issue.votes.filter(user=request.user).exists()
    
    return render(request, 'issues/all_issues.html', {
        'issues': issues,
        'search_query': search_query
    })
@login_required
def vote_issue(request, pk):
    issue = get_object_or_404(Issue, pk=pk)

    if issue.is_withdrawn:
        messages.warning(request, "Cannot vote on withdrawn issue.", extra_tags="vote")
        return redirect('all_issues')

    vote, created = Vote.objects.get_or_create(
        issue=issue,
        user=request.user
    )

    if created:
        messages.success(request, "Vote added.", extra_tags="vote")
    else:
        messages.info(request, "You already voted for this issue.", extra_tags="vote")

    return redirect('all_issues')

@login_required
def submit_resolution(request, issue_id):
    if request.user.role != 'field_officer':
        return HttpResponseForbidden("Access denied")

    issue = get_object_or_404(Issue, id=issue_id)

    # Security: Ensure only the assigned officer can submit
    if issue.assigned_field_officer and issue.assigned_field_officer != request.user:
        messages.error(request, "You are not assigned to this issue.")
        return redirect('issue_list')

    if request.method == 'POST':
        # IMPORTANT: Pass request.FILES for the 'after_image'
        form = ResolutionReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            report.issue = issue
            report.submitted_by = request.user
            report.save()

            # Update issue status so Admin knows it needs review
            # If your model doesn't have 'resolution_submitted', use 'in_progress'
            issue.status = 'in_progress' 
            issue.save()

            messages.success(request, "Resolution report submitted successfully!")
            # Redirect to the list of issues assigned to the officer
            return redirect('issue_list') 
    else:
        form = ResolutionReportForm()

    return render(request, 'issues/submit_resolution.html', {'form': form, 'issue': issue})



@login_required
def manage_departments(request):
    if request.user.role != 'admin':
        return redirect('home')

    departments = Department.objects.all()
    return render(request, 'issues/manage_departments.html', {'departments': departments})


@login_required
def add_department(request):
    if request.user.role != 'admin':
        return redirect('home')

    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Department added successfully!")
            return redirect('manage_departments')
    else:
        form = DepartmentForm()

    return render(request, 'issues/add_department.html', {'form': form})
@login_required
def issue_detail(request, issue_id):
    issue = get_object_or_404(Issue, id=issue_id)
    
    # Check if it's withdrawn
    if issue.is_withdrawn:
        messages.warning(request, "This issue has been withdrawn.")
        return redirect('all_issues')
    
    # Field officers can only see their assigned issues
    if request.user.role == 'field_officer':
        if issue.assigned_field_officer != request.user:
            return HttpResponseForbidden("You can only view your assigned issues")
    
    return render(request, 'issues/issue_detail.html', {'issue': issue, 'user_role': request.user.role})

@login_required
def delete_field_officer(request, field_officer_id):
    if request.user.role != 'admin':
        return redirect('home')

    field_officer = get_object_or_404(User, id=field_officer_id, role='field_officer')

    if request.method == 'POST':
        field_officer.delete()
        messages.success(request, f"Field Officer {field_officer.username} has been deleted successfully!")
        return redirect('field_officer_list')

    return render(request, 'issues/confirm_delete_field_officer.html', {
        'field_officer': field_officer
    })
@login_required
def delete_department(request, department_id):
    if request.user.role != 'admin':
        return redirect('home')

    department = get_object_or_404(Department, id=department_id)

    if request.method == 'POST':
        department.delete()
        messages.success(request, "Department deleted successfully!")
        return redirect('manage_departments')

    return render(request, 'issues/confirm_delete_department.html', {'department': department})

# Update issue_list view
@login_required
def issue_list(request):
    mode = request.GET.get('mode', 'own')

    if request.user.role in ['admin', 'field_officer']:
        if mode == 'all':
            issues = Issue.objects.select_related('civilian', 'assigned_field_officer')
        else:
            issues = Issue.objects.filter(assigned_field_officer=request.user)
    else:
        issues = Issue.objects.filter(civilian=request.user)

    return render(request, 'issues/issue_list.html', {
        'issues': issues,
        'mode': mode
    })

# Rename staff_list to field_officer_list
@login_required
def field_officer_list(request):
    if request.user.role != 'admin':
        return redirect('home')

    field_officers = User.objects.filter(role='field_officer').select_related('department')
    return render(request, 'issues/field_officer_list.html', {'field_officers': field_officers})

# Rename add_staff to add_field_officer
@login_required
def add_field_officer(request):
    if request.user.role != 'admin':
        return redirect('home')

    if request.method == 'POST':
        form = FieldOfficerForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Field Officer added successfully with password set!")
            return redirect('field_officer_list')
    else:
        form = FieldOfficerForm()

    return render(request, 'issues/add_field_officer.html', {'form': form})

@login_required
def assign_issue(request, issue_id):
    if request.user.role != 'admin':
        return redirect('home')

    issue = get_object_or_404(Issue, id=issue_id)

    if issue.is_withdrawn:
        messages.error(request, "Withdrawn issues cannot be assigned to field officers.")
        return redirect('admin_issue_list')
    
    if issue.status == 'resolved':
        messages.error(request, "Resolved issues cannot be reassigned.")
        return redirect('admin_issue_list')

    # PRIORITY CHECK: Get unresolved issues sorted by priority (vote count)
    unresolved_issues = Issue.objects.filter(
        status__in=['pending', 'in_progress'],
        is_withdrawn=False
    ).annotate(
        vote_count=models.Count('votes')
    ).order_by('-vote_count', 'created_at')

    
    current_issue_vote_count = issue.votes.count()
    # Check if ANY unassigned issues have higher priority (more votes)
    higher_priority_unassigned = unresolved_issues.filter(
        assigned_field_officer__isnull=True,
        vote_count__gt=current_issue_vote_count
    )

    # BLOCK ASSIGNMENT - Do not allow if higher priority issues exist
    if higher_priority_unassigned.exists():
        higher_count = higher_priority_unassigned.count()
        messages.error(request, f"❌ BLOCKED: {higher_count} higher priority unresolved issue(s) must be assigned first!")
        return redirect('admin_issue_list')

    # Only proceed with assignment if all higher priority issues are assigned
    if request.method == 'POST':
        form = AssignIssueForm(request.POST, instance=issue)
        if form.is_valid():
            form.save()
            messages.success(request, f"✅ Issue assigned successfully!")
            return redirect('admin_issue_list')
    else:
        form = AssignIssueForm(instance=issue)

    return render(request, 'issues/assign_issue.html', {
        'form': form,
        'issue': issue
    })
@login_required
def edit_field_officer_department(request, field_officer_id):
    if request.user.role != 'admin':
        return redirect('home')

    field_officer = get_object_or_404(User, id=field_officer_id, role='field_officer')

    if request.method == 'POST':
        form = AssignDepartmentForm(request.POST, instance=field_officer)
        if form.is_valid():
            form.save()
            messages.success(request, f"Department updated for {field_officer.username}!")
            return redirect('field_officer_list')
    else:
        form = AssignDepartmentForm(instance=field_officer)

    return render(request, 'issues/edit_field_officer_department.html', {
        'form': form,
        'field_officer': field_officer
    })

# Rename reset_staff_password to reset_field_officer_password
@login_required
def reset_field_officer_password(request, field_officer_id):
    """Admin can reset field officer password"""
    if request.user.role != 'admin':
        return redirect('home')

    field_officer = get_object_or_404(User, id=field_officer_id, role='field_officer')

    if request.method == 'POST':
        form = UpdateFieldOfficerPasswordForm(request.POST)
        if form.is_valid():
            password = form.cleaned_data.get('password')
            field_officer.set_password(password)
            field_officer.save()
            messages.success(request, f"Password updated for {field_officer.username}! They can now login with the new password.")
            return redirect('field_officer_list')
    else:
        form = UpdateFieldOfficerPasswordForm()

    return render(request, 'issues/reset_field_officer_password.html', {
        'form': form,
        'field_officer': field_officer
    })
@login_required
def review_resolution(request, report_id):
    if request.user.role != 'admin':
        return HttpResponseForbidden("Access denied")

    report = get_object_or_404(ResolutionReport, id=report_id)
    
    # Prevent reviewing an already approved/rejected report
    if report.approval_status != 'pending':
        messages.warning(request, "This report has already been reviewed.")
        return redirect('admin_resolution_list')

    if request.method == 'POST':
        action = request.POST.get('action') 
        admin_comment = request.POST.get('admin_comment', '')

        if action == 'approve':
            report.approve(request.user)
            messages.success(request, f"Resolution for '{report.issue.title}' approved!")
        elif action == 'reject':
            if not admin_comment:
                messages.error(request, "Please provide a comment for rejection.")
                return render(request, 'issues/admin_review_resolution.html', {'report': report})
            
            report.reject(request.user, comment=admin_comment)
            messages.info(request, "Resolution rejected and sent back to Field Officer.")

        return redirect('admin_dashboard')

    return render(request, 'issues/admin_review_resolution.html', {'report': report})
@login_required
def admin_resolution_list(request):
    if request.user.role != 'admin':
        return HttpResponseForbidden("Access denied")

    reports = ResolutionReport.objects.filter(approval_status='pending').select_related('issue', 'submitted_by').order_by('-submitted_at')
    return render(request, 'issues/admin_resolution_list.html', {'reports': reports})