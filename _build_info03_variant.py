#!/usr/bin/env python3
"""
Build nationalbenefitalliance/info/03/ — a Google-only A/B variant of info/02.

info/03 is info/02 with a new LANDING PAGE copy (the blueprint copy: new headline,
subhead, tile helper, trust row, intro, What One Call Can Cover), and (owner, Dec 12)
email and phone collected on separate steps with the new consent wording. The split is
for info/03 ONLY. info/02 and its clones keep email and phone on one step.
Also info/03 ONLY (owner, Dec 14): no citizenship, ZIP only (no street or city), and the
income and employment page is replaced by the email page.

What it does
  1. Deletes info/03 and copies info/02 -> info/03 fresh (info/03/README.md is kept).
     info/03 is generated: do not hand-edit it. Change this script and run it again.
  2. Repoints internal funnel paths /info/02/ -> /info/03/.
  3. Sets landing_page: 'info02' -> 'info03' (the A/B readout in leads).
  4. Applies the landing copy edits to info/03/index.html only.
  5. Shortens the steps: removes citizenship from step 1, and street and city from step 2.
  6. Splits email and phone: step-4-email/ (built from step 3's page) takes the place of
     step-3-income-employ/, which is deleted. Removes email and last name from step-4-contact/.

Not changed, on purpose:
  - info/02 and its generated clones (bg1, oa1, yt1, fb01). Nothing outside info/03.
  - phone numbers and tel: links. info/03 uses the same Google lines as info/02
    (header 1-813-556-9954, thank-you 1-813-560-8063, shared popup 1-813-556-9953),
    so no new Call Conversion is needed.
  - GTM, dataLayer, ty-call-btn, honeypot, time-trap, TrustedForm. The lead payload keeps the
    same keys; `last_name`, `citizenship`, `street_address`, `city`, `annual_income` and
    `employment_status` are sent blank because the fields were removed.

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
    ("landing_page_id: 'nba-info-02'", "landing_page_id: 'nba-info-03'"),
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

# ---- Email / phone split (owner, Dec 11-12). Consent text is the owner's legal wording,
# word for word. Do not edit it for style. The phone text names the "Continue" button. ----
# Owner, Dec 14: the two lines under the button on every step after the landing page.
OLD_NOTES = ('<p class="security-note">No credit check. No commitment. Just a free phone call.</p>',
             '<p class="security-note">Your information is secure and will only be used to help identify assistance options for your call.</p>')
# Owner, Dec 15: private-and-secure line first, in bold.
NOTES = ('        <p class="security-note"><strong>Your info is private and secure.</strong></p>\n'
         '        <p class="security-note">No commitment. Just a free phone call.</p>')

EMAIL_CONSENT = ('By providing your email address, you agree that National Benefit Alliance may send you emails '
                 'regarding your inquiry, available assistance options, and related services. You may '
                 'unsubscribe from marketing emails at any time. See our <a href="/privacy/" target="_blank">Privacy Policy</a>.')
PHONE_CONSENT = ('By checking this box and clicking "Continue," I provide my electronic signature and expressly consent '
                 'to receive marketing calls and text messages from National Benefit Alliance at the telephone number '
                 'provided, including calls and text messages using automated technology, an automatic telephone dialing '
                 'system, or prerecorded or artificial voice messages. Consent is not a condition of purchasing any goods '
                 'or services. Message and data rates may apply. Message frequency may vary. I may revoke my consent at any '
                 'time by replying STOP to text messages or using another reasonable method. See our '
                 '<a href="/terms/" target="_blank">Terms</a> and <a href="/privacy/" target="_blank">Privacy Policy</a>.')

EMAIL_TEST = ("/^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$/.test(e) && "
              "!e.includes('..') && !e.includes('.@') && !e.includes('@.') && !e.startsWith('.')")


# info/02 already says "Step N of 4" with 25/50/75/100, so the step labels need no edits.
STEP1_EDITS = [
    ("    restoreField('citizenship');\n", ""),
    ("      const cit = document.getElementById('citizenship');\n", ""),
    ("      if (!cit.value) { showError(cit, 'Please select your citizenship status'); valid = false; }\n", ""),
    ("dobDisplay: dob.value, citizenship: cit.value });", "dobDisplay: dob.value });"),
]
STEP2_EDITS = [
    ("    ['streetAddress','city','zip'].forEach(restoreField);", "    restoreField('zip');"),
    ("      const street = document.getElementById('streetAddress');\n      const city = document.getElementById('city');\n", ""),
    ("      if (!street.value.trim()) { showError(street, 'Please enter your street address'); valid = false; }\n"
     "      if (!city.value.trim()) { showError(city, 'Please enter your city'); valid = false; }\n", ""),
    ("saveFunnelData({ streetAddress: street.value.trim(), city: city.value.trim(), zip: zip.value });",
     "saveFunnelData({ zip: zip.value });"),
    ("window.location.href = '/info/03/step-3-income-employ/';", "window.location.href = '/info/03/step-4-email/';"),
]

STEP4_EDITS = [
    ('<a href="/info/03/step-3-income-employ/" class="btn btn-back">', '<a href="/info/03/step-4-email/" class="btn btn-back">'),
    # The phone consent wording says clicking "Continue", so the button must say Continue.
    ('id="submitBtn">Finish — Get My Reference Number</button>', 'id="submitBtn">Continue</button>'),
    ("  document.addEventListener('DOMContentLoaded', function() {\n    ['firstName','lastName','email','phone'].forEach(restoreField);",
     "  // Email comes from the email step (nba_funnel.email). The backend drops a lead\n"
     "  // without a valid email, so send the visitor back rather than lose it.\n"
     "  function savedEmailValid() {\n    const e = (getFunnelData().email || '').trim();\n    return " + EMAIL_TEST + ";\n  }\n\n"
     "  document.addEventListener('DOMContentLoaded', function() {\n"
     "    if (!savedEmailValid()) { location.replace('/info/03/step-4-email/'); return; }\n"
     "    ['firstName','phone'].forEach(restoreField);"),
    ("      const lastName = document.getElementById('lastName');\n      const email = document.getElementById('email');\n", ""),
    ("      if (!lastName.value.trim()) { showError(lastName, 'Please enter your last name'); valid = false; }\n", ""),
    ("      if (!valid) return;\n\n      // Save final fields\n",
     "      if (!valid) return;\n      if (!savedEmailValid()) { location.replace('/info/03/step-4-email/'); return; }\n\n"
     "      // Save final fields (email was saved on the email step)\n"),
    ("        lastName: lastName.value.trim(),\n        email: email.value.trim(),\n", ""),
    # Not collected on info/03. nba_funnel is shared by every NBA funnel in the same tab, so
    # always post these blank: an answer saved on info/02 must not end up in an info/03 lead.
    ("        citizenship: data.citizenship || '',\n        street_address: data.streetAddress || '',\n"
     "        city: data.city || '',\n",
     "        // Not collected on info/03: always blank, even if another funnel saved them in this tab.\n"
     "        citizenship: '',\n        street_address: '',\n        city: '',\n"),
    ("        annual_income: data.annualIncome || '',\n        employment_status: data.employmentStatus || '',\n",
     "        annual_income: '',\n        employment_status: '',\n"),
]

# The three badges that repeated the trust row are removed; BBB Accredited stays.
BADGE_LABELS = ["No Cost To Call", "No SSN Needed", "Private &amp; Confidential"]


# Owner, Dec 15: one headline and subtitle per step, matching the one field each step asks for.
HEADLINES = {
    "step-1-dob-citizen": [
        ("<title>Step 2: Basic Information \u2014 National Benefit Alliance</title>",
         "<title>Step 1: Date of Birth - National Benefit Alliance</title>"),
        ('<h1 class="form-title">Your Basic Information</h1>\n      <p class="form-subtitle">A few basics so your case manager doesn\'t waste your time.</p>',
         '<h1 class="form-title">Let\'s start with your date of birth</h1>\n      <p class="form-subtitle">Age determines eligibility for some assistance options.</p>'),
    ],
    "step-2-address": [
        ("<title>Step 3: Your Address \u2014 National Benefit Alliance</title>",
         "<title>Step 2: ZIP Code - National Benefit Alliance</title>"),
        ('<h1 class="form-title">Where Do You Live?</h1>\n      <p class="form-subtitle">Options change by city and ZIP. We never ask for your SSN.</p>',
         '<h1 class="form-title">What\'s your ZIP code?</h1>\n      <p class="form-subtitle">Options vary by geographic area.</p>'),
    ],
    "step-4-email": [
        ("<title>Step 4: Email Address - National Benefit Alliance</title>",
         "<title>Step 3: Email Address - National Benefit Alliance</title>"),
        ('<h1 class="form-title">Email Address</h1>\n',
         '<h1 class="form-title">Almost done: your email</h1>\n      <p class="form-subtitle">We will never email you without your permission.</p>\n'),
    ],
    "step-4-contact": [
        ("<title>Step 5: Contact Information \u2014 National Benefit Alliance</title>",
         "<title>Step 4: Name and Phone - National Benefit Alliance</title>"),
        ('<h1 class="form-title">Contact Information</h1>\n      <p class="form-subtitle">Next screen: your reference number and a direct line to a real person.</p>',
         '<h1 class="form-title">Last step, then a direct line to a real person</h1>\n      <p class="form-subtitle">We will only call you with your consent.</p>'),
    ],
}

def swap(text, old, new, page, expect=1):
    n = text.count(old)
    if n != expect:
        sys.exit(f"STOP: {page}: expected {expect} of {old[:70]!r}, found {n}")
    return text.replace(old, new)


def swap_between(text, start, end, new, page):
    """Replace from `start` up to (not including) the next `end`."""
    if text.count(start) != 1:
        sys.exit(f"STOP: {page}: expected 1 of {start[:70]!r}, found {text.count(start)}")
    i = text.index(start)
    j = text.find(end, i)
    if j < 0:
        sys.exit(f"STOP: {page}: no {end[:70]!r} after {start[:70]!r}")
    return text[:i] + new + text[j:]


def build_split():
    """Date of birth, ZIP, email, then first name + phone. info/03 only."""
    def page(name):
        return DST / name / "index.html"

    step3 = page("step-3-income-employ").read_text(encoding="utf-8")   # template for the email page
    shutil.rmtree(page("step-3-income-employ").parent)
    contact = page("step-4-contact").read_text(encoding="utf-8")

    # --- step 1: date of birth only. step 2: ZIP only. ---
    group = '        <div class="form-group">\n          <label for="'
    for name, edits, fields in (("step-1-dob-citizen", STEP1_EDITS, (("citizenship", '        <div class="form-actions">'),)),
                                ("step-2-address", STEP2_EDITS, (("streetAddress", group + 'city"'), ("city", group + 'zip"')))):
        t = page(name).read_text(encoding="utf-8")
        for field, end in fields:
            t = swap_between(t, group + field + '"', end, "", name)
        for old, new in edits:
            t = swap(t, old, new, name)
        page(name).write_text(t, encoding="utf-8")

    # --- email step: step 3's page with its own form ---
    nm = "step-4-email"
    css_start, css_end = "/* ========== TCPA CONSENT ========== */", "/* ========== "
    i = contact.index(css_start)
    consent_css = contact[i:contact.index(css_end, i + len(css_start))]
    e = step3
    i = e.index(css_start)
    e = e[:i] + consent_css + e[e.index(css_end, i + len(css_start)):]
    # Same small-screen size as the phone consent, so the two notices match.
    phone_css = "  .tcpa-group { margin-top: 0.5rem; }\n  .tcpa-label { font-size: 0.5875rem; line-height: 1.15; }\n"
    if phone_css not in contact:
        sys.exit("STOP: step-4-contact: small-screen consent size changed; update phone_css to match")
    e = swap(e, "  .how-grid {\n    grid-template-columns: 1fr;\n  }\n}\n\n  </style>",
             "  .how-grid {\n    grid-template-columns: 1fr;\n  }\n\n" + phone_css + "}\n\n  </style>", nm)
    e = swap(e, "<title>Step 4: Household & Income — National Benefit Alliance</title>",
             "<title>Step 4: Email Address - National Benefit Alliance</title>", nm)
    e = swap_between(e, '<h1 class="form-title">', '        <div class="form-actions">', f'''<h1 class="form-title">Email Address</h1>

      <form id="stepEmailForm" novalidate>
        <div class="form-group">
          <label for="email" class="form-label">Email Address</label>
          <input type="email" name="email" id="email" class="form-input" placeholder="john@example.com" autocomplete="email" required />
          <div class="form-error">Please enter a valid email address</div>
        </div>

        <!-- Email consent. Plain text, no checkbox. -->
        <div class="tcpa-group">
          <p class="tcpa-label" id="emailConsentText" style="margin:0;">{EMAIL_CONSENT}</p>
        </div>

''', nm)
    e = swap_between(e, "  document.addEventListener('DOMContentLoaded', function() {\n    restoreField('annualIncome');",
                     "      window.location.href = '/info/03/step-4-contact/';",
                     "  // Email is kept in sessionStorage (nba_funnel.email), never in the URL.\n"
                     "  // The contact step posts it as `email`, as before.\n"
                     "  function emailValid(v) {\n    const e = (v || '').trim();\n    return " + EMAIL_TEST + ";\n  }\n"
                     "  document.addEventListener('DOMContentLoaded', function() {\n"
                     "    restoreField('email');\n"
                     "    document.getElementById('stepEmailForm').addEventListener('submit', function(e) {\n"
                     "      e.preventDefault();\n      clearAllErrors();\n"
                     "      const email = document.getElementById('email');\n"
                     "      const emailVal = email.value.trim();\n"
                     "      if (!emailValid(emailVal)) { showError(email, 'Please enter a valid email'); return; }\n"
                     "      saveFunnelData({ email: emailVal });\n", nm)
    # Owner, Dec 14: the two lines under the button, same on every step after the landing page.
    e = swap(e, '        <p class="security-note">No credit check. No commitment. Just a free phone call.</p>\n'
                '        <p class="security-note">Your information is secure and will only be used to help identify assistance options for your call.</p>',
             NOTES, nm)
    page(nm).parent.mkdir()
    page(nm).write_text(e, encoding="utf-8")

    # --- contact step: first name + phone, new phone consent ---
    nm = "step-4-contact"
    t = contact
    for old, new in STEP4_EDITS:
        t = swap(t, old, new, nm)
    t = swap_between(t, "      const emailVal = email.value.trim();\n", "      const phoneDigits =", "", nm)
    t = swap_between(t, '        <div class="form-row">\n', '        <div class="form-group">\n          <label for="phone"', '''        <div class="form-group">
          <label for="firstName" class="form-label">First Name</label>
          <input type="text" name="firstName" id="firstName" class="form-input" placeholder="John" required />
          <div class="form-error">Please enter your first name</div>
        </div>

''', nm)
    t = swap_between(t, '          <div class="tcpa-checkbox">\n', "        </div>\n\n        <!-- Anti-bot honeypot", f'''          <p class="tcpa-label" id="tcpaText" style="margin:0 0 0.5rem;">{PHONE_CONSENT}</p>
          <div class="tcpa-checkbox">
            <input type="checkbox" name="tcpaConsent" id="tcpaConsent" required />
            <label for="tcpaConsent" class="tcpa-label">I agree to receive the calls and text messages described above.</label>
          </div>
          <div class="form-error" id="tcpaError">Please check the box to continue</div>
''', nm)
    # Owner, Dec 14: every error shows on the form in red (text plus outline), never a pop-up box.
    t = swap(t, "        alert('Please agree to the terms to continue.');\n",
             "        tcpa.classList.add('error');\n        document.getElementById('tcpaError').classList.add('show');\n", nm)
    t = swap(t, ".form-error.show {\n  display: block;\n}\n",
             ".form-error.show {\n  display: block;\n}\n\n.tcpa-checkbox input.error {\n  outline: 2px solid #dc2626;\n  outline-offset: 2px;\n}\n", nm)
    t = swap(t, '        <p class="security-note">No credit check. No commitment. Just a free phone call.</p>\n'
                '          <p class="security-note">Your information is secure and will only be used to help identify assistance options for your call.</p>',
             NOTES, nm)
    page(nm).write_text(t, encoding="utf-8")


def main():
    readme = DST / "README.md"
    readme_text = readme.read_text(encoding="utf-8") if readme.exists() else None
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("README.md"))
    if readme_text is not None:
        readme.write_text(readme_text, encoding="utf-8")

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

    build_split()
    for nm in ("step-1-dob-citizen", "step-2-address"):
        p = DST / nm / "index.html"
        t = p.read_text(encoding="utf-8")
        t = swap(t, "        " + OLD_NOTES[0] + "\n        " + OLD_NOTES[1], NOTES, nm)
        p.write_text(t, encoding="utf-8")
    for nm, edits in HEADLINES.items():
        p = DST / nm / "index.html"
        t = p.read_text(encoding="utf-8")
        for o, n in edits:
            t = swap(t, o, n, nm)
        p.write_text(t, encoding="utf-8")
    pages = sorted(DST.rglob("index.html"))

    # Safety: nothing left pointing at info/02, and info/03 posts its own landing_page.
    for p in pages:
        t = p.read_text(encoding="utf-8")
        if "/info/02" in t or "'info02'" in t or "'nba-info-02'" in t:
            sys.exit(f"STOP: {p.relative_to(ROOT)} still points at info/02")
        if "step-3-income-employ" in t:
            sys.exit(f"STOP: {p.relative_to(ROOT)} still points at the removed income page")
    print(f"info/03 built: {len(pages)} pages, landing copy, shorter steps and email/phone split applied.")


if __name__ == "__main__":
    main()
