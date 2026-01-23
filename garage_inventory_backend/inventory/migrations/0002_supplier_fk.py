from django.db import migrations, models
import django.db.models.deletion


def forwards(apps, schema_editor):
    InventoryItem = apps.get_model("inventory", "InventoryItem")
    Supplier = apps.get_model("suppliers", "Supplier")

    for it in InventoryItem.objects.all():
        name = (getattr(it, "supplier_name", "") or "").strip()
        if not name:
            continue
        sup = Supplier.objects.filter(name=name).first()
        if sup:
            it.supplier = sup
            it.save(update_fields=["supplier"])


class Migration(migrations.Migration):
    dependencies = [
        ("suppliers", "0001_initial"),
        ("inventory", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="inventoryitem",
            old_name="supplier",
            new_name="supplier_name",
        ),
        migrations.AddField(
            model_name="inventoryitem",
            name="supplier",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="inventory_items",
                to="suppliers.supplier",
            ),
        ),
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]