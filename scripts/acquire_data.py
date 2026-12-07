"""Stage 1 - Acquire raw data and verify integrity with SHA-256.

For every source listed in the manifest (data/raw/sources.json):
  * if the file is missing from data/raw/, download it from its download_urls
    (tried in order; a Box direct-download link can be placed first);
  * compute the file's SHA-256 digest and compare it with the manifest value.

A digest mismatch stops the workflow. A source whose manifest digest is still
empty is reported as UNPINNED; run once with --record to write its digest into
the manifest, then commit the manifest.

Usage:
    python scripts/acquire_data.py <manifest.json> <raw_dir> <report.json> [--record]
Standard library only.
"""
import hashlib
import json
import shutil
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# BLS asks automated clients to send a descriptive User-Agent with contact details.
USER_AGENT = "IS477-course-project/1.0 (University of Illinois; github.com/ginali3-design/IS_477_ARG)"
CHUNK = 1 << 20


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url, target):
    """Stream url to a temporary file, then move it into place (no partial files)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response, \
            tempfile.NamedTemporaryFile(delete=False, dir=target.parent) as tmp:
        shutil.copyfileobj(response, tmp, CHUNK)
    Path(tmp.name).replace(target)


def acquire(source, raw_dir):
    path = raw_dir / source["filename"]
    if path.exists():
        return path, "already present"
    errors = []
    for url in source.get("download_urls", []):
        try:
            print(f"  downloading {source['id']} from {url}")
            download(url, path)
            return path, f"downloaded from {url}"
        except Exception as exc:  # report every failed mirror, then try the next
            errors.append(f"{url}: {exc}")
    raise SystemExit(
        f"Could not obtain {source['filename']}.\n  " + "\n  ".join(errors) +
        f"\nDownload it manually from {source['landing_page']} and save it as {path}."
    )


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    record = "--record" in sys.argv
    if len(args) != 3:
        raise SystemExit("Usage: python scripts/acquire_data.py <manifest.json> <raw_dir> <report.json> [--record]")
    manifest_path, raw_dir, report_path = map(Path, args)
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    results, failed, manifest_changed = [], [], False
    for source in manifest["sources"]:
        path, how = acquire(source, raw_dir)
        actual = sha256_of(path)
        expected = source.get("sha256", "").lower()
        if not expected:
            if record:
                source["sha256"] = actual
                manifest_changed = True
                status = "RECORDED"
            else:
                status = "UNPINNED"
        elif actual == expected:
            status = "OK"
        else:
            status = "MISMATCH"
            failed.append(source["filename"])
        results.append({"id": source["id"], "file": str(path), "bytes": path.stat().st_size,
                        "acquired": how, "expected_sha256": expected or None,
                        "actual_sha256": actual, "status": status})
        print(f"{status:9s} {source['filename']}  sha256={actual}")

    if manifest_changed:
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Recorded new digests in {manifest_path}; commit this file.")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps({
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "all_verified": not failed and all(r["status"] in ("OK", "RECORDED") for r in results),
        "files": results}, indent=2) + "\n", encoding="utf-8")

    if failed:
        raise SystemExit(f"SHA-256 mismatch for: {', '.join(failed)}. The file differs from the version we analysed.")
    if any(r["status"] == "UNPINNED" for r in results):
        print("WARNING: at least one file has no recorded digest. Run with --record once and commit data/raw/sources.json.")


if __name__ == "__main__":
    main()
