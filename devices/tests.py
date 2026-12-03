from collections import Counter
from io import StringIO
from ipaddress import ip_address, ip_network

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


class DeviceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.device = Device.objects.create(
            device_id="RTR-01", device_name="Edge router", device_type="Router",
            ip_address="192.0.2.1", location="Main office",
        )

    def test_creation_defaults(self):
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, "Online")
        self.assertIsNotNone(self.device.created_at)

    def test_device_id_is_unique(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(
                device_id=self.device.device_id, device_name="Backup", device_type="Switch",
                ip_address="192.0.2.2", location="Annex",
            )

    def test_readable_name(self):
        self.assertEqual(str(self.device), "RTR-01 - Edge router")


class DeviceAdminTests(SimpleTestCase):
    def test_registered_with_custom_admin(self):
        self.assertIsInstance(admin.site.get_model_admin(Device), DeviceAdmin)


class FrontendTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        for number, (name, kind, status, location) in enumerate([
            ("Gateway", "Router", "Online", "North"),
            ("Backup", "Router", "Offline", "North"),
            ("Storage", "Server", "Offline", "South"),
        ], start=1):
            Device.objects.create(
                device_id=f"NET-{number}", device_name=name, device_type=kind,
                ip_address=f"192.0.2.{number}", status=status, location=location,
            )

    def test_dashboard_counts_distinct_locations(self):
        response = self.client.get("/")
        for label, count in [("Total devices", 3), ("Online", 1), ("Offline", 2),
                             ("Distinct locations", 2)]:
            self.assertContains(response, f"<dt>{label}</dt><dd>{count}</dd>", html=True)

    def test_inventory_fields_and_add_link(self):
        response = self.client.get("/devices/")
        device = Device.objects.get(device_id="NET-1")
        for value in ("NET-1", "Gateway", "Router", "192.0.2.1", "Online", "North",
                      device.created_at.date().isoformat(), reverse("admin:devices_device_add")):
            self.assertContains(response, value)

    def test_search_across_inventory_fields(self):
        for query, names in [("gate", ["Gateway"]), ("net-2", ["Backup"]),
                             (".2.3", ["Storage"]), ("nOrTh", ["Gateway", "Backup"])]:
            with self.subTest(query=query):
                response = self.client.get("/devices/", {"q": query})
                self.assertQuerySetEqual(response.context["devices"], names,
                                         transform=lambda device: device.device_name)

    def test_combined_filters_preserve_form_selections(self):
        response = self.client.get("/devices/", {
            "q": "net", "device_type": "Router", "status": "Offline",
        })
        self.assertContains(response, "Backup")
        self.assertNotContains(response, "Gateway")
        self.assertNotContains(response, "Storage")
        self.assertContains(response, 'value="net"')
        for choice in ("Router", "Offline"):
            self.assertContains(response, f'<option value="{choice}" selected>{choice}</option>', html=True)

    def test_empty_states_and_escaped_search(self):
        response = self.client.get("/devices/", {"q": 'A&B"'})
        self.assertContains(response, 'value="A&amp;B&quot;"')
        self.assertContains(response, "No devices match your filters.")
        Device.objects.all().delete()
        self.assertContains(self.client.get("/devices/"), "No devices registered yet.")


class SeedDevicesTests(TestCase):
    def seed(self):
        output = StringIO()
        call_command("seed_devices", stdout=output)
        return output.getvalue().strip()

    def test_seed_distribution_and_repeat(self):
        self.assertEqual(self.seed(), "Created: 15; existing: 0; current total: 15")
        before = list(Device.objects.order_by("pk").values())
        self.assertEqual(self.seed(), "Created: 0; existing: 15; current total: 15")
        self.assertEqual(list(Device.objects.order_by("pk").values()), before)
        self.assertEqual(Counter(d["device_type"] for d in before), {"Router": 5, "Switch": 5, "Server": 5})
        self.assertEqual(Counter(d["status"] for d in before), {"Online": 11, "Offline": 4})
        self.assertEqual({d["location"] for d in before},
                         {"Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Mumbai"})
        addresses = {ip_address(d["ip_address"]) for d in before}
        self.assertEqual(len(addresses), 15)
        private_ranges = [ip_network(cidr) for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
        self.assertTrue(all(any(ip in network for network in private_ranges) for ip in addresses))

    def test_preserves_colliding_and_unrelated_learner_records(self):
        for device_id in ("CHE-R01", "LEARNER-1"):
            Device.objects.create(device_id=device_id, device_name="Lab", device_type="Server",
                                  ip_address="10.99.0.1", location="Lab", status="Offline")
        original = list(Device.objects.order_by("pk").values())
        self.assertEqual(self.seed(), "Created: 14; existing: 1; current total: 16")
        for row in original:
            self.assertEqual(Device.objects.values().get(pk=row["id"]), row)
        self.assertEqual(self.client.get("/").context["counts"],
                         {"total": 16, "online": 10, "offline": 6, "locations": 6})

    def test_seeded_admin_search_filters_and_add_form(self):
        self.seed()
        user = get_user_model().objects.create(username="test-admin", is_staff=True, is_superuser=True)
        self.client.force_login(user)
        listing = reverse("admin:devices_device_changelist")
        for term in ("CHE-H01", "DNS", "10.10.1.3"):
            with self.subTest(term=term):
                response = self.client.get(listing, {"q": term})
                self.assertEqual([d.device_id for d in response.context["cl"].result_list], ["CHE-H01"])
        response = self.client.get(listing, {"device_type__exact": "Switch", "status__exact": "Offline"})
        self.assertEqual([d.device_id for d in response.context["cl"].result_list], ["BLR-S01"])
        add_url = reverse("admin:devices_device_add")
        self.assertContains(self.client.get("/devices/"), f'href="{add_url}"')
        self.assertContains(self.client.get(add_url), 'name="device_id"')
