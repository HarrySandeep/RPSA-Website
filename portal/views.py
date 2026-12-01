from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone
from .cardpdf import build_cards_pdf
from .letterpdf import build_letter_pdf
from .forms import RegistrationForm, RejectForm
from django.core.paginator import Paginator
from django.db.models import Q
from .data import DISTRICTS
from .models import Application, Tehsil

is_approver = user_passes_test(lambda u: u.is_active and u.is_superuser, login_url='login')


def home(request):
    return render(request, 'portal/home.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('after_login')
    form = RegistrationForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Registration submitted. Please login to track your application.')
        return redirect('login')
    tehsils = {}
    for t in Tehsil.objects.order_by('name'):
        tehsils.setdefault(t.district, []).append([t.name, t.name_hi])
    return render(request, 'portal/register.html', {'form': form, 'tehsils': tehsils})


@login_required
def after_login(request):
    return redirect('approver_dashboard' if request.user.is_superuser else 'dashboard')


@login_required
def dashboard(request):
    if request.user.is_superuser:
        return redirect('approver_dashboard')
    app = get_object_or_404(Application, user=request.user)
    return render(request, 'portal/dashboard.html', {'app': app})


def _filtered_applications(request):
    """Applications matching ?status= ?district= ?q= (same filters as the dashboard list)."""
    status = request.GET.get('status', '')
    q = request.GET.get('q', '').strip()
    district = request.GET.get('district', '')
    apps = Application.objects.select_related('user')
    if status in dict(Application.STATUS_CHOICES):
        apps = apps.filter(status=status)
    else:
        status = ''
    if district in DISTRICTS:
        apps = apps.filter(district=district)
    else:
        district = ''
    if q:
        apps = apps.filter(Q(name_en__icontains=q) | Q(mobile__icontains=q) | Q(user__username__icontains=q)
                           | Q(designation_en__icontains=q))
    return apps, status, q, district


@is_approver
def approver_dashboard(request):
    apps, status, q, district = _filtered_applications(request)
    counts = {s: Application.objects.filter(status=s).count() for s, _ in Application.STATUS_CHOICES}
    page = Paginator(apps, 20).get_page(request.GET.get('page'))
    qs = '&'.join(f'{k}={v}' for k, v in (('status', status), ('q', q), ('district', district)) if v)
    return render(request, 'portal/approver_dashboard.html', {
        'page': page, 'counts': counts, 'status': status, 'q': q, 'district': district,
        'districts': DISTRICTS, 'qs': qs, 'total': Application.objects.count(), 'filtered': bool(qs)})


@is_approver
def export_excel(request):
    """Excel file with every applicant's record (or the current filter with ?status=&district=&q=).
    Passwords are NOT included: they are stored only as one-way hashes and cannot be read back."""
    from .exports import build_applications_xlsx
    apps, *_ = _filtered_applications(request)
    data = build_applications_xlsx(apps.order_by('created_at'))
    resp = HttpResponse(data, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = f'attachment; filename="RPSA_applications_{timezone.localdate():%Y-%m-%d}.xlsx"'
    return resp


@is_approver
def application_detail(request, pk):
    app = get_object_or_404(Application, pk=pk)
    return render(request, 'portal/application_detail.html', {'app': app, 'form': RejectForm()})


@is_approver
@require_POST
def approve(request, pk):
    app = get_object_or_404(Application, pk=pk)
    app.approve()
    messages.success(request, f'Approved. Card number {app.card_no_display} issued.')
    return redirect('application_detail', pk=pk)


@is_approver
@require_POST
def reject(request, pk):
    app = get_object_or_404(Application, pk=pk)
    form = RejectForm(request.POST)
    if app.status == Application.APPROVED:
        messages.error(request, 'An approved card cannot be rejected.')
    elif form.is_valid():
        app.reject(form.cleaned_data['reason'])
        messages.warning(request, 'Application rejected.')
    else:
        messages.error(request, 'A rejection reason is required.')
    return redirect('application_detail', pk=pk)


def _own_or_approver(request, pk):
    app = get_object_or_404(Application, pk=pk)
    if not (request.user.is_superuser or app.user_id == request.user.id):
        raise Http404  # never reveal other applicants' cards
    return app


@login_required
def card_preview(request, pk):
    """Inline PDF preview (watermarked unless approved)."""
    app = _own_or_approver(request, pk)
    pdf = build_cards_pdf([app], preview=app.status != Application.APPROVED)
    resp = HttpResponse(pdf, content_type='application/pdf')
    resp['Content-Disposition'] = 'inline; filename="preview.pdf"'
    return resp


@login_required
def card_download(request, pk):
    app = _own_or_approver(request, pk)
    if app.status != Application.APPROVED:
        raise Http404
    resp = HttpResponse(build_cards_pdf([app]), content_type='application/pdf')
    resp['Content-Disposition'] = f'attachment; filename="RPSA_ID_{app.card_no_display.replace("/", "-")}.pdf"'
    return resp


@is_approver
def all_cards_pdf(request):
    apps = list(Application.objects.filter(status=Application.APPROVED).order_by('card_number'))
    if not apps:
        messages.info(request, 'No approved cards yet.')
        return redirect('approver_dashboard')
    resp = HttpResponse(build_cards_pdf(apps), content_type='application/pdf')
    resp['Content-Disposition'] = 'attachment; filename="RPSA_all_approved_cards.pdf"'
    return resp


# ---------------- Niyukti Patra (appointment letter) module ----------------
@is_approver
def letters(request):
    """Approver tab: every approved applicant, with the letter status."""
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    apps = Application.objects.filter(status=Application.APPROVED).order_by('-card_number')
    if status == 'issued':
        apps = apps.filter(letter_issued_at__isnull=False)
    elif status == 'pending':
        apps = apps.filter(letter_issued_at__isnull=True)
    if q:
        apps = apps.filter(Q(name_en__icontains=q) | Q(mobile__icontains=q) | Q(district__icontains=q))
    total = Application.objects.filter(status=Application.APPROVED)
    counts = {'all': total.count(), 'issued': total.filter(letter_issued_at__isnull=False).count()}
    counts['pending'] = counts['all'] - counts['issued']
    page = Paginator(apps, 20).get_page(request.GET.get('page'))
    qs = '&'.join(f'{k}={v}' for k, v in (('status', status), ('q', q)) if v)
    return render(request, 'portal/letters.html', {'page': page, 'counts': counts, 'q': q, 'status': status, 'qs': qs})


def _approved_or_404(pk):
    app = get_object_or_404(Application, pk=pk)
    if app.status != Application.APPROVED:
        raise Http404
    return app


@is_approver
def letter_issue(request, pk):
    """Choose the police officer title (Police Adhikshak / Police Ayukt) and issue the letter."""
    app = _approved_or_404(pk)
    current = app.letter_police or app.default_police
    if request.method == 'POST':
        police = request.POST.get('police')
        if police not in dict(Application.POLICE_CHOICES):
            messages.error(request, 'Select the police officer title.')
        else:
            first = not app.letter_issued
            app.letter_police = police
            if first:
                app.letter_issued_at = timezone.now()
            app.save(update_fields=['letter_police', 'letter_issued_at'])
            messages.success(request, ('Niyukti Patra issued.' if first else 'Niyukti Patra updated.') + f' Ref: {app.letter_ref}')
            return redirect('letters')
    return render(request, 'portal/letter_issue.html', {
        'app': app, 'current': current, 'choices': Application.POLICE_CHOICES,
        'is_default_commissionerate': app.default_police == Application.POLICE_AYUKT})


@is_approver
def letter_preview(request, pk):
    """Inline PDF preview; ?police=AYUKT lets the approver see the other option before issuing."""
    app = _approved_or_404(pk)
    police = request.GET.get('police')
    if police not in dict(Application.POLICE_CHOICES):
        police = app.letter_police or app.default_police
    pdf = build_letter_pdf(app, police=police, preview=not app.letter_issued)
    resp = HttpResponse(pdf, content_type='application/pdf')
    resp['Content-Disposition'] = 'inline; filename="niyukti_patra_preview.pdf"'
    return resp


@login_required
def letter_download(request, pk):
    """Issued letter: the applicant (own letter only) or the Main Approver."""
    app = _approved_or_404(pk)
    if not (request.user.is_superuser or app.user_id == request.user.id) or not app.letter_issued:
        raise Http404
    resp = HttpResponse(build_letter_pdf(app), content_type='application/pdf')
    resp['Content-Disposition'] = f'attachment; filename="Niyukti_Patra_{app.card_no_display.replace("/", "-")}.pdf"'
    return resp
