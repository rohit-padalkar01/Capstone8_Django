# NetPulse Django inventory

This standalone capstone uses Django Admin to maintain a network device inventory.
Status is entered manually; nothing polls the network. The development database
is a new SQLite file beside `manage.py`, independent of any other project.

## Set up

Open a terminal at the workspace root. This project was tested with Python 3.14.
Create the virtual environment only if `.venv` does not already exist. Activate
it in each new terminal before running the remaining commands.

**Windows PowerShell**

```powershell
py --version
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS or Linux**

```sh
python3 --version
python3 -m venv .venv
source .venv/bin/activate
```

Install the pinned dependencies:

```sh
python -m pip install -r requirements.txt
```

On a fresh clone, generate the local signing key **once**. Skip this step if
`.django-secret-key` already exists. The command refuses to overwrite an existing
key, and Git ignores the file. Keep it private.

```sh
python -c "from django.core.management.utils import get_random_secret_key; f = open('.django-secret-key', 'x', encoding='utf-8'); f.write(get_random_secret_key()); f.close()"
```

Initialize the database:

```sh
python manage.py check
python manage.py migrate
python manage.py showmigrations devices
```

`migrate` applies the included initial migration and sets up the built-in
authentication and admin tables. `[X] 0001_initial` means the devices table
is ready. After changing a model, run `python manage.py makemigrations devices`,
review the generated migration, then run `python manage.py migrate`.
`python manage.py makemigrations --check --dry-run` checks for model changes
without writing migration files.

## Use Django Admin

1. Run `python manage.py createsuperuser` interactively. Enter your chosen
   username, email when prompted, and password twice. The password stays hidden
   as you type. No account or password is supplied by this project.
2. Run `python manage.py runserver 127.0.0.1:8085` and open <http://127.0.0.1:8085/admin/>.
3. Sign in, open **Devices**, and choose **Add device**. Enter a unique device
   ID, name, type, IPv4 or IPv6 address, and location. Status starts as **Online**.
4. Open an existing device to edit or delete it. The list sorts by device ID;
   search by ID, name, or IP, and filter by type or status.
5. Press Ctrl+C in the terminal to stop the development server.

## Browse the inventory

The [overview](http://127.0.0.1:8085/) counts all devices, online devices,
offline devices and distinct locations. The [inventory](http://127.0.0.1:8085/devices/)
lists devices by ID. Search by name, ID, IP or location and optionally select a
type and status. **Apply filters** puts the selections in the URL so you can
bookmark the result; **Clear filters** returns to the full list. Neither action
changes records. **Add Device** opens the standard admin form (sign-in required).

**MTV request flow:** Browser -> URL -> view -> model/ORM -> SQLite -> template
-> browser. Django matches the URL to a view in `devices/views.py`. The view
uses the `Device` model and ORM to count or filter rows in this project's SQLite
database, then passes the results to a template. The template extends the shared
page layout and renders HTML, which Django returns to the browser.

## Read devices with the ORM

Django's object-relational mapper (ORM) lets you query rows as Python objects.
Run `python manage.py shell` and try these read-only queries:

```python
from devices.models import Device

Device.objects.all()                                    # SELECT the inventory rows
Device.objects.count()                                  # SELECT COUNT(*)
Device.objects.filter(status="Online")                   # WHERE status = 'Online'
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="dns")       # LIKE '%dns%' on SQLite
```

`filter()` adds a SQL `WHERE` condition. QuerySets are lazy: displaying or
iterating over one retrieves its rows. Add `.count()` to a filter to count
matches instead. Run `exit()` to leave the shell.

## Seed the inventory

After migrations, run `python manage.py seed_devices`. The command looks up
each sample by its unique device ID and inserts it only if missing. It never
resets a learner's edits. `existing` counts matching sample IDs; `current total`
counts all devices, including unrelated records.

Starting empty, expect **15 devices: 11 Online, 4 Offline, 5 distinct locations**.
Chennai, Bengaluru, Hyderabad, Coimbatore and Mumbai each have one Router, one
Switch and one Server. Running the command again reports 0 created and 15
existing. With learner records, dashboard totals reflect the actual database.

## Screenshot checklist

- [ ] Terminal: seed command output on first run and rerun.
- [ ] Overview: all four counters.
- [ ] Inventory: all columns, then search `Chennai`, type `Server`, status `Offline`.
- [ ] Signed-in admin: Devices search and type/status sidebar filters.
- [ ] Inventory **Add Device** link: authorized admin form (no save needed).
- [ ] Terminal: Django system check and passing tests. Keep credentials out of screenshots.

## Test

Run `python manage.py check` and `python manage.py test`. Django creates a
separate test database for the model, admin and frontend tests; test records
do not populate the inventory.
