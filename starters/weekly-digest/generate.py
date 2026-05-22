"""
Weekly digest orchestrator — runs Monday morning via cron/launchd.

Pipeline:
  1. Health-check inputs
  2. Compute weekly metrics (compute_metrics.py)
  3. Generate narrative via Claude subprocess (narrate.py)
  4. (Optional) preview pause for manual approval
  5. Send via configured backend (send.py)
  6. Log run outcome

Usage:
    python generate.py                         # generate to file, no send
    python generate.py --send                  # also email (preview + confirm)
    python generate.py --send --force          # skip preview confirmation
    python generate.py --stub                  # stub narrator (no Claude)
    python generate.py --as-of 2026-05-22
"""
from __future__ import annotations

import sys

# Force UTF-8 on stdout/stderr so non-ASCII chars in log lines, narrative
# previews, etc. don't crash on Windows cp1252 consoles. errors="replace"
# substitutes unmappable chars with "?" instead of raising — safe for cron.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

import argparse
import logging
import os
import time
from datetime import date, datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.config import (
    DATA_DIR, OUTPUT_DIR, EMAIL_BACKEND, RECIPIENTS,
    TOP_ACCOUNTS_N, TOP_ACCOUNTS_SELECTOR,
)
from lib.integrations import load_top_heating_accounts
from compute_metrics import compute_weekly_metrics
from narrate import narrate, NarrationError
from send import send, SendError


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("weekly-digest")


# Lock lives inside the client repo so per-client clones don't collide on the
# same machine. Previously used /tmp on POSIX, which would collide across clones.
LOCK_FILE = OUTPUT_DIR.parent.parent / ".weekly-digest.lock"


def health_check_inputs() -> None:
    """Fail fast if required input files are missing or stale."""
    required = ["contacts.csv", "opportunities.csv"]
    for name in required:
        path = DATA_DIR / name
        try:
            stat = path.stat()
        except FileNotFoundError as e:
            raise FileNotFoundError(f"Missing required input: {path}") from e
        age_days = (time.time() - stat.st_mtime) / 86400
        if age_days > 14:
            log.warning(
                f"{path.name} is {age_days:.1f} days old — exports may have stopped."
            )


def acquire_lock() -> bool:
    """
    Atomic file lock via O_EXCL. Two concurrent cron firings can't both pass
    a check-then-create pattern; the previous `Path.exists()` + `touch()`
    sequence had a real TOCTOU race window.
    """
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(LOCK_FILE, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        return True
    except FileExistsError:
        log.error(f"Lock file exists at {LOCK_FILE}. Another instance may be running.")
        return False


def release_lock() -> None:
    LOCK_FILE.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate and (optionally) send the weekly digest")
    parser.add_argument("--send", action="store_true", help="Send the digest via the configured backend")
    parser.add_argument("--force", action="store_true", help="Skip the manual preview confirmation")
    parser.add_argument("--stub", action="store_true", help="Use stub narrator (no Claude required)")
    parser.add_argument("--strict", action="store_true",
                        help="Fail if narrative still has unsourced numbers after retries")
    parser.add_argument("--as-of", type=str, default=None, help="Window end date (YYYY-MM-DD)")
    parser.add_argument("--subject", type=str, default=None, help="Override email subject")
    args = parser.parse_args()

    if not acquire_lock():
        return 2

    try:
        # --- Step 1: health-check inputs ---
        log.info("Step 1: Health-check inputs")
        health_check_inputs()

        # --- Step 2: compute weekly metrics ---
        as_of_date = date.fromisoformat(args.as_of) if args.as_of else date.today()
        log.info(f"Step 2: Compute weekly metrics as-of {as_of_date}")
        metrics = compute_weekly_metrics(as_of_date)
        log.info(f"  Metrics computed: {len(metrics)} rows")

        # --- Step 2b: cross-starter — top heating accounts (if available) ---
        top_accounts = pd.DataFrame()
        if TOP_ACCOUNTS_N and TOP_ACCOUNTS_N > 0:
            log.info(f"Step 2b: Load top {TOP_ACCOUNTS_N} accounts ({TOP_ACCOUNTS_SELECTOR})")
            top_accounts = load_top_heating_accounts(
                n=TOP_ACCOUNTS_N,
                selector=TOP_ACCOUNTS_SELECTOR,
            )
            if top_accounts.empty:
                log.info("  No account-scores artifact found — digest will skip top-accounts section")
            else:
                log.info(f"  Loaded {len(top_accounts)} accounts for the digest")

        # --- Step 3: generate narrative ---
        log.info("Step 3: Generate narrative")
        week_label = f"the week ending {as_of_date.isoformat()}"
        try:
            narrative, unsourced = narrate(
                metrics,
                top_accounts=top_accounts if not top_accounts.empty else None,
                week_label=week_label,
                stub=args.stub,
            )
        except NarrationError as e:
            log.error(f"Narrative generation failed: {e}")
            return 3
        if unsourced:
            log.warning(f"  Narrative has {len(unsourced)} unsourced number(s) after retries: {unsourced}")
            if args.strict:
                log.error("Strict mode set; refusing to ship with unsourced numbers.")
                return 4
        else:
            log.info("  Narrative passed validation cleanly")

        # --- Step 4: save to disk ---
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        output_path = OUTPUT_DIR / f"weekly-digest-{as_of_date.isoformat()}.md"
        output_path.write_text(narrative, encoding="utf-8")
        log.info(f"Step 4: Saved → {output_path}")

        # --- Step 5: preview + send ---
        if args.send:
            if not args.force:
                print("\n=== PREVIEW ===\n")
                print(narrative)
                print("\n=== END PREVIEW ===\n")
                print(
                    f"Backend: {EMAIL_BACKEND}; "
                    f"Recipients: {RECIPIENTS or '(none configured)'}"
                )
                response = input("Send this digest? [y/N]: ").strip().lower()
                if response != "y":
                    log.info("Send aborted by analyst.")
                    return 0

            subject = args.subject or f"Marketing Weekly — {as_of_date.isoformat()}"
            log.info(f"Step 5: Send via {EMAIL_BACKEND}")
            try:
                result = send(subject, narrative)
                log.info(f"  Sent: {result}")
            except SendError as e:
                log.error(f"Send failed: {e}")
                return 5

        log.info("Done.")
        return 0

    except Exception as e:
        log.exception(f"Pipeline failed: {e}")
        return 99
    finally:
        release_lock()


if __name__ == "__main__":
    sys.exit(main())
