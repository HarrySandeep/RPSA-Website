"""Niyukti Patra (appointment letter) PDF - one A4 page laid out like the RPSA Word template.
Fixed text stays fixed; only name, address, designation, Ref No. and date change per applicant.
Uses the same HarfBuzz vector-text engine as the ID card (Hindi works on any PC)."""
import io
import os

from django.conf import settings
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .cardpdf import BASE, _face, _img, _w, fit_size, text as _text
from .models import Application, CardSettings

PW, PH = 210.0, 297.0                    # A4 in mm
MM = 72 / 25.4
LETTER_LOGO = os.path.join(BASE, 'static', 'portal', 'img', 'letter_logo.jpg')
DEFAULT_SIGN = os.path.join(BASE, 'static', 'portal', 'img', 'letter_sign.png')
BLUE_HEAD, BLUE_REF = (47 / 255, 84 / 255, 150 / 255), (46 / 255, 116 / 255, 181 / 255)
TITLE_RED, ORANGE, BLACK = (192 / 255, 0, 0), (237 / 255, 125 / 255, 49 / 255), (0, 0, 0)
POLICE_TEXT = dict(Application.POLICE_CHOICES)


def T(c, x, y, s, size=12, key='devar', **kw):
    return _text(c, x, y, s, size, key, ph=PH, **kw)


def para(c, x, y, width, segments, size=12, lead=5.52, ph=PH):
    """Flowing paragraph of (text, bold) segments, left aligned, greedy line breaks. Returns y below it."""
    words = []                                       # (word, bold)
    for seg, bold in segments:
        for w in seg.split():
            words.append((w, bold))
    space = _w(' ', size, 'devar')
    lines, cur, curw = [], [], 0.0
    for w, b in words:
        ww = _w(w, size, 'deva' if b else 'devar')
        add = ww if not cur else space + ww
        if cur and curw + add > width:
            lines.append(cur); cur, curw = [(w, b, ww)], ww
        else:
            cur.append((w, b, ww)); curw += add
    if cur:
        lines.append(cur)
    for ln in lines:
        xx = x
        for w, b, ww in ln:
            T(c, xx, y, w, size, 'deva' if b else 'devar')
            xx += ww + space
        y += lead
    return y


def letterhead(c, cfg):
    cx = 116.2
    T(c, 10.2, 12.2, cfg.reg_no.replace('Reg-', 'Reg-'), 12, 'serif', color=BLUE_HEAD)
    r, sz = _img(LETTER_LOGO)
    iw, ih = sz; k = min(28 / iw, 24 / ih)
    c.drawImage(r, 10.7, PH - 19.8 - ih * k, iw * k, ih * k, mask='auto')
    title = 'राष्ट्रीय पत्रकार सुरक्षा आयोग'
    T(c, cx, 10.0, title, fit_size(title, 40, 'deva', 133), 'deva', color=TITLE_RED, align='c', lead=1.0)
    y = 26.2
    for line in (cfg.corporate_office, cfg.regd_office, cfg.letter_up_office, f'Mob: {cfg.letter_mob}'):
        y = T(c, cx, y, line.replace('Corporate Office: -', 'Corporate Office: -'), 12, 'serif',
              color=BLUE_HEAD, align='c', maxw=158, lead=1.15)
    T(c, cx, y, f'Email: {cfg.letter_email}', 12, 'serifb', color=(1, 0, 0), align='c', lead=1.15)
    c.setStrokeColorRGB(*ORANGE)
    c.setLineWidth(0.27); c.line(0, PH - 56.9, PW, PH - 56.9)
    c.setLineWidth(0.12); c.line(0, PH - 58.2, PW, PH - 58.2)


def draw_letter(c, app, cfg, police, preview):
    letterhead(c, cfg)
    issue = app.issue_date
    T(c, 15.2, 65.6, f'Ref No.- {app.letter_ref or "RPSA/UP/R--/----"}', 12, 'serif', color=BLUE_REF)
    T(c, 204.3, 65.6, f'Date: {issue.strftime("%d/%m/%Y") if issue else "--/--/----"}', 12, 'serif',
      color=BLUE_REF, align='r')
    T(c, 16.0, 73.0, 'राष्ट्रीय पत्रकार सुरक्षा आयोग', 12, 'devar')
    T(c, 19.3, 77.6, 'उत्तर प्रदेश', 12, 'devar')
    # title with underline
    ttl = 'नियुक्ति पत्र'
    T(c, 106.3, 82.2, ttl, 14, 'deva', align='c', lead=1.0)
    f = _face('deva'); em = 14 * 25.4 / 72
    wt = _w(ttl, 14, 'deva'); base = PH - (82.2 + f.ascent * em)
    c.setStrokeColorRGB(0, 0, 0); c.setLineWidth(0.25)
    c.line(106.3 - wt / 2, base - 0.9, 106.3 + wt / 2, base - 0.9)
    # body (variable parts are bold, exactly as in the template)
    address = (f'पता - {app.address_hi.strip(" ,")}, तहसील {app.tehsil_hi}, जिला {app.district_hi}, उत्तर प्रदेश, '
               f'पिन कोड- {app.pincode}, फोन नंबर- {app.mobile} ।')
    segs = [('प्रिय श्री', False), (f'{app.name_hi},', True), (address, True),
            ('आपको यह सूचित करते हुए हर्ष हो रहा है कि आपको राष्ट्रीय पत्रकार सुरक्षा आयोग,उत्तर प्रदेश में', False),
            (app.designation_hi, True),
            ('पर नियुक्त किया जाता है। यह नियुक्ति आपके सामाजिक अनुभव,संगठन के प्रति समर्पण तथा पत्रकार हितों के '
             'संरक्षण हेतु आपके योगदान को ध्यान में रखते हुए प्रदान की जा रही है। आपसे अपेक्षा की जाती है कि आप '
             'संगठन के संविधान,नियमों एवं निर्देशों का पूर्ण निष्ठा एवं ईमानदारी के साथ पालन करेंगे तथा संगठन के '
             'उद्देश्यों को जन-जन तक पहुँचाने एवं पत्रकारों के अधिकारों की रक्षा हेतु सक्रिय रूप से कार्य करेंगे। '
             'आपकी यह नियुक्ति तत्काल प्रभाव से लागू मानी जाएगी तथा आपका कार्यकाल', False),
            ('दो वर्ष', True),
            ('का रहेगा। यदि किसी भी प्रकार की अनुचित गतिविधि, संगठन विरोधी कार्य अथवा गलत कार्यों में आपकी '
             'संलिप्तता पाई जाती है, तो संगठन द्वारा आपको पद से मुक्त किया जा सकता है।', False)]
    y = para(c, 35.0, 95.0, 162.5, segs)
    y += 5.15
    T(c, 34.0, y, 'हम आपके उज्ज्वल एवं सफल कार्यकाल की कामना करते हैं।', 12, 'deva')
    y += 9.14
    T(c, 24.4, y, 'भवदीय', 12, 'deva')
    # signature + muhar image
    signpath = cfg.letter_sign.path if cfg.letter_sign and os.path.exists(cfg.letter_sign.path) else DEFAULT_SIGN
    r, sz = _img(signpath, max_px=1400)
    iw, ih = sz; w = 32.0; h = w * ih / iw
    iy = y + 8.8
    c.drawImage(r, 15.7, PH - iy - h, w, h, mask='auto')
    ny = iy + 22.4
    T(c, 14.7, ny, f'({cfg.letter_signatory_name})', 12, 'devar')
    T(c, 19.3, ny + 4.8, cfg.letter_signatory_title, 12, 'devar')
    T(c, 14.7, ny + 10.1, cfg.letter_signatory_org, 12, 'devar')
    T(c, 19.3, ny + 14.7, cfg.letter_signatory_phone, 12, 'serif')
    cy = ny + 22.8
    T(c, 14.7, cy, 'प्रतिलिपि-', 12, 'deva')
    cy += 5.3
    for item in ('राष्ट्रीय अध्यक्ष, राष्ट्रीय पत्रकार सुरक्षा आयोग, नई दिल्ली', 'जिला अधिकारी',
                 POLICE_TEXT.get(police) or POLICE_TEXT[app.default_police], 'जिला सूचना अधिकारी'):
        T(c, 22.3, cy, '•', 12, 'serif'); T(c, 27.9, cy, item, 12, 'devar')
        cy += 4.9
    if preview:
        c.saveState(); c.translate(PW / 2, PH / 2); c.rotate(40); c.setFillAlpha(0.15)
        _text(c, 0, -8, 'PREVIEW – NOT ISSUED', 34, 'serifb', color=(0.3, 0.3, 0.3), align='c', ph=0)
        c.restoreState()


def build_letter_pdf(app, police=None, preview=False):
    cfg = CardSettings.get()
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(PW * MM, PH * MM))
    c.setTitle(f'Niyukti Patra {app.letter_ref}')
    c.saveState(); c.scale(MM, MM)                      # draw everything in mm
    draw_letter(c, app, cfg, police or app.letter_police, preview)
    c.restoreState()
    c.showPage(); c.save()
    return buf.getvalue()
