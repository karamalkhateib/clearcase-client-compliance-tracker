from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from .forms import ClientForm
from .models import Client


def staff_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_active or not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


@staff_required
@require_http_methods(['GET'])
def client_list(request):
    page = Paginator(Client.objects.all(), 20).get_page(request.GET.get('page'))
    return render(request, 'clients/list.html', {'page_obj': page})


@staff_required
@require_http_methods(['GET'])
def client_detail(request, pk):
    return render(request, 'clients/detail.html', {'client_record': get_object_or_404(Client, pk=pk)})


@staff_required
@require_http_methods(['GET', 'POST'])
def client_create(request):
    form = ClientForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        record = form.save()
        messages.success(request, 'Client record created.')
        return redirect('client_detail', pk=record.pk)
    return render(request, 'clients/form.html', {'form': form, 'editing': False})


@staff_required
@require_http_methods(['GET', 'POST'])
def client_edit(request, pk):
    record = get_object_or_404(Client, pk=pk)
    form = ClientForm(request.POST if request.method == 'POST' else None, instance=record)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Client details updated.')
        return redirect('client_detail', pk=record.pk)
    return render(request, 'clients/form.html', {'form': form, 'editing': True, 'client_record': record})
