from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from .forms import ClientForm
from .models import Client
from .workflow import act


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
    search = request.GET.get('q', '').strip()
    if search:
        rows = rows.filter(Q(name__icontains=search) | Q(email__icontains=search) | Q(id__icontains=search.replace('-', '')))
    if request.GET.get('status'):
        rows = rows.filter(status=request.GET['status'])
    if request.GET.get('risk'):
        rows = rows.filter(risk=request.GET['risk'])
    pages = Paginator(rows, 20)
    page = pages.get_page(request.GET.get('page'))
    return render(request, 'clients/list.html', {'page_obj': page, 'search': search, 'statuses': ['Pending', 'Documents Required', 'Under Review', 'Approved', 'Rejected'], 'risks': ['Low', 'Medium', 'High']})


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


@staff_required
@require_http_methods(['GET', 'POST'])
def compliance(request, pk):
    row = get_object_or_404(Client, pk=pk)
    error = ''
    if request.method == 'POST':
        try:
            act(pk, request.user, request.POST.get('action'), request.POST, request.POST.get('requirement'))
        except ValidationError as exc:
            error = ' '.join(exc.messages)
        else:
            messages.success(request, 'Workflow updated.')
            return redirect('compliance', pk=pk)
        row.refresh_from_db()
    return render(request, 'clients/compliance.html', {'client_record': row, 'error': error}, status=400 if error else 200)


@staff_required
@require_http_methods(['GET'])
def dashboard(request):
    counts = dict(Client.objects.values_list('status').annotate(total=Count('id')))
    statuses = ['Pending', 'Documents Required', 'Under Review', 'Approved', 'Rejected']
    return render(request, 'clients/dashboard.html', {'counts': [(s, counts.get(s, 0)) for s in statuses], 'total': Client.objects.count()})
