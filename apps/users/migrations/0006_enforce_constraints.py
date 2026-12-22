from django.db import migrations, models
from django.db.models.lookups import In


VALID_ROLES = ['renter', 'lessor', 'moderator', 'admin']
VALID_ROLE = In(
    models.Func("role", function="HEX", output_field=models.CharField()),
    [role.encode().hex().upper() for role in VALID_ROLES],
)


def check_user_roles(apps, schema_editor):
    User = apps.get_model("users", "User")
    invalid_id = (
        User.objects.using(schema_editor.connection.alias)
        .exclude(VALID_ROLE)
        .values_list("pk", flat=True)
        .first()
    )
    if invalid_id is not None:
        raise RuntimeError(
            f"User {invalid_id} has a missing or unknown role. "
            "Review invalid roles and assign the correct values before migrating."
        )


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('users', '0005_alter_user_role'),
    ]

    operations = [
        migrations.RunPython(check_user_roles, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='user',
            constraint=models.CheckConstraint(condition=VALID_ROLE, name='user_role_valid'),
        ),
    ]
