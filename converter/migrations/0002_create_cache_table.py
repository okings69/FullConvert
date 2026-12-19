"""Crée la table du cache en base (django_cache) pendant `migrate`.

Évite l'erreur « no such table: django_cache » si l'on oublie `createcachetable`.
La commande ne fait rien si la table existe déjà.
"""
from django.core.management import call_command
from django.db import migrations


def create_cache_table(apps, schema_editor):
    call_command("createcachetable", database=schema_editor.connection.alias, verbosity=0)


class Migration(migrations.Migration):
    dependencies = [("converter", "0001_initial")]

    operations = [migrations.RunPython(create_cache_table, migrations.RunPython.noop)]
