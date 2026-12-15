# ATLAS V2 — Hourly paper trading

## Files
- `app.py`: Streamlit dashboard.
- `worker.py`: hourly market scan and simulated trading worker.
- `.github/workflows/hourly-paper-trading.yml`: hourly GitHub Actions schedule.
- `data/state.json`: persistent virtual account state and trade history.

## Install the upgrade
1. Replace the repository's `app.py` and `requirements.txt` with these versions.
2. Add `worker.py`, `data/state.json`, and `.github/workflows/hourly-paper-trading.yml`.
3. In GitHub, open Settings → Actions → General → Workflow permissions and allow read/write access to repository contents.
4. Open Actions → Hourly paper trader → Run workflow to start the first scan.
5. Check that the run succeeds and updates `data/state.json`.
6. Streamlit should pick up the changed `app.py`; if needed, use Manage app → Reboot.

## Schedule
Cron `17 * * * *` runs once per hour at minute 17 UTC. GitHub may delay scheduled jobs; it is not an exact real-time scheduler. Scheduled workflows run from the default branch.

## Safety and limitations
Paper trading only: no broker API, real orders, account credentials, deposits or withdrawals.
The worker checks stop-loss/take-profit only during hourly scans; prices can pass those levels between checks.
Yahoo Finance data can be delayed, incomplete or unavailable. Strategy is educational, not validated as profitable. Spreads, slippage, fees, taxes, liquidity and market gaps are not fully modeled.
The workflow commits virtual state to this public repository. Do not put secrets or personal data in `state.json`.
Pause it from GitHub → Actions → Hourly paper trader → menu → Disable workflow.
