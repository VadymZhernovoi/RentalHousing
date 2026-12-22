from django.conf import settings
from django.db import migrations, models


def check_listing_addresses(apps, schema_editor):
    Listing = apps.get_model("listings", "Listing")
    duplicate = (
        Listing.objects.using(schema_editor.connection.alias)
        .values("owner_id", "city", "location")
        .annotate(total=models.Count("pk"), first_id=models.Min("pk"))
        .filter(total__gt=1)
        .order_by("first_id")
        .first()
    )
    if duplicate:
        raise RuntimeError(
            f"Listing {duplicate['first_id']} shares an owner, city and location "
            "with another listing. Resolve duplicate addresses before migrating."
        )


class Migration(migrations.Migration):

    dependencies = [
        ('listings', '0002_rename_baby_crib_max_listing_baby_cribs_max'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(check_listing_addresses, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name='listing',
            constraint=models.UniqueConstraint(fields=('owner', 'city', 'location'), name='uniq_owner_city_location'),
        ),
    ]
