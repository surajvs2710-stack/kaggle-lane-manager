"""Generic Kaggle lane manager.

Manages named private script kernels ("lanes") on the caller's own Kaggle
account. No account identities or credentials are stored in this code:
the username and key come from the environment, and every command is a
dry-run unless --execute is passed.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API_BASE = "https://www.kaggle.com/api/v1"
TERMINAL_STATES = {"complete", "error", "cancelacknowledged"}


def full_slug(username: str, slug: str) -> str:
    """Return '<username>/<slug>'; the API rejects bare slugs."""
    slug = slug.strip().strip("/")
    if "/" in slug:
        owner, _, name = slug.partition("/")
        if owner != username:
            raise ValueError("slug owner must match KAGGLE_USERNAME")
        return f"{owner}/{name}"
    if not slug:
        raise ValueError("empty slug")
    return f"{username}/{slug}"


def push_payload(username: str, slug: str, code: str, gpu: bool = False,
                 timeout_seconds: int = 600) -> dict:
    payload = {
        "slug": full_slug(username, slug),
        "newTitle": slug.replace("-", " ").title(),
        "text": code,
        "language": "python",
        "kernelType": "script",
        "isPrivate": True,
        "enableGpu": bool(gpu),
        "enableInternet": False,
        "sessionTimeoutSeconds": int(timeout_seconds),
    }
    if gpu:
        payload["machineShape"] = "NvidiaTeslaT4"
    return payload


def status_path(username: str, slug: str) -> str:
    q = urllib.parse.urlencode(
        {"userName": username, "kernelSlug": full_slug(username, slug).split("/", 1)[1]})
    return f"/kernels/status?{q}"


def output_path(username: str, slug: str) -> str:
    q = urllib.parse.urlencode(
        {"userName": username, "kernelSlug": full_slug(username, slug).split("/", 1)[1]})
    return f"/kernels/output?{q}"


def is_terminal(status: str | None) -> bool:
    return bool(status) and status.strip().lower() in TERMINAL_STATES


class KaggleClient:
    """Minimal client; transport is injectable for tests."""

    def __init__(self, username: str, key: str | None = None, transport=None):
        self.username = username
        self._key = key
        self._transport = transport or self._http

    def _http(self, method: str, path: str, payload: dict | None = None):
        if not self._key:
            raise RuntimeError("KAGGLE_KEY is not set in the environment")
        auth = base64.b64encode(f"{self.username}:{self._key}".encode()).decode()
        req = urllib.request.Request(
            API_BASE + path,
            method=method,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": f"Basic {auth}",
                     "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310 (fixed host)
            return resp.status, json.loads(resp.read().decode() or "{}")

    def push(self, slug: str, code: str, gpu: bool = False):
        return self._transport("POST", "/kernels/push",
                               push_payload(self.username, slug, code, gpu))

    def status(self, slug: str):
        return self._transport("GET", status_path(self.username, slug))

    def output(self, slug: str):
        return self._transport("GET", output_path(self.username, slug))

    def wait(self, slug: str, poll_seconds: int = 15, max_polls: int = 40,
             sleep=time.sleep) -> str:
        """Poll until a terminal state; bounded so sessions never hang."""
        last = None
        for _ in range(max_polls):
            _, data = self.status(slug)
            last = (data or {}).get("status") if isinstance(data, dict) else None
            if is_terminal(last):
                return last
            sleep(poll_seconds)
        raise TimeoutError(f"lane {slug} not terminal after {max_polls} polls (last={last})")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Manage private Kaggle script-kernel lanes")
    ap.add_argument("command", choices=["push", "status", "output"])
    ap.add_argument("--slug", required=True, help="lane slug, e.g. lane-1")
    ap.add_argument("--code-file", help="Python file to push (push only)")
    ap.add_argument("--gpu", action="store_true", help="request a GPU machine shape")
    ap.add_argument("--execute", action="store_true",
                    help="actually call the API (default: dry-run preview)")
    args = ap.parse_args(argv)

    username = os.environ.get("KAGGLE_USERNAME", "<your-username>")
    if args.command == "push":
        if not args.code_file:
            ap.error("push requires --code-file")
        code = open(args.code_file, encoding="utf-8").read()
        preview = push_payload(username, args.slug, code, args.gpu)
        preview["text"] = f"<{len(code)} chars from {args.code_file}>"
        print(json.dumps({"POST /kernels/push": preview}, indent=2))
    elif args.command == "status":
        print("GET", status_path(username, args.slug))
    else:
        print("GET", output_path(username, args.slug))

    if not args.execute:
        print("dry-run: no network call made (pass --execute to run)")
        return 0
    if username == "<your-username>":
        print("set KAGGLE_USERNAME first", file=sys.stderr)
        return 2
    client = KaggleClient(username, os.environ.get("KAGGLE_KEY"))
    if args.command == "push":
        code = open(args.code_file, encoding="utf-8").read()
        print(client.push(args.slug, code, args.gpu))
        print("final status:", client.wait(args.slug))
    elif args.command == "status":
        print(client.status(args.slug))
    else:
        print(client.output(args.slug))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
