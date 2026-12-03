from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


DEVICES = (
    ("CHE-R01", "Chennai Edge Router", "Router", "10.10.1.1", "Online", "Chennai"),
    ("CHE-S01", "Chennai Access Switch", "Switch", "10.10.1.2", "Online", "Chennai"),
    ("CHE-H01", "Chennai DNS Server", "Server", "10.10.1.3", "Offline", "Chennai"),
    ("BLR-R01", "Bengaluru Border Router", "Router", "10.10.2.1", "Online", "Bengaluru"),
    ("BLR-S01", "Bengaluru Core Switch", "Switch", "10.10.2.2", "Offline", "Bengaluru"),
    ("BLR-H01", "Bengaluru Metrics Server", "Server", "10.10.2.3", "Online", "Bengaluru"),
    ("HYD-R01", "Hyderabad Branch Router", "Router", "10.10.3.1", "Offline", "Hyderabad"),
    ("HYD-S01", "Hyderabad Access Switch", "Switch", "10.10.3.2", "Online", "Hyderabad"),
    ("HYD-H01", "Hyderabad Backup Server", "Server", "10.10.3.3", "Online", "Hyderabad"),
    ("CBE-R01", "Coimbatore WAN Router", "Router", "10.10.4.1", "Online", "Coimbatore"),
    ("CBE-S01", "Coimbatore Floor Switch", "Switch", "10.10.4.2", "Online", "Coimbatore"),
    ("CBE-H01", "Coimbatore File Server", "Server", "10.10.4.3", "Offline", "Coimbatore"),
    ("MUM-R01", "Mumbai Transit Router", "Router", "10.10.5.1", "Online", "Mumbai"),
    ("MUM-S01", "Mumbai Distribution Switch", "Switch", "10.10.5.2", "Online", "Mumbai"),
    ("MUM-H01", "Mumbai Logging Server", "Server", "10.10.5.3", "Online", "Mumbai"),
)


class Command(BaseCommand):
    help = "Add missing NetPulse sample devices without changing existing records."

    def handle(self, *args, **options):
        created = 0
        with transaction.atomic():
            for device_id, name, kind, ip, status, city in DEVICES:
                _, added = Device.objects.get_or_create(device_id=device_id, defaults={
                    "device_name": name, "device_type": kind, "ip_address": ip,
                    "status": status, "location": city,
                })
                created += int(added)
            total = Device.objects.count()
        self.stdout.write(f"Created: {created}; existing: {len(DEVICES) - created}; current total: {total}")
