"""Verify a Tropa v1 handoff and its NEXUS compatibility declarations."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

ENVELOPE_LIMIT = 8192
ARTIFACT_LIMIT = 1024 * 1024
ARTIFACT_NAMES = {"adapter", "compatibility-matrix"}
STATUSES = {"S", "P", "N", "U", "A"}
IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
VERSION = re.compile(r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}")


def read_local(path: Path, label: str, limit: int) -> bytes:
    flags = (os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
             | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        expected = path.lstat()
        reparse = getattr(expected, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        if not stat.S_ISREG(expected.st_mode) or reparse:
            raise ValueError(f"{label}: regular or readable file required")
        fd = os.open(path, flags)
        try:
            opened = os.fstat(fd)
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(expected, opened):
                raise ValueError(f"{label}: regular or readable file required")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                data = stream.read(limit + 1)
        finally:
            os.close(fd)
    except OSError as exc:
        raise ValueError(f"{label}: regular or readable file required") from exc
    if len(data) > limit:
        raise ValueError(f"{label}: size exceeds limit")
    return data


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def parse_object(data: bytes, label: str, fields: set[str]) -> dict:
    try:
        value = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{label}: invalid JSON") from exc
    if not isinstance(value, dict) or value.keys() != fields:
        raise ValueError(f"{label}: unexpected JSON fields")
    return value


def verify_envelope(path: Path, revision: str) -> dict[str, str]:
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("expected revision must be a full lowercase Git SHA")
    envelope = parse_object(read_local(path, "envelope", ENVELOPE_LIMIT), "envelope", {
        "contract_version", "source", "source_revision", "target", "status", "artifacts",
    })
    if (type(envelope["contract_version"]) is not int or envelope["contract_version"] != 1
            or envelope["source"] != "tropa-scientific-skills"
            or envelope["target"] != "nexus-agent-engineering-academy"
            or envelope["status"] != "prepared"):
        raise ValueError("envelope: incompatible contract, source, target or status")
    if envelope["source_revision"] != revision:
        raise ValueError("envelope: source revision mismatch")
    digests = envelope["artifacts"]
    if not isinstance(digests, dict) or digests.keys() != ARTIFACT_NAMES or any(
        not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
        for digest in digests.values()
    ):
        raise ValueError("envelope: invalid artifact digests")
    return digests


def read_artifact(path: Path, name: str, digest: str) -> dict:
    data = read_local(path, name, ARTIFACT_LIMIT)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{name}: SHA-256 mismatch")
    return parse_object(data, name, {"schema", "adapter_id", "adapter_version", "capabilities"})


def validate_compatibility(adapter: dict, matrix: dict, required: list[str]) -> dict[str, str]:
    if adapter["schema"] != "nexus.adapter.v1" or matrix["schema"] != "nexus.compatibility-matrix.v1":
        raise ValueError("unsupported adapter or compatibility schema")
    adapter_id, version = adapter["adapter_id"], adapter["adapter_version"]
    if (not isinstance(adapter_id, str) or not IDENTIFIER.fullmatch(adapter_id)
            or not isinstance(version, str) or not VERSION.fullmatch(version)):
        raise ValueError("adapter: invalid identity or version")
    if matrix["adapter_id"] != adapter_id or matrix["adapter_version"] != version:
        raise ValueError("compatibility-matrix: adapter identity or version mismatch")

    names = adapter["capabilities"]
    if (not isinstance(names, list) or not 1 <= len(names) <= 64
            or any(not isinstance(name, str) or not IDENTIFIER.fullmatch(name) for name in names)
            or len(set(names)) != len(names)):
        raise ValueError("adapter: invalid capabilities")
    rows = matrix["capabilities"]
    if not isinstance(rows, dict) or rows.keys() != set(names):
        raise ValueError("compatibility-matrix: capability set mismatch")

    statuses = {}
    for name, row in rows.items():
        if not isinstance(row, dict) or "status" not in row or row.keys() - {"status", "evidence"}:
            raise ValueError("compatibility-matrix: invalid row")
        status = row["status"]
        if not isinstance(status, str) or status not in STATUSES:
            raise ValueError("compatibility-matrix: invalid status")
        evidence = row.get("evidence", "")
        if not isinstance(evidence, str) or len(evidence) > 2048:
            raise ValueError("compatibility-matrix: invalid evidence reference")
        if status != "U" and not evidence.strip():
            raise ValueError("compatibility-matrix: evidence required for declared status")
        statuses[name] = status
    if any(statuses.get(name) != "S" for name in required):
        raise ValueError("required capability not supported")
    return statuses


def consume(envelope: Path, adapter_path: Path, matrix_path: Path, revision: str, required: list[str]) -> dict:
    digests = verify_envelope(envelope, revision)
    adapter = read_artifact(adapter_path, "adapter", digests["adapter"])
    matrix = read_artifact(matrix_path, "compatibility-matrix", digests["compatibility-matrix"])
    statuses = validate_compatibility(adapter, matrix, required)
    return {
        "status": "verified",
        "source_revision": revision,
        "artifacts": digests,
        "adapter_id": adapter["adapter_id"],
        "adapter_version": adapter["adapter_version"],
        "capabilities": statuses,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("envelope", "adapter", "compatibility-matrix"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--expected-revision", required=True)
    parser.add_argument("--require-capability", action="append", default=[])
    args = parser.parse_args()
    try:
        receipt = consume(
            args.envelope, args.adapter, args.compatibility_matrix,
            args.expected_revision, args.require_capability,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(receipt, ensure_ascii=True, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
