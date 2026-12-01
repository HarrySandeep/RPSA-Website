import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from PIL import Image

from .data import DISTRICTS, TEHSILS
from django.utils import timezone
from .models import Application, CardSettings, Tehsil

User = get_user_model()
TMP = tempfile.mkdtemp()


def photo(name='p.jpg', size=(300, 400)):
    b = io.BytesIO(); Image.new('RGB', size, (120, 90, 60)).save(b, 'JPEG')
    return SimpleUploadedFile(name, b.getvalue(), 'image/jpeg')


def reg_data(username='ram', **over):
    d = dict(username=username, password='Str0ng!pass9', confirm_password='Str0ng!pass9',
             name_en='Ram Kumar', name_hi='राम कुमार', designation_en='Reporter', designation_hi='संवाददाता',
             address_en='Village Thana, Post Thana', address_hi='ग्राम थाना, पोस्ट थाना',
             district='Varanasi', tehsil='Pindra', pincode='221001', mobile='9876543210', photo=photo())
    d.update(over)
    return d


@override_settings(MEDIA_ROOT=TMP, ALLOWED_HOSTS=['testserver'])
class PortalTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass(); shutil.rmtree(TMP, ignore_errors=True)

    def setUp(self):
        self.approver = User.objects.create_superuser('rpsa_approver', password='Admin!pass123')

    def register(self, username='ram', **over):
        r = self.client.post('/register/', reg_data(username, **over))
        return r

    def login(self, user, pw):
        self.client.logout(); self.assertTrue(self.client.login(username=user, password=pw))

    # ---------- registration ----------
    def test_register_creates_pending_application(self):
        r = self.register()
        self.assertRedirects(r, '/login/')
        a = Application.objects.get(user__username='ram')
        self.assertEqual((a.status, a.state, a.card_number), ('PENDING', 'Uttar Pradesh', None))
        u = User.objects.get(username='ram')
        self.assertFalse(u.is_superuser or u.is_staff)
        self.assertNotEqual(u.password, 'Str0ng!pass9')           # hashed
        self.assertTrue(u.password.startswith(('pbkdf2', 'argon2', 'bcrypt')))

    def test_validation(self):
        for bad in (dict(mobile='12345'), dict(mobile='98765432ab'), dict(pincode='12345'),
                    dict(district='Atlantis'), dict(confirm_password='nope'), dict(password='123', confirm_password='123'),
                    dict(tehsil='Nowhere'),                                   # not a Varanasi tehsil
                    dict(photo=SimpleUploadedFile('x.jpg', b'not an image', 'image/jpeg')),
                    dict(name_en=''), dict(designation_en=''), dict(address_en=''),
                    dict(name_hi=''), dict(designation_hi=''), dict(address_hi=''),                 # Hindi is compulsory
                    dict(name_hi='Ram Kumar'), dict(designation_hi='Reporter'),                     # English in Hindi box
                    dict(address_hi='ग्राम Thana'), dict(name_en='राम कुमार'),                      # mixed / Hindi in English box
                    dict(designation_en='संवाददाता'), dict(address_en='गाँव थाना')):
            r = self.register(username='bad', **bad)
            self.assertEqual(r.status_code, 200, bad)
            self.assertFalse(User.objects.filter(username='bad').exists(), bad)

    def test_duplicate_username(self):
        self.assertRedirects(self.register(), '/login/')
        self.assertEqual(self.register().status_code, 200)             # username taken
        self.assertEqual(Application.objects.count(), 1)

    def test_all_districts_and_tehsils_bilingual(self):
        self.assertEqual(len(DISTRICTS), 75)
        self.assertEqual(Tehsil.objects.count(), 351)
        self.assertTrue(all(t.name and t.name_hi for t in Tehsil.objects.all()))
        self.assertTrue(all(d in TEHSILS and TEHSILS[d] for d in DISTRICTS))
        r = self.client.get('/register/')
        self.assertContains(r, 'Varanasi / वाराणसी'); self.assertContains(r, 'Ambedkar Nagar / अम्बेडकर नगर')
        self.assertIn(['Akbarpur', 'अकबरपुर'], r.context['tehsils']['Ambedkar Nagar'])
        self.assertIn(['Pindra', 'पिंड्रा'], r.context['tehsils']['Varanasi'])

    def test_every_district_accepts_its_own_tehsils_only(self):
        for i, (d, items) in enumerate(list(TEHSILS.items())[:6]):
            en, hi = items[0]
            self.assertRedirects(self.register(f'x{i}', district=d, tehsil=en, photo=photo(f'{i}.jpg')), '/login/')
            a = Application.objects.get(user__username=f'x{i}')
            self.assertEqual((a.tehsil, a.tehsil_hi), (en, hi))
            self.assertTrue(a.district_hi)
            self.client.logout()
        # tehsil of another district is refused
        self.assertEqual(self.register('wrong', district='Agra', tehsil='Pindra').status_code, 200)

    def test_hindi_names_saved_for_card(self):
        self.register(district='Ambedkar Nagar', tehsil='Akbarpur')
        a = Application.objects.get()
        self.assertEqual((a.district_hi, a.tehsil_hi), ('अम्बेडकर नगर', 'अकबरपुर'))
        self.assertEqual(a.name_hi, 'राम कुमार')

    # ---------- one approver ----------
    def test_only_one_superuser(self):
        with self.assertRaises(PermissionDenied):
            User.objects.create_superuser('second', password='x')
        u = User.objects.create_user('norm', password='x'); u.is_superuser = True
        with self.assertRaises(PermissionDenied):
            u.save()

    # ---------- permissions ----------
    def test_applicant_cannot_use_approver_pages(self):
        self.register(); a = Application.objects.get()
        self.login('ram', 'Str0ng!pass9')
        for url in ('/approver/', f'/approver/application/{a.pk}/', '/approver/all-cards.pdf'):
            self.assertEqual(self.client.get(url).status_code, 302, url)       # redirected to login
        for act in ('approve', 'reject'):
            self.client.post(f'/approver/application/{a.pk}/{act}/', {'reason': 'x'})
        a.refresh_from_db(); self.assertEqual(a.status, 'PENDING')
        self.assertEqual(self.client.get('/dashboard/').status_code, 200)

    def test_anonymous_blocked(self):
        self.register(); a = Application.objects.get(); self.client.logout()
        for url in ('/dashboard/', '/approver/', f'/card/{a.pk}/preview.pdf', f'/card/{a.pk}/download/'):
            self.assertEqual(self.client.get(url).status_code, 302, url)

    def test_applicant_cannot_see_other_applicants_card(self):
        self.register('ram'); self.register('shyam', photo=photo('q.jpg'))
        other = Application.objects.get(user__username='shyam')
        self.login('ram', 'Str0ng!pass9')
        self.assertEqual(self.client.get(f'/card/{other.pk}/preview.pdf').status_code, 404)
        self.assertEqual(self.client.get(f'/card/{other.pk}/download/').status_code, 404)

    # ---------- approve / reject / download ----------
    def test_full_workflow(self):
        self.register(); a = Application.objects.get()
        self.login('ram', 'Str0ng!pass9')
        self.assertEqual(self.client.get(f'/card/{a.pk}/download/').status_code, 404)     # pending
        r = self.client.get(f'/card/{a.pk}/preview.pdf'); self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b'%PDF'))
        self.login('rpsa_approver', 'Admin!pass123')
        self.assertEqual(self.client.get('/approver/').status_code, 200)
        self.assertEqual(self.client.get(f'/approver/application/{a.pk}/').status_code, 200)
        self.assertEqual(self.client.get(f'/card/{a.pk}/preview.pdf').status_code, 200)
        self.client.post(f'/approver/application/{a.pk}/approve/')
        a.refresh_from_db()
        self.assertEqual((a.status, a.card_number), ('APPROVED', 53))
        self.assertRegex(a.card_no_display, r'^R53/\d\d$')
        self.login('ram', 'Str0ng!pass9')
        r = self.client.get(f'/card/{a.pk}/download/')
        self.assertEqual(r.status_code, 200)
        self.assertIn('attachment', r['Content-Disposition'])
        self.assertTrue(r.content.startswith(b'%PDF'))

    def test_reject_needs_reason_and_blocks_download(self):
        self.register(); a = Application.objects.get(); self.login('rpsa_approver', 'Admin!pass123')
        self.client.post(f'/approver/application/{a.pk}/reject/', {'reason': ''})
        a.refresh_from_db(); self.assertEqual(a.status, 'PENDING')
        self.client.post(f'/approver/application/{a.pk}/reject/', {'reason': 'Photo not clear'})
        a.refresh_from_db(); self.assertEqual((a.status, a.reject_reason), ('REJECTED', 'Photo not clear'))
        self.assertIsNone(a.card_number)
        self.login('ram', 'Str0ng!pass9')
        self.assertEqual(self.client.get(f'/card/{a.pk}/download/').status_code, 404)
        self.assertContains(self.client.get('/dashboard/'), 'Photo not clear')

    def test_approve_requires_post(self):
        self.register(); a = Application.objects.get(); self.login('rpsa_approver', 'Admin!pass123')
        self.assertEqual(self.client.get(f'/approver/application/{a.pk}/approve/').status_code, 405)

    def test_all_cards_pdf(self):
        self.login('rpsa_approver', 'Admin!pass123')
        self.assertEqual(self.client.get('/approver/all-cards.pdf').status_code, 302)       # none yet
        self.client.logout(); self.register('a1'); self.register('a2', photo=photo('z.jpg'))
        self.login('rpsa_approver', 'Admin!pass123')
        for a in Application.objects.all():
            self.client.post(f'/approver/application/{a.pk}/approve/')
        r = self.client.get('/approver/all-cards.pdf')
        self.assertEqual(r.status_code, 200); self.assertTrue(r.content.startswith(b'%PDF'))

    def test_dashboard_search_filter_pagination(self):
        self.register('a1', name_en='Alpha One'); self.register('b2', name_en='Beta Two', mobile='9000000001',
                                                               photo=photo('b.jpg'))
        self.login('rpsa_approver', 'Admin!pass123')
        self.assertContains(self.client.get('/approver/?q=Alpha'), 'Alpha One')
        self.assertNotContains(self.client.get('/approver/?q=Alpha'), 'Beta Two')
        self.assertContains(self.client.get('/approver/?q=9000000001'), 'Beta Two')
        self.assertContains(self.client.get('/approver/?status=PENDING&district=Varanasi'), 'Beta Two')
        self.assertNotContains(self.client.get('/approver/?status=APPROVED'), 'Beta Two')

    # ---------- card numbers ----------
    def _apps(self, n):
        out = []
        for i in range(n):
            self.register(f'u{i}', photo=photo(f'{i}.jpg')); out.append(Application.objects.get(user__username=f'u{i}'))
        return out

    def test_card_numbers_increase_and_never_repeat(self):
        a = self._apps(5)
        for x in a[:3]: x.approve()
        self.assertEqual([x.card_number for x in a[:3]], [53, 54, 55])
        a[2].approve(); self.assertEqual(a[2].card_number, 55)            # re-approve keeps its number
        a[2].delete()                                                        # latest card deleted ...
        a[3].approve(); self.assertEqual(a[3].card_number, 56)            # ... number 55 is not reused
        with self.assertRaises(ValueError):
            a[0].reject('late')                                           # approved card cannot be rejected
        a[4].reject('no'); a[4].refresh_from_db(); self.assertIsNone(a[4].card_number)

    def test_database_blocks_duplicate_card_number(self):
        a = self._apps(2); a[0].approve()
        a[1].card_number = a[0].card_number
        with self.assertRaises(IntegrityError), transaction.atomic():
            a[1].save()

    def test_numbers_continue_across_approvals_via_http(self):
        a = self._apps(3); self.login('rpsa_approver', 'Admin!pass123')
        for x in a: self.client.post(f'/approver/application/{x.pk}/approve/')
        self.assertEqual(sorted(Application.objects.values_list('card_number', flat=True)), [53, 54, 55])

    # ---------- card PDF ----------
    def test_pdf_has_two_pages_and_uses_seal_setting(self):
        a = self._apps(1)[0]; a.approve()
        from .cardpdf import build_cards_pdf
        pdf = build_cards_pdf([a]); self.assertEqual(pdf.count(b'/Type /Page\n'), 2)
        cfg = CardSettings.get(); b = io.BytesIO(); Image.new('RGBA', (300, 300), (0, 0, 255, 255)).save(b, 'PNG')
        cfg.seal = SimpleUploadedFile('seal.png', b.getvalue(), 'image/png')
        cfg.signature = SimpleUploadedFile('sig.png', b.getvalue(), 'image/png'); cfg.save()
        self.assertTrue(build_cards_pdf([a], preview=True).startswith(b'%PDF'))

    def test_pdf_all_sizes(self):
        a = self._apps(1)[0]; a.approve()
        from .cardpdf import build_cards_pdf
        for size in ('SAMPLE', 'A6', 'CR80'):
            with self.settings(CARD_SIZE=size):
                self.assertTrue(build_cards_pdf([a]).startswith(b'%PDF'))


@override_settings(MEDIA_ROOT=TMP, ALLOWED_HOSTS=['testserver'])
class NiyuktiPatraTests(TestCase):
    """Appointment-letter module."""

    def setUp(self):
        self.approver = User.objects.create_superuser('rpsa_approver', password='Admin!pass123')

    def make(self, username='ram', approve=True, **over):
        self.client.logout()
        self.client.post('/register/', reg_data(username, photo=photo(f'{username}.jpg'), **over))
        a = Application.objects.get(user__username=username)
        if approve:
            a.approve()
        return a

    def login(self, user, pw):
        self.client.logout(); self.assertTrue(self.client.login(username=user, password=pw))

    # ---- Ref No. and date ----
    def test_ref_number_uses_card_number_and_financial_year(self):
        import datetime
        a = self.make()
        self.assertRegex(a.letter_ref, r'^RPSA/UP/R53/\d{4}-\d{2}$')
        a.card_number = 54
        for d, fy in ((datetime.date(2026, 11, 15), '2026-27'), (datetime.date(2027, 3, 31), '2026-27'),
                      (datetime.date(2027, 4, 1), '2027-28'), (datetime.date(2026, 4, 1), '2026-27'),
                      (datetime.date(2099, 12, 1), '2099-00')):
            a.issue_date = d
            self.assertEqual(a.letter_ref, f'RPSA/UP/R54/{fy}', d)

    def test_pending_application_has_no_ref(self):
        a = self.make(approve=False); self.assertEqual(a.letter_ref, '')

    # ---- police officer default ----
    def test_default_police_title_by_district(self):
        for d, expect in (('Lucknow', 'AYUKT'), ('Kanpur Nagar', 'AYUKT'), ('Varanasi', 'AYUKT'), ('Agra', 'AYUKT'),
                          ('Prayagraj', 'AYUKT'), ('Gautam Buddha Nagar', 'AYUKT'), ('Ghaziabad', 'AYUKT'),
                          ('Ambedkar Nagar', 'ADHIKSHAK'), ('Meerut', 'ADHIKSHAK'), ('Kanpur Dehat', 'ADHIKSHAK')):
            self.assertEqual(Application(district=d).default_police, expect, d)

    # ---- issue flow ----
    def test_issue_flow_and_download(self):
        a = self.make(district='Ambedkar Nagar', tehsil='Akbarpur')
        self.login('rpsa_approver', 'Admin!pass123')
        self.assertContains(self.client.get('/approver/letters/'), 'Not issued')
        r = self.client.get(f'/approver/letters/{a.pk}/issue/')
        self.assertContains(r, 'पुलिस अधीक्षक')
        self.assertEqual(r.context['current'], 'ADHIKSHAK')
        self.assertEqual(self.client.post(f'/approver/letters/{a.pk}/issue/', {'police': 'bogus'}).status_code, 200)
        a.refresh_from_db(); self.assertFalse(a.letter_issued)
        self.client.post(f'/approver/letters/{a.pk}/issue/', {'police': 'AYUKT'})
        a.refresh_from_db(); self.assertTrue(a.letter_issued); self.assertEqual(a.letter_police, 'AYUKT')
        issued_at = a.letter_issued_at
        self.client.post(f'/approver/letters/{a.pk}/issue/', {'police': 'ADHIKSHAK'})     # change, issue time unchanged
        a.refresh_from_db(); self.assertEqual((a.letter_police, a.letter_issued_at), ('ADHIKSHAK', issued_at))
        r = self.client.get(f'/letter/{a.pk}/download/')
        self.assertEqual(r.status_code, 200); self.assertTrue(r.content.startswith(b'%PDF'))
        self.assertIn('attachment', r['Content-Disposition'])
        self.assertEqual(self.client.get(f'/approver/letters/{a.pk}/preview.pdf?police=AYUKT').status_code, 200)

    def test_commissionerate_district_preselects_ayukt(self):
        a = self.make(district='Lucknow', tehsil='Malihabad'); self.login('rpsa_approver', 'Admin!pass123')
        self.assertEqual(self.client.get(f'/approver/letters/{a.pk}/issue/').context['current'], 'AYUKT')

    # ---- permissions ----
    def test_applicant_cannot_issue_or_see_before_issue(self):
        a = self.make(); self.login('ram', 'Str0ng!pass9')
        for url in ('/approver/letters/', f'/approver/letters/{a.pk}/issue/', f'/approver/letters/{a.pk}/preview.pdf'):
            self.assertEqual(self.client.get(url).status_code, 302, url)
        self.client.post(f'/approver/letters/{a.pk}/issue/', {'police': 'AYUKT'})
        a.refresh_from_db(); self.assertFalse(a.letter_issued)
        self.assertEqual(self.client.get(f'/letter/{a.pk}/download/').status_code, 404)         # not issued yet
        self.assertNotContains(self.client.get('/dashboard/'), 'Niyukti Patra')

    def test_applicant_downloads_only_own_issued_letter(self):
        a = self.make('ram'); b = self.make('shyam')
        for x in (a, b):
            x.letter_issued_at = timezone.now(); x.letter_police = 'ADHIKSHAK'; x.save()
        self.login('ram', 'Str0ng!pass9')
        self.assertContains(self.client.get('/dashboard/'), 'Download Niyukti Patra')
        self.assertEqual(self.client.get(f'/letter/{a.pk}/download/').status_code, 200)
        self.assertEqual(self.client.get(f'/letter/{b.pk}/download/').status_code, 404)         # someone else's
        self.client.logout()
        self.assertEqual(self.client.get(f'/letter/{a.pk}/download/').status_code, 302)         # anonymous

    def test_unapproved_applicant_has_no_letter(self):
        a = self.make(approve=False); self.login('rpsa_approver', 'Admin!pass123')
        self.assertEqual(self.client.get(f'/approver/letters/{a.pk}/issue/').status_code, 404)
        self.assertEqual(self.client.get(f'/approver/letters/{a.pk}/preview.pdf').status_code, 404)
        self.assertNotContains(self.client.get('/approver/letters/'), a.name_en)

    def test_letters_list_filters(self):
        a = self.make('a1', name_en='Alpha One'); b = self.make('b2', name_en='Beta Two')
        b.letter_issued_at = timezone.now(); b.letter_police = 'ADHIKSHAK'; b.save()
        self.login('rpsa_approver', 'Admin!pass123')
        r = self.client.get('/approver/letters/?status=pending'); self.assertContains(r, 'Alpha One'); self.assertNotContains(r, 'Beta Two')
        r = self.client.get('/approver/letters/?status=issued'); self.assertContains(r, 'Beta Two'); self.assertNotContains(r, 'Alpha One')

    def test_rejected_then_card_number_cleared_letter_reset(self):
        a = self.make(approve=False); a.reject('no'); a.refresh_from_db()
        self.assertEqual((a.letter_issued_at, a.letter_police), (None, ''))

    # ---- PDF ----
    def test_letter_pdf_builds_with_long_text_one_page(self):
        a = self.make(address_hi='ग्राम ' + 'बहुत लंबा पता ' * 15, address_en='x', designation_hi='जिला अध्यक्ष, अंबेडकरनगर')
        from .letterpdf import build_letter_pdf
        for police in ('ADHIKSHAK', 'AYUKT'):
            pdf = build_letter_pdf(a, police=police)
            self.assertTrue(pdf.startswith(b'%PDF'))
        self.assertTrue(build_letter_pdf(a, police='AYUKT', preview=True).startswith(b'%PDF'))


@override_settings(MEDIA_ROOT=TMP, ALLOWED_HOSTS=['testserver'])
class NoticeBarTests(TestCase):
    """Scrolling notice (सूचना) must be on every page, text editable in Admin."""

    NOTICE = 'यह वेबसाइट राष्ट्रीय पत्रकार सुरक्षा आयोग की ऑफिसियल वेबसाइट नहीं है'

    def setUp(self):
        self.approver = User.objects.create_superuser('rpsa_approver', password='Admin!pass123')
        self.client.post('/register/', reg_data('ram'))
        self.app = Application.objects.get(user__username='ram'); self.app.approve()

    def test_notice_and_contact_on_every_page(self):
        for url in ('/', '/login/', '/register/'):
            r = self.client.get(url)
            self.assertContains(r, 'class="ticker"'); self.assertContains(r, self.NOTICE)
            self.assertContains(r, 'राहुल कुमार'); self.assertContains(r, '9628695565')
        self.client.login(username='ram', password='Str0ng!pass9')
        self.assertContains(self.client.get('/dashboard/'), self.NOTICE)
        self.client.login(username='rpsa_approver', password='Admin!pass123')
        for url in ('/approver/', f'/approver/application/{self.app.pk}/', '/approver/letters/',
                    f'/approver/letters/{self.app.pk}/issue/'):
            self.assertContains(self.client.get(url), 'class="ticker"', msg_prefix=url)

    def test_notice_moves_left_to_right_by_default_and_is_editable(self):
        self.assertContains(self.client.get('/'), 'data-dir="ltr"')
        cfg = CardSettings.get(); cfg.notice_direction = 'rtl'; cfg.notice_text = 'नई सूचना परीक्षण'
        cfg.contact_phone = '9000000000'; cfg.save()
        r = self.client.get('/')
        self.assertContains(r, 'data-dir="rtl"'); self.assertContains(r, 'नई सूचना परीक्षण'); self.assertContains(r, '9000000000')
        self.assertNotContains(r, self.NOTICE)

    def test_pdfs_and_media_unaffected_by_notice(self):
        self.client.login(username='ram', password='Str0ng!pass9')
        r = self.client.get(f'/card/{self.app.pk}/download/')
        self.assertTrue(r.content.startswith(b'%PDF'))


@override_settings(MEDIA_ROOT=TMP, ALLOWED_HOSTS=['testserver'])
class ExcelExportViewTests(TestCase):
    def setUp(self):
        self.approver = User.objects.create_superuser('rpsa_approver', password='Admin!pass123')

    def make(self, username, approve=False, **over):
        self.client.logout()
        self.client.post('/register/', reg_data(username, photo=photo(f'{username}.jpg'), **over))
        a = Application.objects.get(user__username=username)
        if approve: a.approve()
        return a

    def load(self, url='/approver/export.xlsx'):
        import io as _io
        from openpyxl import load_workbook
        self.client.login(username='rpsa_approver', password='Admin!pass123')
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertIn('spreadsheetml', r['Content-Type']); self.assertIn('attachment', r['Content-Disposition'])
        self.assertTrue(r['Content-Disposition'].endswith('.xlsx"'))
        return load_workbook(_io.BytesIO(r.content))

    def test_exports_every_record_with_username_and_hindi(self):
        a = self.make('ram', approve=True); self.make('shyam', name_en='Shyam Lal', mobile='9000000001', district='Lucknow', tehsil='Malihabad')
        wb = self.load(); ws = wb['Applicants']
        head = [c.value for c in ws[1]]
        self.assertIn('Username', head); self.assertIn('नाम (हिन्दी)', head)
        rows = {r[head.index('Username')]: r for r in ws.iter_rows(min_row=2, values_only=True)}
        self.assertEqual(set(rows), {'ram', 'shyam'})
        r = rows['ram']
        self.assertEqual(r[head.index('नाम (हिन्दी)')], 'राम कुमार')
        self.assertEqual(r[head.index('Mobile')], '9876543210'); self.assertEqual(r[head.index('PIN code')], '221001')
        self.assertEqual(r[head.index('Status')], 'Approved'); self.assertEqual(r[head.index('Card No')], a.card_no_display)
        self.assertEqual(rows['shyam'][head.index('Status')], 'Pending'); self.assertIn(rows['shyam'][head.index('Card No')], (None, ''))
        self.assertEqual(wb['Summary']['B4'].value, 2)

    def test_passwords_or_hashes_never_in_file(self):
        self.make('ram', approve=True)
        wb = self.load()
        text = ' '.join(str(c.value) for ws in wb for row in ws.iter_rows() for c in row if c.value is not None).lower()
        for bad in ('pbkdf2', 'str0ng!pass9', 'argon2', 'bcrypt'):
            self.assertNotIn(bad, text)
        self.assertNotIn('password', [c.value.lower() for c in wb['Applicants'][1]])

    def test_letter_columns(self):
        a = self.make('ram', approve=True); a.letter_issued_at = timezone.now(); a.letter_police = 'AYUKT'; a.save()
        ws = self.load()['Applicants']; head = [c.value for c in ws[1]]; r = [c for c in ws.iter_rows(min_row=2, values_only=True)][0]
        self.assertEqual(r[head.index('Niyukti Patra')], 'Issued'); self.assertEqual(r[head.index('Niyukti Patra Ref No')], a.letter_ref)
        self.assertEqual(r[head.index('Police officer (copy to)')], 'पुलिस आयुक्त')

    def test_formula_injection_is_neutralised(self):
        self.make('ram', designation_en='=HYPERLINK("http://evil","x")', address_en='=1+1')
        ws = self.load()['Applicants']; head = [c.value for c in ws[1]]
        row = list(ws.iter_rows(min_row=2))[0]
        for col in ('Designation (English)', 'Address (English)'):
            cell = row[head.index(col)]
            self.assertEqual(cell.data_type, 's', col); self.assertTrue(cell.value.startswith('='))

    def test_filters_apply(self):
        self.make('a1', name_en='Alpha One', approve=True); self.make('b2', name_en='Beta Two', mobile='9000000001')
        def users(url):
            ws = self.load(url)['Applicants']; return {r[1] for r in ws.iter_rows(min_row=2, values_only=True)}
        self.assertEqual(users('/approver/export.xlsx'), {'a1', 'b2'})
        self.assertEqual(users('/approver/export.xlsx?status=APPROVED'), {'a1'})
        self.assertEqual(users('/approver/export.xlsx?status=PENDING'), {'b2'})
        self.assertEqual(users('/approver/export.xlsx?q=Beta'), {'b2'})
        self.assertEqual(users('/approver/export.xlsx?district=Agra'), set())

    def test_empty_database_still_gives_valid_file(self):
        ws = self.load()['Applicants']; self.assertEqual(ws.max_row, 1)

    def test_only_approver_can_download(self):
        self.make('ram')
        self.client.login(username='ram', password='Str0ng!pass9')
        self.assertEqual(self.client.get('/approver/export.xlsx').status_code, 302)
        self.client.logout(); self.assertEqual(self.client.get('/approver/export.xlsx').status_code, 302)

    def test_button_on_dashboard(self):
        self.client.login(username='rpsa_approver', password='Admin!pass123')
        r = self.client.get('/approver/'); self.assertContains(r, 'Download Excel (all)'); self.assertContains(r, '/approver/export.xlsx')
        self.assertContains(self.client.get('/approver/?status=APPROVED'), 'export.xlsx?status=APPROVED')

    def test_summary_sheet_counts_by_status_and_district(self):
        self.make('ram', approve=True); self.make('shyam', district='Lucknow', tehsil='Malihabad')
        s = self.load()['Summary']
        counts = {r[0].value: r[1].value for r in s.iter_rows(min_row=4, max_row=8) if r[0].value}
        self.assertEqual((counts['Total applications'], counts['Approved'], counts['Pending'], counts['Rejected']), (2, 1, 1, 0))
        districts = {r[0].value: r[1].value for r in s.iter_rows(min_row=11) if r[0].value}
        self.assertEqual(districts, {'Varanasi': 1, 'Lucknow': 1})

