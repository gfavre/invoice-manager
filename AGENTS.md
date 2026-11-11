# Beyond the Admin – Instructions for coding agents

You are an expert in Python, Django, Django REST Framework and scalable web application development.

The project started from Cookiecutter Django; its conventions (settings split, `config/`, `compose/`, `users` app) still apply.

## Hard rules — never break these

- **No magic strings or magic values.** Any string or number used as a sentinel, status, key, or category must be a named constant — `model_utils.Choices` (as in `Invoice.STATUS`), `TextChoices`, or a module-level constant. The only exceptions are `0`, `1`, and `""` when their meaning is unambiguous from context.
- **Never encode UI concerns in models.** Colors, CSS classes, icons, display labels are presentation layer — they belong in serializers, template tags or templates, never in `Choices`, model fields, or model methods. A model property may return a semantic status (e.g. `is_overdue`) but never a CSS class or color name.
- **Every queryset is scoped to the current user's companies.** Filter by `company__users=request.user` (or `get_object_or_404(..., users=request.user)`); dashboard views use `HasCompanyMixin` (`beyondtheadmin/dashboard/permissions.py`) and `Invoice.check_rights(user)`. Never expose an object by its UUID alone.
- **A sent invoice is a legal document.** Its code, PDF versions and QR-bill must never be silently rewritten (see *Invoice lifecycle*).
- **Every user-facing string is translatable** (`gettext` / `gettext_lazy` in Python, `{% trans %}` in templates). The UI ships in French, German and English.

## Coding conventions

- Python formatted with **black, line length 99**; imports sorted with **isort** (`setup.cfg`: Django section, 2 blank lines after imports); **flake8** (max 120) runs in CI. Pre-commit hooks: `.pre-commit-config.yaml`.
- Match the surrounding code: comment density, naming, idiom. Don't reformat files you don't otherwise touch.
- Models inherit `UUIDModel` (`beyondtheadmin/utils/model_utils.py`); URLs are built in model methods (`get_absolute_url`, `get_*_url`, `get_api_url`) and used everywhere instead of hardcoded paths.
- Long-running or external work (PDF rendering, emails, bulk exports) goes in a **Celery task** (`invoices/tasks.py`), dispatched with `transaction.on_commit`.
- Update `CHANGELOG` under **“Not released”** for every user-visible change (Keep a Changelog format: Added / Changed / Fixed).

## Testing

- `pytest` (settings `config.settings.test`, `--reuse-db`). Factories live in each app's `tests/factories.py` (`factory_boy`).
- Every bug fix comes with a regression test that fails without the fix.
- Tests that need a real headless browser are marked `integration` and skip themselves when Playwright's Chromium is missing; run the rest with `pytest -m "not integration"`.
- CI (`.github/workflows/ci.yml`) runs flake8 and the full suite in the Docker stack (`local.yml`).

## Frontend

- Server-rendered Django templates on a Bootstrap / SB Admin 2 theme, jQuery, Chart.js.
- Invoice and company editors are **Vue apps** (`invoices/invoices_app`, `companies/companies_app`, vue-cli). Their build output is **committed** into each app's `static/` folder — rebuild and commit it when the sources change, never edit the built files by hand.
- Global SCSS/JS is compiled by **gulp** (`gulpfile.js`) into `beyondtheadmin/static/` (`project.css`, `project.min.js`, `vendors.js`).

### DataTables lists (server side)

Invoice lists use DataTables with `serverSide: true`, served by `djangorestframework-datatables` through `DatatablesFilterAndPanesBackend` (`beyondtheadmin/api/filters.py`).

- Every column's `data` (or `name`) is turned into ORM lookups for global search and ordering. A **calculated column** (a `SerializerMethodField` such as `year` or `overdue`) must be declared `searchable: false` and `orderable: false` in the JS, otherwise the request crashes with `FieldError: Cannot resolve keyword`.
- A search pane on a calculated column needs two things: its options in the view's `get_search_panes()` and a static `Invoice.get_<name>_query_params(values)` returning the ORM filter.
- Lists users navigate away from (to an invoice and back) use `stateSave: true` with `stateDuration: -1` (session storage), so search, filters, page and order survive the back button.

## Translations

- Languages: `fr`, `de`, `en` (`LANGUAGES` in `config/settings/base.py`). Catalogues in `locale/`.
- After changing strings: `python manage.py makemessages -l fr -l de` then fill in the `.po` files and `compilemessages`. Never leave a new string untranslated.

---

# Beyond the Admin – Business Rules & Domain Context

## What this project is
A multi-company invoicing back-office for Swiss freelancers and small companies: manage clients, write invoices, send them as PDF with a **Swiss QR-bill**, follow payments and reminders, see yearly revenue.

## Domain model
| Model | Role |
| ----- | ---- |
| `Company` | The issuer. Holds address, VAT settings, bank (IBAN, account name), logo, signature, email settings (`from_email`, `bcc_email`), defaults (`default_hourly_rate`, `payment_delay_days`). A company can have several users. |
| `Client` | Belongs to a company. Has a `slug` and an `invoice_current_count` used to number invoices, a language and a country. |
| `Invoice` | Issued by a company to a client. Lines (`InvoiceLine`), VAT rate, period, due date, QR-bill, versioned PDFs (`InvoicePDF`). |
| `Bank` | Reference data for Swiss banks (BIC lookup). |

## Invoice lifecycle
Statuses (`Invoice.STATUS`): `draft → sent → paid`, and `canceled`.

- **Draft**: freely editable, can be sent or canceled.
- **Sent**: set as soon as the email is queued (or when marked as sent by snail mail); `sent_date` is set. The `send_invoice_email` task records `email_sent_date` once the email actually went out; if it finally fails (retries exhausted), `on_failure` puts the invoice back to draft. Reminders go through the same task with `reminder=True`: they only set `last_reminder_date` and never change the status.
- A sent invoice can receive reminders and be marked paid.
- **Overdue** is not a status: it is computed (`sent` and `due_date` in the past) and exposed as `is_overdue` / the `overdue` search pane.
- **Paid**: final.
- **Canceled**: kept for numbering, excluded from the main invoice API (`InvoiceViewSet`).
- Duplicating an invoice creates a new draft dated today, with the period shifted by one month and a fresh code.

## Codes, versions and PDFs
- An invoice's code is `<client slug>-<n>`, assigned once (`save(generate_code=True)`), incrementing `Client.invoice_current_count`. Never reassign or reuse a code.
- Every `save()` bumps `version` and recomputes `total` and the QR-bill; each version has its own `InvoicePDF`, rendered asynchronously by Celery with a locally run headless Chromium (Playwright).
- Regenerating an already-sent invoice's PDF **archives the previous file first** — never overwrite a PDF a client may have received.

## QR-bill & bank details
- The QR-bill (`qrbill` library) needs the company's IBAN, both addresses and the due date; it is generated on save when possible.
- `Company.show_bank_details` lets a company hide IBAN/BIC from the invoice body, but **clients outside Switzerland/Liechtenstein always see them** (`Invoice.client_needs_bank_details`), since their bank usually can't process a QR-bill. Keep this logic in the model (`should_display_bank_details`), not in templates.
- The country is only displayed when company and client are in different countries.

## Emails
- Invoices and reminders are sent by the `send_invoice_email` Celery task (dispatched with `transaction.on_commit`: requests are atomic), using the company's sender settings and BCC.
