from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from issues.models import Issue
@login_required
def field_officer_dashboard(request):
    if request.user.role != 'field_officer':
        return HttpResponseForbidden("Access denied")
    
    # Get assigned issues for this field officer (exclude withdrawn)
    assigned_issues = Issue.objects.filter(assigned_field_officer=request.user, is_withdrawn=False)
    pending_count = assigned_issues.filter(status='pending').count()
    in_progress_count = assigned_issues.filter(status='in_progress').count()
    resolved_count = assigned_issues.filter(status='resolved').count()
    
    # Get unread messages
    from users.models import Message
    unread_messages = Message.objects.filter(recipients=request.user, is_read=False)
    unread_count = unread_messages.count()
    
    context = {
        'assigned_issues': assigned_issues,
        'pending_count': pending_count,
        'in_progress_count': in_progress_count,
        'resolved_count': resolved_count,
        'unread_messages': unread_messages[:5],  # Show last 5 messages
        'unread_count': unread_count,
    }
    return render(request, 'field_officer_dashboard.html', context)
@login_required
def civilian_dashboard(request):
    if request.user.role != 'civilian':
        return HttpResponseForbidden("Access denied")
    
    # Check if civilian has completed their profile
    from users.models import CivilianProfile, Message
    try:
        profile = CivilianProfile.objects.get(user=request.user)
        # Check if profile is complete (has at least phone, city, district, state)
        if not profile.phone or not profile.city or not profile.district or not profile.state:
            messages.warning(request, "Please complete your profile before accessing the dashboard.")
            return redirect('civilian_profile')
    except CivilianProfile.DoesNotExist:
        messages.warning(request, "Please complete your profile before accessing the dashboard.")
        return redirect('civilian_profile')
    
    # Get their issues
    issues = Issue.objects.filter(civilian=request.user)
    pending_count = issues.filter(status='pending').count()
    resolved_count = issues.filter(status='resolved').count()
    
    # Get unread messages
    unread_messages = Message.objects.filter(recipients=request.user, is_read=False)
    unread_count = unread_messages.count()
    
    context = {
        'issues': issues,
        'pending_count': pending_count,
        'resolved_count': resolved_count,
        'unread_messages': unread_messages[:5],  # Show last 5 messages
        'unread_count': unread_count,
    }
    
    return render(request, 'civilian_dashboard.html', context)
@login_required
def notifications(request):
    return render(request, 'notifications.html')

@login_required
def field_officer_issue_detail(request, issue_id):
    if request.user.role != 'field_officer':
        return HttpResponseForbidden("Access denied")
    
    issue = get_object_or_404(Issue, id=issue_id)
    
    # Check if this issue is assigned to the field officer
    if issue.assigned_field_officer != request.user:
        return HttpResponseForbidden("You can only view your assigned issues")
    
    return render(request, 'issues/field_officer_issue_detail.html', {'issue': issue})
@login_required
def view_rules(request, department_name=None):
    """Display safety rules by department"""
    from users.models import Department
    
    departments = Department.objects.all()
    
    # Define safety rules by department
    safety_rules = {
        'road': {
            'title': '🛣️ Road & Infrastructure',
            'laws': [
                'Safe Construction: The law says every road must be built using materials and designs that keep both cars and walkers safe.',
                'Public Access: No person or business is allowed to block a public road or sidewalk with a shop, wall, or fence.',
                'Land Compensation: If the government needs your land to widen a road, they are legally required to pay you a fair price.',
                'Tax Accountability: The money collected from road taxes must be used specifically for fixing roads and adding safety signs.',
                'Accident Rights: If someone is hurt in a road accident, they have a legal right to get immediate medical and financial help.',
            ],
            'rules': [
                'Pothole Fixes: If a road is new (under warranty), the contractor must fix any pothole within 48 hours of a report.',
                'Speed Breaker Size: To prevent car damage, a speed breaker must be exactly 10cm high and 3.5m wide.',
                'Paint for Visibility: All speed breakers must be painted with black and white stripes so drivers can see them at night.',
                'Sidewalk Width: In busy city areas, a sidewalk (footpath) should be at least 1.8 meters wide so people don\'t have to walk in traffic.',
                'Glow-in-the-dark Signs: All important road signs must be made of "reflective" material that glows when car headlights hit them.',
            ]
        },
        'water': {
            'title': '💧 Water & Sanitation',
            'laws': [
                'Clean Water Rights: It is a crime to dump trash, chemicals, or factory waste into any river, lake, or public well.',
                'Human Dignity: No worker can be forced to enter a sewer pipe without proper machines and safety suits.',
                'Saving Resources: New buildings are legally required to have "Rainwater Harvesting" to save water from the roof.',
                'Polluter Pays: If a company ruins the local groundwater, they are legally responsible for the cost of cleaning it up.',
                'Right to Water: Your local government is obligated to provide a minimum amount of safe, drinkable water to every home.',
            ],
            'rules': [
                'Daily Supply: In cities, the goal is for every person to receive at least 135 liters of water every single day.',
                'Trash Sorting: Every house must keep two bins: "Wet" for food waste and "Dry" for plastics and paper.',
                'Septic Tank Safety: To prevent sickness, a septic tank must be built at least 15 meters away from any drinking water well.',
                'Borewell Permits: You must register a borewell before digging, and if you stop using it, you must seal it with a heavy cover.',
                'Water Testing: Tap water must be regularly tested to ensure it doesn\'t have too much Chlorine, Lead, or Arsenic.',
            ]
        },
        'electricity': {
            'title': '⚡ Electricity & Energy',
            'laws': [
                'No Illegal Tapping: Hooking a wire directly to a power pole or "jumping" the meter is a serious crime.',
                'Safe Distance: Power lines must be placed far enough away from homes so they don\'t accidentally shock someone.',
                'Energy Efficiency: Large commercial buildings are legally required to use power-saving lights and cooling systems.',
                'Appliance Ratings: Items like ACs and Fridges must have "Star Labels" to tell you how much electricity they will waste.',
                'Notice Period: You have a right to be told at least 24 hours in advance if the power company plans a long maintenance cut.',
            ],
            'rules': [
                'Theft Fines: If caught stealing power, the fine is usually 3 times the cost of the electricity that was used.',
                'Wire Height: High-tension (dangerous) power wires must be at least 15 feet above the top of a flat roof.',
                'Safety Switch: Every home should have an "ELCB" or "RCCB" switch that automatically cuts power if a human gets a shock.',
                'Streetlight Repair: If a street light goes out, the local electricity board should fix it within 1 to 3 days.',
                'Smart Tracking: Users with smart meters have the right to see their power usage hour-by-hour on an app.',
            ]
        },
        'waste': {
            'title': '🌳 Environment & Public Awareness',
            'laws': [
                'Tree Protection: You cannot cut down a large tree, even on your own property, without a permit from the "Tree Officer."',
                'Noise Control: Loud music and microphones are not allowed to disturb the neighborhood late at night.',
                'Air Protection: Builders are legally responsible for keeping dust from their construction site out of other people\'s homes.',
                'Plastic Ban: It is illegal to manufacture or sell "Single-Use Plastics" like thin carry bags, straws, and plastic forks.',
                'Green Courts: There is a special court (the NGT) that only handles cases about environment and pollution.',
            ],
            'rules': [
                '10-for-1 Rule: If a project requires cutting down 1 tree, the builders are often required to plant 10 new ones.',
                'Quiet Hours: No loudspeakers are allowed in residential areas between 10:00 PM and 6:00 AM.',
                'Dust Nets: All construction sites must be covered with "Green Mesh" cloth to catch flying cement and sand.',
                'No Burning: Burning plastic or dry leaves in public streets is a fineable offense because it poisons the air.',
                'Park Rights: Public parks are for everyone; no one is allowed to build a permanent shop or house inside a park.',
            ]
        },
        'other': {
            'title': '📜 General Rules',
            'laws': [
                'Respect public property and infrastructure',
                'Maintain noise discipline in public areas',
                'Do not block roads or public passages',
                'Follow government guidelines and regulations',
            ],
            'rules': [
                'Report any violations or unsafe conditions',
                'Cooperate with public officials',
                'Promote community welfare and safety',
                'Keep public spaces clean and safe',
            ]
        },
    }
    selected_rules = None
    if department_name and department_name in safety_rules:
        selected_rules = safety_rules[department_name]
    
    context = {
        'departments': departments,
        'safety_rules': safety_rules,
        'selected_rules': selected_rules,
        'selected_department': department_name,
    }
    
    return render(request, 'rules.html', context)