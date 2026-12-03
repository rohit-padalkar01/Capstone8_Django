from django.db.models import Count, Q
from django.shortcuts import render
from django.views.decorators.http import require_safe

from .models import Device


@require_safe
def dashboard(request):
    counts = Device.objects.aggregate(
        total=Count("pk"),
        online=Count("pk", filter=Q(status=Device.Status.ONLINE)),
        offline=Count("pk", filter=Q(status=Device.Status.OFFLINE)),
        locations=Count("location", distinct=True),
    )
    return render(request, "devices/dashboard.html", {"counts": counts})


@require_safe
def device_list(request):
    query = request.GET.get("q", "").strip()
    device_type = request.GET.get("device_type", "")
    status = request.GET.get("status", "")
    devices = Device.objects.order_by("device_id")
    if query:
        devices = devices.filter(
            Q(device_name__icontains=query) | Q(device_id__icontains=query)
            | Q(ip_address__icontains=query) | Q(location__icontains=query)
        )
    if device_type not in Device.Type.values:
        device_type = ""
    if status not in Device.Status.values:
        status = ""
    if device_type:
        devices = devices.filter(device_type=device_type)
    if status:
        devices = devices.filter(status=status)
    return render(request, "devices/device_list.html", {
        "devices": devices, "q": query, "device_type": device_type, "status": status,
        "types": Device.Type.choices, "statuses": Device.Status.choices,
    })
