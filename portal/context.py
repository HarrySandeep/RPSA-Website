from .models import CardSettings


def site(request):
    """Notice bar + contact details, available in every template."""
    cfg = CardSettings.get()
    text = cfg.notice_text.strip()
    return {'site_notice': text, 'notice_direction': cfg.notice_direction,
            'notice_seconds': max(30, int(len(text) * 0.2)),
            'contact_name': cfg.contact_name, 'contact_phone': cfg.contact_phone}
