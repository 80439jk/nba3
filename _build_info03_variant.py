#!/usr/bin/env python3
"""
Build nationalbenefitalliance/info/03/ — a Google-only A/B variant of info/02.

info/03 is info/02 with a new LANDING PAGE copy (the blueprint copy: new headline,
subhead, tile helper, trust row, intro, What One Call Can Cover). The steps and
thank-you pages are identical to info/02 apart from their paths, so the test
measures the landing page only.

What it does
  1. Deletes info/03 and copies info/02 -> info/03 fresh (README.md not copied).
     info/03 is generated: do not hand-edit it. Change this script and run it again.
  2. Repoints internal funnel paths /info/02/ -> /info/03/.
  3. Sets landing_page: 'info02' -> 'info03' (the A/B readout in leads).
  4. Applies the landing copy edits to info/03/index.html only.

Not changed, on purpose:
  - info/02 and its generated clones (bg1, oa1, yt1, fb01). Nothing outside info/03.
  - phone numbers and tel: links. info/03 uses the same Google lines as info/02
    (header 1-813-556-9954, thank-you 1-813-560-8063, shared popup 1-813-556-9953),
    so no new Call Conversion is needed.
  - GTM, dataLayer, ty-call-btn, honeypot, time-trap, TrustedForm, TCPA checkbox, form fields.

Every edit must apply exactly as many times as expected, or the script stops.
Usage:  python3 _build_info03_variant.py
"""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "nationalbenefitalliance" / "info" / "02"
DST = ROOT / "nationalbenefitalliance" / "info" / "03"

GLOBAL_EDITS = [
    ("/info/02/", "/info/03/"),
    ("landing_page: 'info02'", "landing_page: 'info03'"),
    ("GOVERNMENT DISCLOSURE BAR — info/02 only.", "GOVERNMENT DISCLOSURE BAR — info/03 (A/B clone of info/02)."),
]

CHECK = ('<svg class="programs-check-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
         'stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>'
         '<polyline points="22 4 12 14.01 9 11.01"></polyline></svg>')

LANDING_EDITS = [
    # CSS for the new lead-in line, and to center the one badge left in the badge row.
    (".programs-check-list {\n  margin-bottom: 2rem;\n}",
     ".programs-card__lead {\n  font-size: 1rem;\n  color: var(--gray-600);\n  margin: -1rem 0 1.25rem;\n  line-height: 1.5;\n}\n"
     ".trust2-grid:has(> .trust2-badge:only-child) { grid-template-columns: 1fr; justify-items: center; }\n\n"
     ".programs-check-list {\n  margin-bottom: 2rem;\n}"),
    # Headline and subhead.
    ('<h1 class="hero__headline">Need some help financially? Start with one call.</h1>',
     '<h1 class="hero__headline">Behind on rent or bills? Start with one call.</h1>'),
    ('<p class="hero__oneliner">Talk to a specialist about your situation.<br>Free, fast, confidential, no commitment.</p>',
     '<p class="hero__oneliner">Talk to a real person who listens first.<br>No SSN. No fees.</p>'),
    # Tiles helper and last tile label (value "other" unchanged).
    ('<p class="hero__card-sub">Pick one or more. We use this to see what may fit.</p>',
     '<p class="hero__card-sub">Pick one or more. Your case manager starts here.</p>'),
    ('<span class="hero__tile-label">Other</span>',
     '<span class="hero__tile-label">Other bills (phone, internet, medical)</span>'),
    # Trust row under the form.
    ('<span><span class="hero__card-trust-check">✓</span> Free to call</span>',
     '<span><span class="hero__card-trust-check">✓</span> A real person, not a bot</span>'),
    ('<span><span class="hero__card-trust-check">✓</span> Takes 2 minutes</span>',
     '<span><span class="hero__card-trust-check">✓</span> No fees</span>\n'
     '            <span><span class="hero__card-trust-check">✓</span> Hang up any time</span>'),
    # Intro line, lead-in, and Health coverage costs.
    ('<p class="programs-card__intro">Whether you\'re struggling with bills, facing a health challenge, or just trying to make ends meet, '
     'there are options available to help that many people didn\'t even know existed.</p>',
     '<p class="programs-card__intro">Barely making it, and then one bill tipped it over? You don\'t have to sort it out alone. '
     'A real person can look at your situation and tell you where to start.</p>'),
    ('<h2 class="programs-card__title">What One Call Can Cover</h2>',
     '<h2 class="programs-card__title">What One Call Can Cover</h2>\n'
     '          <p class="programs-card__lead">Lower some bills to free up room for the rest.</p>'),
    (f'<div class="programs-check-item">{CHECK}<span class="programs-check-text">Education costs</span></div>',
     f'<div class="programs-check-item">{CHECK}<span class="programs-check-text">Education costs</span></div>\n'
     f'            <div class="programs-check-item">{CHECK}<span class="programs-check-text">Health coverage costs</span></div>'),
]

# Last-step submit button: info/03 reads "Submit" (owner, Dec 10). Thank-you buttons stay as info/02.
STEP4_EDITS = [
    ('<button type="submit" class="btn btn-next" id="submitBtn">Finish — Get My Reference Number</button>',
     '<button type="submit" class="btn btn-next" id="submitBtn">Submit</button>'),
]

# The three badges that repeated the trust row are removed; BBB Accredited stays.
BADGE_LABELS = ["No Cost To Call", "No SSN Needed", "Private &amp; Confidential"]


def swap(text, old, new, page, expect=1):
    n = text.count(old)
    if n != expect:
        sys.exit(f"STOP: {page}: expected {expect} of {old[:70]!r}, found {n}")
    return text.replace(old, new)


def main():
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("README.md"))

    pages = sorted(DST.rglob("index.html"))
    for p in pages:
        t = p.read_text(encoding="utf-8")
        for old, new in GLOBAL_EDITS:
            t = t.replace(old, new)
        p.write_text(t, encoding="utf-8")

    landing = DST / "index.html"
    t = landing.read_text(encoding="utf-8")
    for old, new in LANDING_EDITS:
        t = swap(t, old, new, "landing")
    for label in BADGE_LABELS:
        # (?:(?!trust2-badge).)*? keeps the match inside one badge, so BBB Accredited is never touched.
        pat = re.compile(r'\n[ ]*<div class="trust2-badge">(?:(?!trust2-badge).)*?'
                         r'<span class="trust2-label">' + re.escape(label) + r'</span>\s*</div>', re.S)
        t, n = pat.subn("", t)
        if n != 1:
            sys.exit(f"STOP: landing: badge {label!r} found {n} times")
    landing.write_text(t, encoding="utf-8")

    step4 = DST / "step-4-contact" / "index.html"
    t = step4.read_text(encoding="utf-8")
    for old, new in STEP4_EDITS:
        t = swap(t, old, new, "step-4-contact")
    step4.write_text(t, encoding="utf-8")

    # Safety: nothing left pointing at info/02, and info/03 posts its own landing_page.
    for p in pages:
        t = p.read_text(encoding="utf-8")
        if "/info/02" in t or "'info02'" in t:
            sys.exit(f"STOP: {p.relative_to(ROOT)} still points at info/02")
    print(f"info/03 built: {len(pages)} pages, landing copy applied.")


if __name__ == "__main__":
    main()
