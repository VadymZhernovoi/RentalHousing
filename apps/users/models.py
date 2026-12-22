from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.lookups import In
from django.utils.translation import gettext_lazy as _

from ..core.enums import Roles


class User(AbstractUser):
    email = models.EmailField(_("email address"), unique=True)
    role = models.CharField(max_length=20, choices=Roles.choices, verbose_name=_("Role"))
    nickname = models.CharField(_("nickname"), max_length=30, blank=True, null=True, help_text=_("Visible to others"))

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']

    class Meta(AbstractUser.Meta):
        constraints = [
            models.CheckConstraint(
                # The default MySQL collation treats RENTER and rénter as renter.
                # HEX compares exact UTF-8 bytes on both MySQL and SQLite.
                condition=In(
                    models.Func("role", function="HEX", output_field=models.CharField()),
                    [role.encode().hex().upper() for role in Roles.values],
                ),
                name="user_role_valid",
            ),
        ]

    def save(self, *args, **kwargs):
        # Django's createsuperuser sets is_superuser but doesn't ask for a role.
        if self._state.adding and self.is_superuser and not self.role:
            self.role = Roles.ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} - {self.role}"
