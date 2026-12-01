"""ID card PDF (front + back) built with ReportLab, laid out to match the RPSA sample card (Word file):
red frame / red header box / red band / red footer, Khand Bold Hindi title, Times-style English text,
Noto Sans Devanagari Bold for Hindi details, seal below the photo, cyan back side.
Text is rendered with Pillow + libraqm so Hindi conjuncts/matras shape correctly (plain ReportLab breaks Hindi).
All positions are in mm on a 160.7 x 130.4 mm design canvas and scaled to CARD_SIZE."""
import io
import os
from functools import lru_cache

import uharfbuzz as hb
from django.conf import settings
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from PIL import Image, ImageOps
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .models import CardSettings

DW, DH = 160.7, 130.4
MM = 72 / 25.4
PT2MM = 25.4 / 72
BASE = os.path.dirname(__file__)
FONT_DIR = os.path.join(BASE, 'fonts')
LOGO = os.path.join(BASE, 'static', 'portal', 'img', 'logo.jpg')
DEFAULT_SEAL = os.path.join(BASE, 'static', 'portal', 'img', 'seal.png')
RED, CYAN, WHITE, BLACK = (1.0, 0.2, 0.2), (0.78, 0.95, 0.96), (1, 1, 1), (0, 0, 0)   # RED = template's #FF3333
SIZES = {'SAMPLE': (160.7, 130.4), 'A6': (148.0, 105.0), 'CR80': (85.6, 54.0)}
FILES = {'khand': 'Khand-Bold.ttf', 'serif': 'LiberationSerif-Regular.ttf',
         'serifb': 'LiberationSerif-Bold.ttf', 'deva': 'NotoSansDevanagari-Bold.ttf',
         'devar': 'NotoSansDevanagari-Regular.ttf'}


class _Face:
    """A font: HarfBuzz does the shaping (Hindi matras/conjuncts), glyph outlines are drawn as vector paths.
    No dependency on Pillow/libraqm or on fonts installed in Windows."""

    def __init__(self, filename):
        path = os.path.join(FONT_DIR, filename)
        self.hb_font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
        self.tt = TTFont(path)
        self.upem = self.tt['head'].unitsPerEm
        self.order = self.tt.getGlyphOrder()
        self.glyphs = self.tt.getGlyphSet()
        self.ascent = self.tt['hhea'].ascent / self.upem
        self.cache = {}

    def shape(self, s):
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(self.hb_font, buf, {'kern': True, 'liga': True})
        return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def outline(self, gid):
        """Glyph outline as a list of path commands (cached)."""
        if gid not in self.cache:
            pen = _Rec(self.glyphs)
            self.glyphs[self.order[gid]].draw(pen)
            self.cache[gid] = pen.ops
        return self.cache[gid]


class _Rec(BasePen):
    def __init__(self, glyphset):
        super().__init__(glyphset)      # glyphset lets composite glyphs (Hindi matras) be drawn
        self.ops = []
        self._p = (0, 0)

    def _moveTo(self, pt): self.ops.append(('m', pt)); self._p = pt
    def _lineTo(self, pt): self.ops.append(('l', pt)); self._p = pt
    def _closePath(self): self.ops.append(('z',))

    def _curveToOne(self, p1, p2, p3):
        self.ops.append(('c', p1, p2, p3)); self._p = p3

    def _qCurveToOne(self, p1, p2):          # TrueType quadratic -> cubic
        p0 = self._p
        c1 = (p0[0] + 2 / 3 * (p1[0] - p0[0]), p0[1] + 2 / 3 * (p1[1] - p0[1]))
        c2 = (p2[0] + 2 / 3 * (p1[0] - p2[0]), p2[1] + 2 / 3 * (p1[1] - p2[1]))
        self.ops.append(('c', c1, c2, p2)); self._p = p2


@lru_cache(maxsize=None)
def _face(key):
    return _Face(FILES[key])


def _w(text, size, key):
    f = _face(key)
    return sum(g[1] for g in f.shape(text)) / f.upem * size * PT2MM


def _wrap(text, size, key, maxw):
    lines = []
    for para in str(text).splitlines() or ['']:
        cur = ''
        for word in para.split():
            t = (cur + ' ' + word).strip()
            if cur and _w(t, size, key) > maxw:
                lines.append(cur); cur = word
            else:
                cur = t
        lines.append(cur)
    return lines


def text(c, x, y, s, size=12, key='serif', color=BLACK, maxw=None, align='l', lead=1.2, ph=None):
    """Draw text; y = top of first line (mm from card top). Returns y below the block."""
    lines = _wrap(s, size, key, maxw) if maxw else str(s).splitlines()
    f = _face(key)
    em = size * PT2MM                      # font size in mm
    k = em / f.upem
    for ln in lines:
        if ln:
            glyphs = f.shape(ln)
            width = sum(g[1] for g in glyphs) * k
            x0 = x + {'l': 0, 'c': -width / 2, 'r': -width}[align]
            base = (ph or DH) - y - f.ascent * em   # baseline (PDF y goes up); ph = page height in mm
            c.setFillColorRGB(*color)
            path = c.beginPath()
            pen_x = x0
            for gid, adv, xo, yo in glyphs:
                ox, oy = pen_x + xo * k, base + yo * k
                for op in f.outline(gid):
                    if op[0] == 'm': path.moveTo(ox + op[1][0] * k, oy + op[1][1] * k)
                    elif op[0] == 'l': path.lineTo(ox + op[1][0] * k, oy + op[1][1] * k)
                    elif op[0] == 'c':
                        path.curveTo(*(v for p in op[1:] for v in (ox + p[0] * k, oy + p[1] * k)))
                    else: path.close()
                pen_x += adv * k
            c.drawPath(path, stroke=0, fill=1, fillMode=1)      # 1 = non-zero winding
        y += em * lead
    return y


def fit_size(s, size, key, maxw):
    while size > 5 and _w(s, size, key) > maxw:
        size -= 0.25
    return size


def _img(src, crop=None, max_px=900):
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGBA')
    if crop:
        im = ImageOps.fit(im, (int(crop[0] * 40), int(crop[1] * 40)), centering=(0.5, 0.3))
    im.thumbnail((max_px, max_px))
    return ImageReader(im), im.size


def rect(c, x, y, w, h, fill=None, stroke=None, lw=0.4):
    c.setLineWidth(lw)
    if fill: c.setFillColorRGB(*fill)
    if stroke: c.setStrokeColorRGB(*stroke)
    c.rect(x, DH - y - h, w, h, fill=1 if fill else 0, stroke=1 if stroke else 0)


def image_fit(c, reader, size, x, y, w, h):
    iw, ih = size
    k = min(w / iw, h / ih)
    ww, hh = iw * k, ih * k
    c.drawImage(reader, x + (w - ww) / 2, DH - y - hh - (h - hh) / 2, ww, hh, mask='auto')


def watermark(c):
    c.saveState()
    c.translate(DW / 2, DH / 2); c.rotate(28)
    c.setFillAlpha(0.18)
    text(c, 0, -5, 'PREVIEW – NOT VALID', size=30, key='serifb', color=(0.3, 0.3, 0.3), align='c')
    c.restoreState()


def frame(c, inner):
    """Red frame exactly like the template: 1.1 mm sides, 1.5 mm top, inner fill colour."""
    rect(c, 0, 0, DW, DH, fill=RED)
    rect(c, 1.13, 1.47, DW - 2.26, DH - 1.47 - 1.1, fill=inner)


def front(c, app, cfg, preview):
    frame(c, WHITE)
    rect(c, 1.13, 38.3, DW - 2.26, 12.4, fill=RED)            # red band
    rect(c, 1.13, 119.0, DW - 2.26, DH - 119.0 - 0.0, fill=RED)  # red footer
    rect(c, 61.4, 3.3, 37.7, 13.0, fill=RED)                  # red box top centre
    text(c, 4.9, 2.2, cfg.reg_no, size=20, key='serif')
    text(c, 80.25, 6.0, 'ID CARD', size=20, key='serif', color=WHITE, align='c', lead=1.0)
    r, sz = _img(LOGO); image_fit(c, r, sz, 4.9, 9.6, 26, 23.5)
    # title block
    text(c, 94.4, 14.2, 'राष्ट्रीय पत्रकार सुरक्षा आयोग', size=38, key='khand', align='c', lead=1.0)
    text(c, 94.4, 31.6, 'National Journalist Protection Commission', size=20, key='serif', align='c', lead=1.0)
    issue = app.issue_date.strftime('%d/%m/%y') if app.issue_date else 'PENDING'
    text(c, 5.0, 41.4, f'CARD NO- {app.card_no_display}', size=19, key='serif', color=WHITE, lead=1.0)
    text(c, DW - 5.0, 41.4, f'DATE OF ISSUE: {issue}', size=19, key='serif', color=WHITE, align='r', lead=1.0)
    # details: English + Hindi for every field; font shrinks automatically if text is long
    x, top, bottom = 5.0, 52.0, 117.5
    lines = [(f'Name:- {app.name_en}', 'serif', 124, 0),
             (f'नाम:- {app.name_hi}', 'deva', 124, 0),
             (f'Designation:- {app.designation_en}', 'serif', 124, 0),
             (f'पद:- {app.designation_hi}', 'deva', 124, 0),
             (f'Address:- {app.address_en}, {app.state}', 'serif', 112, 0.6),
             (f'पता:- {app.address_hi}, उत्तर प्रदेश', 'deva', 112, 0.6),
             (f'District- {app.district}   Tehsil- {app.tehsil}   PIN Code- {app.pincode}', 'serif', 112, 0.6),
             (f'जिला- {app.district_hi}   तहसील- {app.tehsil_hi}', 'deva', 112, 0.6),
             (f'Mob- {app.mobile}', 'serif', 112, 0.6)]
    size = 12.0
    while size > 8:
        total = sum(len(_wrap(t, size, k, w)) * size * PT2MM * 1.2 + gap for t, k, w, gap in lines)
        if top + total <= bottom:
            break
        size -= 0.5
    y = top
    for t, k, w, gap in lines:
        y = text(c, x, y + gap, t, size, k, maxw=w)
    # photo (top right, 25.9 x 34 mm)
    r, sz = _img(app.photo.path, crop=(25.9, 34.0)); image_fit(c, r, sz, 131.6, 52.2, 25.9, 34.0)
    # seal (already contains the sign) + signatory
    sealpath = cfg.seal.path if cfg.seal and os.path.exists(cfg.seal.path) else DEFAULT_SEAL
    r, sz = _img(sealpath); image_fit(c, r, sz, 119.5, 89.5, 18, 16.5)
    if cfg.signature and os.path.exists(cfg.signature.path):
        r, sz = _img(cfg.signature.path); image_fit(c, r, sz, 118.5, 92, 20, 10)
    text(c, 128.5, 104.6, cfg.signatory_hi, 14, 'deva', align='c', lead=1.0)
    text(c, 127.4, 112.4, cfg.signatory_en, fit_size(cfg.signatory_en, 13, 'serif', 63), 'serif', align='c', lead=1.0)
    vs = fit_size(cfg.validity_text, 17, 'serif', DW - 8)
    text(c, DW / 2, 121.4, cfg.validity_text, vs, 'serif', color=WHITE, align='c', lead=1.0)
    if preview: watermark(c)


def back(c, app, cfg, preview):
    frame(c, CYAN)
    y = 7.5
    for block in (cfg.regd_office, cfg.head_contact, cfg.corporate_office, cfg.up_office):
        y = text(c, DW / 2, y, block, 17, 'serifb', align='c', maxw=DW - 10, lead=1.2) + 1.2
    if preview: watermark(c)


def build_cards_pdf(apps, preview=False):
    """PDF with front + back page for every application."""
    cfg = CardSettings.get()
    cw, ch = SIZES.get(settings.CARD_SIZE, SIZES['SAMPLE'])
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(cw * MM, ch * MM))
    c.setTitle('RPSA ID Card')
    k = min(cw / DW, ch / DH)
    for app in apps:
        for page in (front, back):
            c.saveState()
            c.translate((cw - DW * k) / 2 * MM, (ch - DH * k) / 2 * MM)
            c.scale(k * MM, k * MM)
            page(c, app, cfg, preview)
            c.restoreState()
            c.showPage()
    c.save()
    return buf.getvalue()
