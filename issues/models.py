from django.db import models
from django.conf import settings
from django.utils import timezone


class Issue(models.Model):

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('withdrawn', 'withdrawn'),
    )

    CATEGORY_CHOICES = (
        ('road', 'Road'),
        ('water', 'Water'),
        ('electricity', 'Electricity'),
        ('waste', 'Waste Management'),
        ('other', 'Other'),
    )

    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Location fields
    street_address = models.CharField(max_length=255, blank=True, help_text="Street name/number")
    city = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    # Image upload
    image = models.ImageField(upload_to='issues/%Y/%m/%d/', null=True, blank=True)

    # ✅ use AUTH_USER_MODEL
    civilian = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    assigned_field_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='assigned_issues'
    )

    admin_comment = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_issues'
    )
    is_withdrawn = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['title', 'pincode', 'civilian'], name='unique_civilian_complaint')
        ]


class Vote(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='votes')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('issue', 'user')

    def __str__(self):
        return f"{self.user.username} voted for {self.issue.title}"


class ResolutionReport(models.Model):
    RESOLUTION_TYPE_CHOICES = (
        ('permanent', 'Permanent Resolution'),
        ('temporary', 'Temporary Resolution'),
        ('not_resolved', 'Not Resolved'),
    )

    NOT_RESOLVED_REASONS = (
        ('outside_jurisdiction', 'Outside jurisdiction'),
        ('budget_constraint', 'Budget constraint'),
        ('land_dispute', 'Land dispute'),
        ('technical_limitation', 'Technical limitation'),
    )

    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='resolution_reports')
    action_taken = models.TextField()
    resolution_type = models.CharField(max_length=20, choices=RESOLUTION_TYPE_CHOICES)
    after_image = models.ImageField(upload_to='resolutions/%Y/%m/%d/', null=True, blank=True)
    reason = models.CharField(max_length=50, choices=NOT_RESOLVED_REASONS, blank=True)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='submitted_resolutions')
    submitted_at = models.DateTimeField(auto_now_add=True)

    # admin review fields
    approval_status = models.CharField(max_length=10, choices=(('pending','Pending'),('approved','Approved'),('rejected','Rejected')), default='pending')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='reviewed_resolutions')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    admin_comment = models.TextField(blank=True)

    def approve(self, reviewer):
        self.approval_status = 'approved'
        self.reviewed_by = reviewer
        self.reviewed_at = timezone.now()
        self.save()
        self.issue.status = 'resolved'
        self.issue.save()

    def reject(self, reviewer, comment=''):
        self.approval_status = 'rejected'
        self.reviewed_by = reviewer
        self.reviewed_at = timezone.now()
        self.admin_comment = comment
        self.save()
        self.issue.status = 'in_progress'
        self.issue.save()