import uuid
from django.db import models
from django.conf import settings


class Client(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    email = models.EmailField()
    country = models.CharField(max_length=80)
    status = models.CharField(max_length=20, default='Pending', editable=False)
    onboarding_started = models.BooleanField(default=False)
    information_requested = models.BooleanField(default=False)
    risk = models.CharField(max_length=6, blank=True, choices=[('Low', 'Low'), ('Medium', 'Medium'), ('High', 'High')])
    risk_reason = models.TextField(blank=True)
    risk_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    risk_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', 'id']

    def __str__(self):
        return self.name


class Requirement(models.Model):
    KINDS = [('Identity', 'Identity'), ('Address', 'Proof of address'), ('Funds', 'Source of funds'), ('Agreement', 'Client agreement')]
    STATES = [(x, x) for x in ['Missing', 'Submitted', 'Under Review', 'Approved', 'Rejected']]
    client = models.ForeignKey(Client, related_name='requirements', on_delete=models.CASCADE)
    kind = models.CharField(max_length=20, choices=KINDS)
    status = models.CharField(max_length=20, default='Missing', choices=STATES)
    document_type = models.CharField(max_length=80, blank=True)
    reference = models.CharField(max_length=120, blank=True)
    reason = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['id']
        constraints = [models.UniqueConstraint(fields=['client', 'kind'], name='one_requirement_per_kind')]


class History(models.Model):
    client = models.ForeignKey(Client, related_name='history', on_delete=models.CASCADE)
    action = models.CharField(max_length=120)
    old_status = models.CharField(max_length=80, blank=True)
    new_status = models.CharField(max_length=80)
    reason = models.TextField(blank=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
