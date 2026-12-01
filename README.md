# RPSA Website – राष्ट्रीय पत्रकार सुरक्षा आयोग (Django)

## Run (Windows) – easiest
Open the `rpsa_project` folder in VS Code and double-click / run **setup_and_run.bat**
(creates venv, installs packages, creates the database, asks for the Main Approver password the first time, starts the site).
Next time just run **run.bat**.

## Run manually (VS Code terminal)
    python -m venv venv
    venv\Scripts\activate                  (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py create_main_approver --username rpsa_approver     # only ONE allowed
    python manage.py runserver
Site: http://127.0.0.1:8000/   Admin: http://127.0.0.1:8000/admin/

## Check everything works
`run_tests.bat` (or `python manage.py test portal`) runs 43 automatic tests: registration rules, approve/reject,
card numbers, security (applicant cannot see others / cannot approve), PDF generation.

## Seal (muhar) & sign, office addresses
Main Approver -> Admin -> **Card settings**: upload seal + signature, edit Reg. no, offices, validity text.

## District / Tehsil (Hindi + English)
All 75 UP districts and 351 tehsils (Hindi + English) are built in. Applicant picks the district, then the tehsil list for that district appears.
New tehsil later? Admin -> **Tehsils** -> add it with its Hindi name; the registration dropdown updates immediately.
Name, designation and address must be filled in BOTH English and Hindi (Hindi boxes accept only Devanagari, English boxes no Hindi letters); the card prints both.

## Card numbers
Start at 53 (`CARD_START_NUMBER`), +1 on every approval, never repeated (even if a card is deleted); the database also
refuses duplicates. Card size: `CARD_SIZE` in rpsa/settings.py = 'SAMPLE' | 'A6' | 'CR80'.

## Fonts / Hindi on the card
Khand Bold (title), Liberation Serif (Times look-alike), Noto Sans Devanagari Bold - all inside portal/fonts, so nothing
needs to be installed in Windows. Hindi is shaped with `uharfbuzz` and drawn as vector shapes (works on every PC).
Check on your PC: `python manage.py card_selftest` -> creates card_test.pdf; the Hindi title, "नाम:-", "प्रदेश अध्यक्ष" must show.
If you updated from an older zip, run `setup_and_run.bat` again (it installs the new packages uharfbuzz + fonttools).

## Before putting it online
Set environment variables RPSA_DEBUG=0, RPSA_SECRET_KEY=<long random>, RPSA_ALLOWED_HOSTS=yourdomain.com,
RPSA_CSRF_ORIGINS=https://yourdomain.com ; use HTTPS; run `python manage.py collectstatic`; serve /static/ and /media/
from the web server; back up db.sqlite3 and media/ regularly.

## Niyukti Patra (appointment letter) - separate tab
Main Approver -> top menu **Niyukti Patra**: lists approved applicants. Generate -> choose the police officer title
(Police Adhikshak / Police Ayukt; pre-selected by district: Lucknow, Kanpur Nagar, Varanasi, Agra, Prayagraj,
Ghaziabad, Gautam Buddha Nagar = Ayukt) -> Issue. The applicant then sees "Download Niyukti Patra".
Auto-filled: Ref No. RPSA/UP/R<card no.>/<financial year>, Date (= approval date), name, address, tehsil, district, PIN,
mobile, designation. Everything else is fixed text, as in your Word template.
Signature + muhar image, signatory name/title and letterhead lines: Admin -> Card settings.

## Scrolling notice (सूचना) and contact
The notice bar shows on every page (login/register/dashboards/letters). Edit its text, its direction
(left to right / right to left) and the contact name + phone in Admin -> Card settings. Hover pauses it.

## Excel download (Main Approver dashboard)
Button **Download Excel (all)**: one .xlsx with every applicant - username, name/designation/address in English + Hindi,
district, tehsil, PIN, mobile, status, card no., card date, rejection reason, Niyukti Patra status/ref/police title,
registration date; plus a Summary sheet (totals by status and by district). If you filter the list first (status / district / search),
the same button exports only that filter. Passwords are NOT in the file: Django keeps only a one-way hash,
which cannot be turned back into the password.
