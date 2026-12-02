# BANVO — Same-Day Change Request: Gift Orders

**Status:** Implemented in the provided code package; local pytest and remote CI results must be verified by the team.

**Team:** Veronica Paola Hinojosa Ferado; Nathalie Marin Lopez; Braulio Milanes Loza; Oswaldo Oseguera Sandoval; Andres Alfonso Olvera Gonzalez.

**Public team repository (confirm before submission):** https://github.com/Vick-1973/commerce-evolution-starter-marin-hinojosa-oseguera-olvera-milanes

## Requirement and behavior

The web checkout offers an optional **This order is a gift** checkbox and an optional gift message of at most **200 characters**. A saved order includes `is_gift` and `gift_message`. The confirmation page and order history identify gift orders and display a supplied message. Regular orders have `is_gift = false` and an empty message.

Marketplace requests keep the existing contract: the API sends no gift fields, and `save_order()` defaults to regular-order metadata. The external payment contract, idempotency fingerprint, SKU pricing, inventory updates and fulfillment Strategies are unchanged.

## Smallest design response

| Responsibility | Change |
| --- | --- |
| `models.py`, `db.py` | Two new order columns; additive migration defaults keep older orders regular. |
| `ordering.py` | One `normalize_gift_details()` validation function; `save_order()` accepts optional keyword-only gift metadata. |
| `routes/checkout.py` | Reads web form fields and validates **before** charging. |
| `templates/checkout.html` | Checkbox, optional textarea and HTML `maxlength=200`. |
| `templates/order_confirmation.html`, `templates/orders.html` | Gift label and optional message, automatically escaped by Jinja. |
| `scripts/inspect_persistence.py` | Adds gift columns to read-only evidence query. |
| `routes/marketplace.py`, `fulfillment.py`, `payments.py` | **No change required.** Existing behavior retained. |

**Dependency direction:** `checkout` -> `ordering.normalize_gift_details` and `ordering.save_order` -> `Order`. The database model contains state, not presentation rules. Marketplace invokes the same `save_order` with default metadata.

**Why no new pattern?** Gift metadata is a boolean and an optional message, not a family of interchangeable algorithms. Adding Strategy, Decorator or a service hierarchy for this feature would increase coupling and complexity without removing real design pressure.

## Acceptance and tests

- Gift and regular web purchases succeed; gift fields persist correctly.
- Optional empty message is accepted for gift orders.
- 200 characters accepted; 201 rejected **before** payment and without inventory changes.
- A regular order never stores stray gift text.
- Order confirmation and history display gift labels and message; HTML is escaped.
- Legacy SQLite rows migrate to `is_gift=0`, `gift_message=''` without resetting the database.
- Marketplace orders remain regular, avoid duplicate orders on retry and never charge `FakePaymentProcessor`.
- Existing `pytest` and GitHub Actions checks must stay green on the team's `main`.

Run from the repo root:

```powershell
python -m pytest -v tests/test_gift_migration.py tests/test_gift_core.py tests/test_gift_checkout.py tests/test_gift_views.py tests/test_gift_regression.py
python -m pytest -v
python seed.py
flask --app store run --debug
python scripts/inspect_persistence.py
```

Record actual output and GitHub Actions success. Do not claim green CI from local syntax checks.

## Trade-off / limitation

The checkout redirects to a fresh GET on validation errors; previously entered form data (including gift text) is not restored. This preserves existing web-flow behavior and avoids introducing a form-state abstraction during the timed change. A production application could improve form re-population and add stricter customer/order authorization.

## Course material applied

- **08 — Cohesion, Coupling & Information Hiding:** keep gift validation in shared ordering and transport controls in the web boundary.
- **12 — Refactoring Techniques:** only touch the boundaries affected by the new requirement; avoid unrelated cleanup.
- **13 — Testing & Testability:** focused unit-style validation tests plus checkout, migration, rendering and marketplace regressions.
- **20 — Patterns in Practice:** respond to actual design pressure, not to the availability of a pattern.

## Meaningful AI use

AI assisted with reviewing the current BANVO modules and focused test. Everything was reviewed beforehand and analyzed before being implemented.
