import os
from django.core.checks import Error, Warning, register


@register()
def card_requirements(app_configs, **kwargs):
    """Warn at startup (python manage.py check / runserver) if ID card PDFs would be wrong."""
    out = []
    try:
        import uharfbuzz, fontTools  # noqa
    except ImportError:
        out.append(Error('Hindi shaping libraries missing. Run: pip install -r requirements.txt', id='portal.E002'))
        return out
    from .cardpdf import FILES, FONT_DIR
    for f in FILES.values():
        if not os.path.exists(os.path.join(FONT_DIR, f)):
            out.append(Error(f'Missing card font portal/fonts/{f}', id='portal.E001'))
    return out
