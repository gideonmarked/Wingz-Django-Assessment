"""
Management command to create (or update) a starter admin user for local development.

Usage:
    python manage.py create_starter_admin

Optional:
    python manage.py create_starter_admin --email admin@example.com --password adminpass123
    python manage.py create_starter_admin --no-token
    python manage.py create_starter_admin --reset-password
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from rides.models import User, APIToken


class Command(BaseCommand):
    help = "Create or update a starter admin user (and optionally create an API token)"

    def add_arguments(self, parser):
        parser.add_argument("--email", default="admin@example.com")
        parser.add_argument("--password", default="adminpass123")
        parser.add_argument("--first-name", default="Admin")
        parser.add_argument("--last-name", default="User")
        parser.add_argument("--phone-number", default="+10000000000")

        parser.add_argument(
            "--no-token",
            action="store_true",
            help="Do not create an API token for the admin user.",
        )
        parser.add_argument(
            "--reset-password",
            action="store_true",
            help="Reset the password even if the user already exists.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        email = options["email"]
        password = options["password"]
        first_name = options["first_name"]
        last_name = options["last_name"]
        phone_number = options["phone_number"]
        create_token = not options["no_token"]
        reset_password = options["reset_password"]

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "first_name": first_name,
                "last_name": last_name,
                "phone_number": phone_number,
                "role": "admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )

        if created:
            user.set_password(password)
            user.save(update_fields=["password"])
            self.stdout.write(self.style.SUCCESS(f"Created starter admin: {email}"))
        else:
            changed_fields = []

            # Ensure admin privileges for local usage
            if user.role != "admin":
                user.role = "admin"
                changed_fields.append("role")
            if not user.is_staff:
                user.is_staff = True
                changed_fields.append("is_staff")
            if not user.is_superuser:
                user.is_superuser = True
                changed_fields.append("is_superuser")

            # Ensure required profile fields are set (keep existing if already set)
            if not user.first_name and first_name:
                user.first_name = first_name
                changed_fields.append("first_name")
            if not user.last_name and last_name:
                user.last_name = last_name
                changed_fields.append("last_name")
            if (not user.phone_number) and phone_number:
                user.phone_number = phone_number
                changed_fields.append("phone_number")

            if reset_password:
                user.set_password(password)
                changed_fields.append("password")

            if changed_fields:
                user.save(update_fields=changed_fields)
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Updated existing user to starter admin: {email} "
                        f"(updated: {', '.join(changed_fields)})"
                    )
                )
            else:
                self.stdout.write(f"Starter admin already exists: {email}")

        if create_token:
            token, token_created = APIToken.objects.get_or_create(user=user)
            if token_created:
                self.stdout.write(self.style.SUCCESS("Created API token for admin."))
            else:
                self.stdout.write("API token already exists for admin.")
            self.stdout.write(self.style.WARNING(f"Token: {token.key}"))

        self.stdout.write(self.style.WARNING("Default credentials are for local dev only. Change them for real deployments."))

