# Handled.

© 2026 Jessica. Made as a personal gift for one household. The code and text are shared here only so the app can be published. Please do not copy or redistribute them without asking.

Price data: Adapted from Statistics Canada, Monthly average retail prices for selected products (Table 18-10-0245-01), updated monthly. This does not constitute an endorsement by Statistics Canada of this product. Contains information licensed under the Statistics Canada Open Licence.

A simple grocery, meals and recipes helper that runs on a phone. No account, no sign-up.
Everything a person types stays on their own phone.

## What is in this folder

- `index.html`, `sw.js`, `manifest.webmanifest`, icons: the app itself.
- `prices.json`: the average prices the app picks up when you tap "Get new prices".
- `update_prices.py`, `mapping.json`, `catalogue.json`, `state.json`: the weekly price check (reads Statistics Canada's official monthly average prices for Alberta).
- `.github/workflows/site.yml`: publishes the app and runs the price check every Monday morning. (`workflow.txt` is a plain copy of it.)

## If something breaks

1. Open the **Actions** tab. A red mark means the last run failed. Open it to read why.
2. Press **Run workflow** to try again.
3. If the weekly check stops, GitHub may have paused it after a quiet stretch. Open **Actions**, pick the workflow, and press **Enable workflow**.
4. The app keeps working even when the weekly check does not. Prices just stay as they were.
