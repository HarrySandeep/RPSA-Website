import os
from datetime import date
from types import SimpleNamespace

from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = 'Makes card_test.pdf with sample data so you can check Hindi text/fonts on THIS computer.'

    def handle(self, *a, **o):
        from portal import cardpdf
        logo = cardpdf.LOGO
        app = SimpleNamespace(
            name_en='Test Name', name_hi='परीक्षण नाम', designation_en='District President',
            designation_hi='जिला अध्यक्ष', address_en='Test Village, Post Test', address_hi='ग्राम परीक्षण, पोस्ट परीक्षण',
            state='Uttar Pradesh', district='Varanasi', district_hi='वाराणसी', tehsil='Pindra', tehsil_hi='पिंड्रा',
            pincode='221001', mobile='9876543210', card_no_display='R00/26', issue_date=date.today(),
            photo=SimpleNamespace(path=logo))
        pdf = cardpdf.build_cards_pdf([app])
        out = os.path.join(settings.BASE_DIR, 'card_test.pdf')
        open(out, 'wb').write(pdf)
        self.stdout.write(self.style.SUCCESS(f'Created {out} - open it: Hindi title, "नाम:-", "प्रदेश अध्यक्ष" must be visible.'))
