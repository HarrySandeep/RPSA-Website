from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db.models.signals import pre_save

User = get_user_model()


def only_one_superuser(sender, instance, **kwargs):
    """Exactly one Main Approver (superuser) is allowed."""
    if instance.is_superuser:
        if User.objects.filter(is_superuser=True).exclude(pk=instance.pk).exists():
            raise PermissionDenied('Only one Main Approver (superuser) account is allowed.')


pre_save.connect(only_one_superuser, sender=User, dispatch_uid='rpsa_one_superuser')
