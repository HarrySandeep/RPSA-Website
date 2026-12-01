from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.db.models import F, Max
from .validators import english_only, hindi_only
from django.utils import timezone


class CardSettings(models.Model):
    """Single row: seal, signature and fixed texts printed on every approved card.
    Edit from Django Admin -> Card settings."""
    seal = models.ImageField(upload_to='card_assets/', blank=True,
                             help_text="Muhar / seal image (PNG with transparent background works best, ~600x600 px)")
    signature = models.ImageField(upload_to='card_assets/', blank=True,
                                  help_text="Signature image of the authorised signatory (transparent PNG)")
    signatory_hi = models.CharField(max_length=80, default='प्रदेश अध्यक्ष')
    signatory_en = models.CharField(max_length=80, default='Sign.& Seal of State President')
    last_card_number = models.PositiveIntegerField(default=0, editable=False,
                                                   help_text='Last card number issued (never goes back)')
    # ---- Website notice (scrolling bar on every page) and contact ----
    NOTICE_LTR, NOTICE_RTL = 'ltr', 'rtl'
    notice_text = models.TextField('Scrolling notice (सूचना)', default=(
        'सूचना :- यह वेबसाइट राष्ट्रीय पत्रकार सुरक्षा आयोग की ऑफिसियल वेबसाइट नहीं है। यह वेबसाइट व्यक्तिगत व संयुक्त रूप से '
        'उत्तर प्रदेश, प्रदेश अध्यक्ष व उत्तर प्रदेश, सचिव, नियुक्ति की वेबसाइट है, जिसका उपयोग केवल पहचान पत्र व नियुक्ति पत्र '
        'बनाने के लिए किया जा सकता है। अधिक जानकारी के लिए प्रदेश सचिव, नियुक्ति श्री राहुल कुमार से संपर्क करें - 9628695565'))
    notice_direction = models.CharField('Notice moves', max_length=3, default='ltr',
                                        choices=[('ltr', 'Left to right'), ('rtl', 'Right to left (usual news ticker)')])
    contact_name = models.CharField(max_length=120, default='प्रदेश सचिव, नियुक्ति – श्री राहुल कुमार')
    contact_phone = models.CharField(max_length=20, default='9628695565')
    # ---- Niyukti Patra (appointment letter) ----
    letter_sign = models.ImageField(upload_to='card_assets/', blank=True,
                                    help_text="Niyukti patra: signature + muhar image of the State President (transparent PNG, high resolution)")
    letter_signatory_name = models.CharField(max_length=100, default='अरविंद कुमार श्रीवास्तव')
    letter_signatory_title = models.CharField(max_length=100, default='प्रदेश अध्यक्ष')
    letter_signatory_org = models.CharField(max_length=150, default='राष्ट्रीय पत्रकार सुरक्षा आयोग, उत्तर प्रदेश')
    letter_signatory_phone = models.CharField(max_length=40, default='6386104606')
    letter_up_office = models.TextField('Letterhead: UP office', default=(
        'UP Office: - Srivastava House No 442/AM/209 Prithvipuram Colony, Landmark- Gate no 3 front '
        'Chinmay Resort Ahimamau Sultanpur Road Lucknow, Pin code: 226002'))
    letter_mob = models.CharField('Letterhead: mobile', max_length=80, default='9919585350, 6386104606')
    letter_email = models.CharField('Letterhead: email', max_length=80, default='ajay.sgmt@gmail.com')
    reg_no = models.CharField("Registration no.", max_length=60, default='Reg- 14/25/ZHET')
    validity_text = models.CharField(max_length=120, default='VALID FOR 02 YEARS FROM THE DATE OF ISSUE')
    regd_office = models.TextField(default='Regd. Office- Subhash Nagar, Munger (Bihar) - 811201')
    head_contact = models.TextField(default='Email ID: rpsa1767@gmail.com\nMob: 9431454799')
    corporate_office = models.TextField(
        default='Corporate Office: - D-125, 3rd Floor, Mahavir Enclave, New Delhi – 110045')
    up_office = models.TextField(
        default='UP Office: - Srivastava House No 442/AM/209 Prithvipuram Colony, Landmark- Gate no 3 '
                'front Chinmay Resort Ahimamau Sultanpur Road Lucknow, Pin code: 226002\n'
                'Email ID: ajay.sgmt@gmail.com\nMob: 9919585350, 6386104606')

    class Meta:
        verbose_name = verbose_name_plural = 'Card settings'

    def __str__(self):
        return 'Card settings'

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def save(self, *a, **k):
        self.pk = 1
        super().save(*a, **k)


def photo_path(instance, filename):
    import os, uuid
    ext = os.path.splitext(filename)[1].lower()
    return f'photos/{uuid.uuid4().hex}{ext if ext in (".jpg", ".jpeg", ".png") else ".jpg"}'


mobile_validator = RegexValidator(r'^\d{10}$', 'Mobile number must be exactly 10 digits.')
pin_validator = RegexValidator(r'^\d{6}$', 'PIN code must be exactly 6 digits.')


class Application(models.Model):
    PENDING, APPROVED, REJECTED = 'PENDING', 'APPROVED', 'REJECTED'
    STATUS_CHOICES = [(PENDING, 'Pending'), (APPROVED, 'Approved'), (REJECTED, 'Rejected')]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='application')
    name_en = models.CharField('Name (English)', max_length=100, validators=[english_only])
    name_hi = models.CharField('नाम (हिन्दी)', max_length=100, validators=[hindi_only])
    designation_en = models.CharField('Designation (English)', max_length=120, validators=[english_only])
    designation_hi = models.CharField('पद (हिन्दी)', max_length=120, validators=[hindi_only])
    address_en = models.TextField('Address (English)', max_length=300, validators=[english_only])
    address_hi = models.TextField('पता (हिन्दी)', max_length=300, validators=[hindi_only])
    state = models.CharField(max_length=40, default='Uttar Pradesh')
    district = models.CharField(max_length=60)
    district_hi = models.CharField(max_length=60, blank=True)
    tehsil = models.CharField(max_length=80)
    tehsil_hi = models.CharField(max_length=80, blank=True)
    pincode = models.CharField('PIN code', max_length=6, validators=[pin_validator])
    mobile = models.CharField('Mobile number', max_length=10, validators=[mobile_validator])
    photo = models.ImageField(upload_to=photo_path)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    reject_reason = models.TextField(blank=True)
    card_number = models.PositiveIntegerField(null=True, blank=True, unique=True)
    card_year = models.PositiveSmallIntegerField(null=True, blank=True)
    issue_date = models.DateField(null=True, blank=True)
    # appointment letter (niyukti patra): issued by the Main Approver when it is to be given
    POLICE_ADHIKSHAK, POLICE_AYUKT = 'ADHIKSHAK', 'AYUKT'
    POLICE_CHOICES = [(POLICE_ADHIKSHAK, 'पुलिस अधीक्षक'), (POLICE_AYUKT, 'पुलिस आयुक्त')]
    letter_issued_at = models.DateTimeField(null=True, blank=True)
    letter_police = models.CharField(max_length=10, blank=True, choices=POLICE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name_en} ({self.status})'

    @property
    def card_no_display(self):
        if self.card_number:
            return f'{settings.CARD_PREFIX}{self.card_number}/{str(self.card_year)[-2:]}'
        return 'PENDING'

    @property
    def letter_issued(self):
        return bool(self.letter_issued_at)

    @property
    def default_police(self):
        from .data import COMMISSIONERATE_DISTRICTS
        return self.POLICE_AYUKT if self.district in COMMISSIONERATE_DISTRICTS else self.POLICE_ADHIKSHAK

    @property
    def letter_ref(self):
        """RPSA/UP/R54/2026-27 : R54 = card number, 2026-27 = financial year (Apr-Mar) of the issue date."""
        if not (self.card_number and self.issue_date):
            return ''
        y = self.issue_date.year if self.issue_date.month >= 4 else self.issue_date.year - 1
        return f'RPSA/UP/{settings.CARD_PREFIX}{self.card_number}/{y}-{(y + 1) % 100:02d}'

    @transaction.atomic
    def approve(self):
        """Give the next card number. Numbers only go up: a counter stored in CardSettings is
        increased inside the database (atomic), and card_number is also UNIQUE in the table,
        so a duplicate number can never be saved."""
        if self.status == self.APPROVED and self.card_number:
            return
        CardSettings.get()
        floor = max(settings.CARD_START_NUMBER - 1,
                    Application.objects.aggregate(m=Max('card_number'))['m'] or 0)
        CardSettings.objects.filter(pk=1, last_card_number__lt=floor).update(last_card_number=floor)
        CardSettings.objects.filter(pk=1).update(last_card_number=F('last_card_number') + 1)
        nxt = CardSettings.objects.get(pk=1).last_card_number
        today = timezone.localdate()
        self.card_number, self.card_year, self.issue_date = nxt, today.year, today
        self.status, self.reject_reason, self.decided_at = self.APPROVED, '', timezone.now()
        self.save()

    def reject(self, reason):
        if self.status == self.APPROVED:
            raise ValueError('An approved card cannot be rejected (its number is already issued).')
        self.status, self.reject_reason, self.decided_at = self.REJECTED, reason, timezone.now()
        self.card_number = self.card_year = self.issue_date = None
        self.letter_issued_at, self.letter_police = None, ''
        self.save()


class Tehsil(models.Model):
    """Tehsil list per district. Editable in Django Admin -> Tehsils (add / remove any time)."""
    district = models.CharField(max_length=60, db_index=True)
    name = models.CharField('Tehsil (English)', max_length=80)
    name_hi = models.CharField('तहसील (हिन्दी)', max_length=80, blank=True)

    class Meta:
        ordering = ['district', 'name']
        unique_together = [('district', 'name')]

    def __str__(self):
        return f'{self.name} / {self.name_hi} ({self.district})'
