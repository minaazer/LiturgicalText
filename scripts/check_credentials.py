#!/usr/bin/env python3
"""Reject private keys and Google service-account key files without printing secrets."""
import argparse
import re
import subprocess
import sys

PRIVATE_KEY = re.compile(rb"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----")
BLOCKED_BLOBS = {"4c0f1c0dd16cfc7f8eb5ff5e40148b3c07edafea"}


def git(*args):
    return subprocess.check_output(["git", *args])


def objects(revisions):
    result = {}
    for line in git("rev-list", "--objects", *revisions).decode("utf-8", "replace").splitlines():
        oid, _, path = line.partition(" ")
        result.setdefault(oid, path)
    return result


def scan(candidates):
    rejected = []
    proc = subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for oid, path in candidates.items():
            proc.stdin.write((oid + "\n").encode())
            proc.stdin.flush()
            header = proc.stdout.readline().split()
            if len(header) != 3:
                raise RuntimeError("Cannot inspect staged/history object")
            size = int(header[2])
            data = proc.stdout.read(size)
            proc.stdout.read(1)
            if header[1] != b"blob":
                continue
            service_key = (re.search(rb'"type"\s*:\s*"service_account"', data)
                           and re.search(rb'"private_key"\s*:\s*"[^"\s]', data))
            if oid in BLOCKED_BLOBS or PRIVATE_KEY.search(data) or service_key:
                rejected.append(path or oid)
    finally:
        proc.stdin.close()
        proc.stdout.close()
        proc.wait()
    if rejected:
        print("BLOCKED: private credential material detected in these files/objects:", file=sys.stderr)
        for path in rejected:
            print("  " + path, file=sys.stderr)
        print("Keep keys outside Git. Revoke exposed credentials; do not bypass this check.", file=sys.stderr)
        return 1
    print("Credential guard passed.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true")
    parser.add_argument("--pre-push", action="store_true")
    parser.add_argument("--all-history", action="store_true")
    args = parser.parse_args()
    if args.staged:
        paths = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split(b"\0")
        candidates = {}
        for raw in filter(None, paths):
            path = raw.decode("utf-8", "surrogateescape")
            oid = git("rev-parse", ":" + path).decode().strip()
            candidates[oid] = path
    elif args.pre_push:
        tips = {line.split()[1] for line in sys.stdin if line.strip()}
        tips = {oid for oid in tips if set(oid) != {"0"}}
        candidates = objects(sorted(tips)) if tips else {}
    else:
        candidates = objects(["--all"] if args.all_history else ["HEAD"])
    return scan(candidates)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        print("Credential guard could not complete: " + type(error).__name__, file=sys.stderr)
        sys.exit(1)
