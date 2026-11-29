"""Lightweight, theme-aware HTML and SVG micro-visuals for web pages.

Role: present · Part of: editorkit/web · Pure

Builds compact meters, sparklines, bar strips, KPI stat strips, badges, and
step pills using the page shell's theme variables (--text, --muted, --accent,
--card, --wash, --wash-strong, --rule, --line) so web tools can show live
metrics and trends without external chart libraries. Every helper is pure and
returns HTML strings; optional slot names emit data-ek-slot attributes for
incremental updates via tile.patch_slot.
"""
import html
import math

from . import codeview

escape = codeview.escape       # text between tags; quotes left alone


def _attribute(text):
    """Text safe inside a double-quoted attribute (quotes escaped too)."""
    return html.escape(str(text), quote=True)


# ---- Settings (editable) ---------------------------------------------------

SPARKLINE_WIDTH = 120            # default SVG width in px
SPARKLINE_HEIGHT = 28            # default SVG height in px
SPARKLINE_STROKE = 2.0           # polyline stroke width in px
BAR_MAX_ITEMS = 24               # cap rows rendered in a bar strip
STAT_MAX_ITEMS = 8               # cap KPI tiles rendered in a stat strip
STEP_MAX_ITEMS = 16              # cap pills rendered in a step strip

STEP_COLOURS = {
    'ok': '#4CD964',
    'applied': '#4CD964',
    'warn': '#FFD166',
    'skipped': '#FFD166',
    'bad': '#FF5E5E',
    'failed': '#FF5E5E',
    'success': '#4CD964',        # Anvil's tone names
    'warning': '#FFD166',
    'danger': '#FF5E5E',
}


# ---- Helpers -----------------------------------------------------------------

def _slot_attr(slot):
    if not slot:
        return ''
    return ' data-ek-slot="%s"' % _attribute(slot)


def _accent_style(colour):
    if not colour:
        return ''
    return ' style="--v:%s"' % _attribute(colour)


# ---- Builders ----------------------------------------------------------------

def meter(value, total=100, label='', colour=None, slot=None):
    """Horizontal progress/ratio bar with an optional label."""
    try:
        denom = float(total)
        num = float(value)
    except (TypeError, ValueError):
        num, denom = 0.0, 100.0
    if denom <= 0 or math.isnan(denom) or math.isnan(num):
        ratio = 0.0
    else:
        ratio = max(0.0, min(1.0, num / denom))
    pct = ratio * 100.0
    label_html = ('<span class="ek-vis-label">%s</span>' % escape(str(label))
                  if label else '')
    return ('<div class="ek-vis-meter"%s%s>'
            '<div class="ek-vis-head">%s<span class="ek-vis-val">%.0f%%</span></div>'
            '<div class="ek-vis-track"><div class="ek-vis-fill" style="width:%.1f%%"></div></div>'
            '</div>' % (_slot_attr(slot), _accent_style(colour), label_html, pct, pct))


def sparkline(values, width=SPARKLINE_WIDTH, height=SPARKLINE_HEIGHT,
              colour=None, fill=True, dot=True, slot=None):
    """Pure SVG sparkline with optional area fill and latest-point dot."""
    nums = []
    for item in (values or ()):
        try:
            num = float(item)
        except (TypeError, ValueError):
            continue
        if not math.isnan(num) and not math.isinf(num):
            nums.append(num)
    w = max(24, int(width))
    h = max(12, int(height))
    pad = max(3.0, SPARKLINE_STROKE + 1.0)
    parts = []
    if len(nums) >= 2:
        low, high = min(nums), max(nums)
        span = (high - low) if high > low else 1.0
        inner_w = max(1.0, w - 2 * pad)
        inner_h = max(1.0, h - 2 * pad)
        step = inner_w / float(len(nums) - 1)
        coords = []
        for idx, num in enumerate(nums):
            x = pad + idx * step
            y = pad + inner_h * (1.0 - (num - low) / span)
            coords.append((x, y))
        pts = ' '.join('%.1f,%.1f' % pt for pt in coords)
        if fill:
            bottom = h - pad
            area_pts = '%.1f,%.1f %s %.1f,%.1f' % (coords[0][0], bottom, pts, coords[-1][0], bottom)
            parts.append('<polygon fill="var(--v, var(--accent))" fill-opacity="0.14" points="%s"/>' % area_pts)
        parts.append(
            '<polyline fill="none" stroke="var(--v, var(--accent))" stroke-width="%.1f" '
            'stroke-linecap="round" stroke-linejoin="round" points="%s"/>' % (SPARKLINE_STROKE, pts)
        )
        if dot:
            lx, ly = coords[-1]
            parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="var(--v, var(--accent))"/>'
                         % (lx, ly, SPARKLINE_STROKE + 0.8))
    elif len(nums) == 1:
        cy = h / 2.0
        parts.append(
            '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="var(--v, var(--accent))" '
            'stroke-width="%.1f" stroke-linecap="round"/>' % (pad, cy, w - pad, cy, SPARKLINE_STROKE)
        )
        if dot:
            parts.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="var(--v, var(--accent))"/>'
                         % (w - pad, cy, SPARKLINE_STROKE + 0.8))
    return ('<svg class="ek-vis-spark"%s%s width="%d" height="%d" viewBox="0 0 %d %d" aria-hidden="true">'
            '%s</svg>' % (_slot_attr(slot), _accent_style(colour), w, h, w, h, ''.join(parts)))


def bars(rows, max_value=None, slot=None):
    """Compact horizontal bar rows from (label, value) or (label, value, colour) tuples."""
    parsed = []
    for entry in list(rows or ())[:BAR_MAX_ITEMS]:
        if len(entry) >= 3:
            lbl, val, col = entry[0], entry[1], entry[2]
        else:
            lbl, val, col = entry[0], entry[1], None
        try:
            num = max(0.0, float(val))
        except (TypeError, ValueError):
            num = 0.0
        parsed.append((str(lbl), num, col))
    peak = float(max_value) if max_value is not None else max([n for _, n, _ in parsed] or [1.0])
    if peak <= 0:
        peak = 1.0
    out = ['<div class="ek-vis-bars"%s>' % _slot_attr(slot)]
    for lbl, num, col in parsed:
        pct = max(0.0, min(100.0, (num / peak) * 100.0))
        val_text = ('%d' % int(num)) if num.is_integer() else ('%.1f' % num)
        out.append('<div class="ek-vis-bar-row"%s>'
                   '<span class="ek-vis-bar-label">%s</span>'
                   '<span class="ek-vis-bar-track"><span class="ek-vis-bar-fill" style="width:%.1f%%"></span></span>'
                   '<span class="ek-vis-bar-val">%s</span></div>'
                   % (_accent_style(col), escape(lbl), pct, escape(val_text)))
    out.append('</div>')
    return ''.join(out)


def stats(items, slot=None):
    """Compact KPI stat strip from (label, value) or (label, value, delta, colour) tuples."""
    out = ['<div class="ek-vis-stats"%s>' % _slot_attr(slot)]
    for entry in list(items or ())[:STAT_MAX_ITEMS]:
        lbl = entry[0]
        val = entry[1]
        delta = entry[2] if len(entry) >= 3 else ''
        col = entry[3] if len(entry) >= 4 else None
        delta_html = ('<span class="ek-vis-stat-delta">%s</span>' % escape(str(delta))
                      if delta else '')
        out.append('<div class="ek-vis-stat"%s>'
                   '<div class="ek-vis-stat-val">%s</div>'
                   '<div class="ek-vis-stat-lbl">%s%s</div>'
                   '</div>' % (_accent_style(col), escape(str(val)), escape(str(lbl)), delta_html))
    out.append('</div>')
    return ''.join(out)


def badge(text, colour=None, slot=None):
    """Compact status pill tinted with --v (defaults to --accent)."""
    return '<span class="ek-vis-badge"%s%s>%s</span>' % (
        _slot_attr(slot), _accent_style(colour), escape(str(text)))


def steps(items, slot=None):
    """Horizontal pill strip for sequential ops/stages: (label, status[, colour])."""
    out = ['<div class="ek-vis-steps"%s>' % _slot_attr(slot)]
    for entry in list(items or ())[:STEP_MAX_ITEMS]:
        lbl = entry[0]
        status = str(entry[1]).lower() if len(entry) >= 2 and entry[1] else 'idle'
        col = entry[2] if len(entry) >= 3 and entry[2] else STEP_COLOURS.get(status)
        out.append('<span class="ek-vis-step"%s><span class="ek-vis-dot"></span>%s</span>'
                   % (_accent_style(col), escape(str(lbl))))
    out.append('</div>')
    return ''.join(out)


# ---- Look --------------------------------------------------------------------

CSS = """
.ek-vis-meter { margin: 6px 0; font: 13px/1.35 -apple-system, sans-serif; }
.ek-vis-head { display: flex; justify-content: space-between; gap: 8px; margin-bottom: 4px; }
.ek-vis-label { color: var(--text); font-weight: 500; }
.ek-vis-val { color: var(--muted); font-variant-numeric: tabular-nums; }
.ek-vis-track { height: 7px; border-radius: 999px; background: var(--wash-strong); overflow: hidden; }
.ek-vis-fill { height: 100%; border-radius: 999px; background: var(--v, var(--accent)); }
.ek-vis-spark { display: inline-block; vertical-align: middle; }
.ek-vis-bars { display: flex; flex-direction: column; gap: 6px; margin: 6px 0;
    font: 13px/1.35 -apple-system, sans-serif; }
.ek-vis-bar-row { display: flex; align-items: center; gap: 8px; }
.ek-vis-bar-label { flex: 0 0 92px; color: var(--text); overflow: hidden; text-overflow: ellipsis;
    white-space: nowrap; }
.ek-vis-bar-track { flex: 1 1 auto; height: 8px; border-radius: 999px;
    background: var(--wash-strong); overflow: hidden; }
.ek-vis-bar-fill { display: block; height: 100%; border-radius: 999px;
    background: var(--v, var(--accent)); }
.ek-vis-bar-val { flex: 0 0 auto; color: var(--muted); font-variant-numeric: tabular-nums; }
.ek-vis-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(72px, 1fr));
    gap: 6px; margin: 6px 0; font-family: -apple-system, sans-serif; }
.ek-vis-stat { padding: 7px 9px; border-radius: 10px; background: var(--wash);
    border: 1px solid var(--line, var(--rule)); }
.ek-vis-stat-val { font-size: 16px; font-weight: 650; color: var(--v, var(--text));
    color: color-mix(in srgb, var(--v, var(--text)) 55%, var(--text));
    font-variant-numeric: tabular-nums; line-height: 1.2; }
.ek-vis-stat-lbl { font-size: 11px; color: var(--muted); margin-top: 2px;
    display: flex; align-items: center; gap: 4px; }
.ek-vis-stat-delta { color: var(--v, var(--accent)); font-weight: 600;
    color: color-mix(in srgb, var(--v, var(--accent)) 55%, var(--text)); }
.ek-vis-badge { display: inline-flex; align-items: center; padding: 2px 8px; border-radius: 999px;
    font: 600 11px/1.3 -apple-system, sans-serif; letter-spacing: 0.02em;
    color: var(--v, var(--accent)); background: var(--wash-strong);
    color: color-mix(in srgb, var(--v, var(--accent)) 55%, var(--text));
    border: 1px solid var(--v, var(--line, var(--rule))); }
.ek-vis-steps { display: flex; flex-wrap: wrap; gap: 5px; margin: 6px 0;
    font: 12px/1.2 -apple-system, sans-serif; }
.ek-vis-step { display: inline-flex; align-items: center; gap: 5px; padding: 3px 8px;
    border-radius: 999px; background: var(--wash); color: var(--text);
    border: 1px solid var(--line, var(--rule)); }
.ek-vis-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--v, var(--muted)); }
"""