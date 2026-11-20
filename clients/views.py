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
    rows = Client.objects.all()
    pages = Paginator(rows, 20)
    page = pages.get_page(request.GET.get('page'))
    return render(request, 'clients/list.html', {'page_obj': page})


@staff_required
@require_http_methods(['GET'])
def client_detail(request, pk):
    row = get_object_or_404(Client, pk=pk)
    return render(request, 'clients/detail.html', {'client_record': row})


@staff_required
@require_http_methods(['GET', 'POST'])
def client_create(request):
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            row = form.save()
            messages.success(request, 'Client record created.')
            return redirect('client_detail', pk=row.pk)
    else:
        form = ClientForm()
    return render(request, 'clients/form.html', {'form': form, 'editing': False})


@staff_required
@require_http_methods(['GET', 'POST'])
def client_edit(request, pk):
    row = get_object_or_404(Client, pk=pk)
    if request.method == 'POST':
        form = ClientForm(request.POST, instance=row)
        if form.is_valid():
            form.save()
            messages.success(request, 'Client details updated.')
            return redirect('client_detail', pk=row.pk)
    else:
        form = ClientForm(instance=row)
    return render(request, 'clients/form.html', {'form': form, 'editing': True, 'client_record': row})
