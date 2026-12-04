from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import ClaimSubmission


@receiver(post_delete, sender=ClaimSubmission)
def delete_report_file(sender, instance, **kwargs):
    if instance.report:
        instance.report.delete(save=False)
