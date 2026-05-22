"""
Email delivery for the weekly digest.

Three backends (selected via WEEKLY_DIGEST_BACKEND env var or config):
  - "file"   — writes to disk only. Safest default. No external deps.
  - "resend" — HTTP API. Set RESEND_API_KEY in env.
  - "smtp"   — stdlib smtplib. Set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD.

Standalone usage:
    python send.py --subject "Weekly digest" --body-file digest.md
    python send.py --subject "Weekly digest" --body-file digest.md --backend resend
    python send.py --subject "Test" --body "Hi"
"""
from __future__ import annotations

import sys

# Force UTF-8 on stdout/stderr so non-ASCII chars in body or recipient
# strings don't crash on Windows cp1252 consoles. errors="replace"
# substitutes unmappable chars with "?" instead of raising.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

import argparse
import os
import smtplib
from datetime import date
from email.mime.text import MIMEText
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.config import (
    EMAIL_BACKEND, RECIPIENTS, SENDER_EMAIL, OUTPUT_DIR,
)


class SendError(RuntimeError):
    """Raised on email delivery failure."""


# ----------------------------------------------------------------------------
# Backends
# ----------------------------------------------------------------------------

def send_file(subject: str, body: str, to: list[str]) -> dict:
    """Write the digest to disk under OUTPUT_DIR. Does not actually email."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    safe_subject = "".join(c if c.isalnum() or c in "-_ " else "_" for c in subject)[:60].strip()
    fname = f"{date.today().isoformat()}-{safe_subject.replace(' ', '-') or 'digest'}.md"
    out_path = OUTPUT_DIR / fname

    header = (
        f"---\n"
        f"to: {', '.join(to) if to else '(no recipients configured)'}\n"
        f"from: {SENDER_EMAIL}\n"
        f"subject: {subject}\n"
        f"date: {date.today().isoformat()}\n"
        f"---\n\n"
    )
    out_path.write_text(header + body, encoding="utf-8")
    return {"backend": "file", "path": str(out_path), "to": to}


def send_resend(subject: str, body: str, to: list[str]) -> dict:
    try:
        import requests
    except ImportError as e:
        raise SendError(
            "The `requests` package is required for the Resend backend. "
            "Install via `pip install requests` or `uv add requests`."
        ) from e

    api_key = os.environ.get("RESEND_API_KEY")
    if not api_key:
        raise SendError("RESEND_API_KEY environment variable is not set")
    if not to:
        raise SendError("No recipients configured. Set WEEKLY_DIGEST_RECIPIENTS env var.")

    response = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {api_key}"},
        json={"from": SENDER_EMAIL, "to": to, "subject": subject, "text": body},
        timeout=30,
    )
    if response.status_code >= 400:
        raise SendError(f"Resend API error {response.status_code}: {response.text}")
    return {"backend": "resend", "response": response.json(), "to": to}


def send_smtp(subject: str, body: str, to: list[str]) -> dict:
    host = os.environ.get("SMTP_HOST")
    port = int(os.environ.get("SMTP_PORT", "465"))
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASSWORD")
    if not all([host, user, password]):
        raise SendError(
            "SMTP backend requires SMTP_HOST, SMTP_USER, SMTP_PASSWORD env vars (SMTP_PORT optional)"
        )
    if not to:
        raise SendError("No recipients configured. Set WEEKLY_DIGEST_RECIPIENTS env var.")

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = SENDER_EMAIL
    msg["To"] = ", ".join(to)

    try:
        with smtplib.SMTP_SSL(host, port, timeout=30) as server:
            server.login(user, password)
            server.send_message(msg)
    except smtplib.SMTPException as e:
        raise SendError(f"SMTP error: {e}") from e
    return {"backend": "smtp", "host": host, "to": to}


BACKENDS = {
    "file": send_file,
    "resend": send_resend,
    "smtp": send_smtp,
}


def send(subject: str, body: str, to: list[str] | None = None, backend: str | None = None) -> dict:
    """
    Send a digest via the configured backend. Returns metadata dict.
    """
    backend = backend or EMAIL_BACKEND
    recipients = to if to is not None else RECIPIENTS

    if backend not in BACKENDS:
        raise SendError(f"Unknown backend: {backend!r}. Valid: {list(BACKENDS)}")

    return BACKENDS[backend](subject, body, recipients)


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Send a digest via the configured email backend")
    parser.add_argument("--subject", type=str, required=True)
    parser.add_argument("--body", type=str, default=None, help="Inline body text")
    parser.add_argument("--body-file", type=str, default=None, help="Path to body file (markdown)")
    parser.add_argument("--to", type=str, default=None,
                        help="Comma-separated recipient list (overrides config)")
    parser.add_argument("--backend", type=str, default=None,
                        choices=list(BACKENDS),
                        help=f"Override backend (default: {EMAIL_BACKEND})")
    args = parser.parse_args()

    if not args.body and not args.body_file:
        parser.error("Provide --body or --body-file")

    body = args.body if args.body else Path(args.body_file).read_text(encoding="utf-8")
    recipients = (
        [r.strip() for r in args.to.split(",") if r.strip()] if args.to else None
    )

    try:
        result = send(args.subject, body, to=recipients, backend=args.backend)
    except SendError as e:
        print(f"SEND FAILED: {e}", file=sys.stderr)
        return 1

    print(f"Sent via {result['backend']} to {result['to']}")
    if "path" in result:
        print(f"Saved to: {result['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
