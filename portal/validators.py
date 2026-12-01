import re
from django.core.exceptions import ValidationError

DEVANAGARI = re.compile(r'[\u0900-\u097F]')
LATIN = re.compile(r'[A-Za-z]')


def hindi_only(value):
    """Hindi fields must be typed in Hindi (Devanagari) - no English letters."""
    if not DEVANAGARI.search(value):
        raise ValidationError('यह जानकारी हिन्दी (देवनागरी) में लिखें। / Type this in Hindi.')
    if LATIN.search(value):
        raise ValidationError('हिन्दी वाले खाने में English अक्षर न लिखें। / No English letters in the Hindi field.')


def english_only(value):
    """English fields must be typed in English - no Hindi letters."""
    if DEVANAGARI.search(value):
        raise ValidationError('Type this in English only (हिन्दी वाला खाना अलग है).')
