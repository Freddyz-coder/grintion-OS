from __future__ import annotations

import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
GARB = REPO_ROOT / "bin" / "garb"


def run(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        [sys.executable, str(GARB), "--backend", "native", "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"garb {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}")
    return result


def write_package(
    src: Path,
    name: str,
    version: str = "1.0.0",
    deps: list[str] | None = None,
    files: dict[str, str] | None = None,
) -> None:
    package = src / name
    (package / "root" / "usr" / "share" / name).mkdir(parents=True, exist_ok=True)
    (package / "root" / "usr" / "share" / name / "data.txt").write_text(f"{name}-{version}\n")
    for rel, content in (files or {}).items():
        path = package / "root" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    manifest = [
        "[package]",
        f'name = "{name}"',
        f'version = "{version}"',
        "release = 1",
        f'description = "{name} test package"',
        'arch = ["x86_64"]',
    ]
    if deps:
        manifest += ["", "[dependencies]", f"runtime = {json.dumps(deps)}"]
    (package / "Garbfile").write_text("\n".join(manifest) + "\n")


def sign_index(repo: Path, keys: Path) -> None:
    subprocess.run(
        [sys.executable, str(GARB), "sign-index", str(repo / "index.json"),
         "--key", str(keys / "private.pem")],
        check=True,
        capture_output=True,
    )


@pytest.fixture()
def environment(tmp_path: Path) -> dict:
    src = tmp_path / "src"
    repo = tmp_path / "repo"
    keys = tmp_path / "keys"
    root = tmp_path / "root"
    src.mkdir()
    source = tmp_path / "repo-src"
    source.mkdir()
    write_package(source, "libfoo")
    write_package(source, "app", deps=["libfoo"], files={"usr/bin/app": "app-v1\n"})
    (source / "app" / "root" / "usr" / "bin" / "app").chmod(0o755)
    subprocess.run([sys.executable, str(GARB), "keygen", str(keys)], check=True, capture_output=True)
    subprocess.run(
        [sys.executable, str(GARB), "repo-build", str(source), str(repo)],
        check=True, capture_output=True,
    )
    subprocess.run(
        [sys.executable, str(GARB), "repo-index", str(repo), "--key", str(keys / "private.pem")],
        check=True, capture_output=True,
    )
    (root / "etc/garb/repos.d").mkdir(parents=True)
    (root / "etc/garb/keys").mkdir(parents=True)
    (root / "etc/garb/repos.d/demo.conf").write_text(f"url={repo}\n")
    shutil.copy(keys / "public.pem", root / "etc/garb/keys/demo.pub")
    run(root, "update")
    return {
        "src": source,
        "repo": repo,
        "keys": keys,
        "root": root,
    }


def test_cached_expired_index_is_rejected_on_load(environment: dict) -> None:
    import time

    repo = environment["repo"]
    cache = environment["root"] / "var/cache/garb/repos/demo"
    index = json.loads((repo / "index.json").read_text())
    index["expires"] = int(time.time()) - 60
    (repo / "index.json").write_text(json.dumps(index))
    sign_index(repo, environment["keys"])
    shutil.copy(repo / "index.json", cache / "index.json")
    shutil.copy(repo / "index.json.sig", cache / "index.json.sig")

    result = run(environment["root"], "list", "--available", check=False)
    assert result.returncode != 0
    assert "expired" in result.stderr.lower()


def test_bad_second_archive_does_not_install_the_first_package(environment: dict, tmp_path: Path) -> None:
    # app is a repository package; the second archive is local and its payload
    # does not match its metadata. Staging must reject the whole plan before
    # libfoo or app is committed.
    payload = b"evil payload\n"
    expected = hashlib.sha256(b"expected payload\n").hexdigest()
    bad = tmp_path / "bad-1.0.0-1.garb"
    metadata = {
        "schema": 1,
        "name": "bad",
        "version": "1.0.0",
        "release": 1,
        "files": [{
            "path": "usr/share/bad/data",
            "type": "file",
            "sha256": expected,
            "mode": "0644",
        }],
    }
    with tarfile.open(bad, "w:gz") as tar:
        raw = json.dumps(metadata).encode()
        info = tarfile.TarInfo("GARB_METADATA.json")
        info.size = len(raw)
        tar.addfile(info, io.BytesIO(raw))
        info = tarfile.TarInfo("usr/share/bad/data")
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))

    result = run(environment["root"], "install", "app", str(bad), check=False)
    assert result.returncode != 0
    assert "hash" in result.stderr.lower()
    assert not (environment["root"] / "usr/bin/app").exists()
    assert not (environment["root"] / "usr/share/libfoo/data.txt").exists()

    history = json.loads(run(environment["root"], "history", "--format", "json").stdout)
    assert history[-1]["status"] == "failed"
    assert history[-1]["partial"] is False


def test_pins_and_holds_cover_dependencies_and_upgrade(environment: dict) -> None:
    root = environment["root"]
    pins = root / "etc/garb/pins.conf"
    (root / "etc/garb").mkdir(parents=True, exist_ok=True)
    pins.write_text("libfoo = 0.9.0\n")

    result = run(root, "install", "app", check=False)
    assert result.returncode != 0
    assert "pinned" in result.stderr.lower()
    assert not (root / "usr/bin/app").exists()

    result = run(root, "install", "app", "--ignore-pins", check=False)
    assert result.returncode == 0, result.stderr
    assert (root / "usr/bin/app").read_text() == "app-v1\n"

    pins.unlink()
    holds = root / "etc/garb/holds.conf"
    holds.write_text("app\n")
    result = run(root, "install", "--upgrade", "app", check=False)
    assert result.returncode != 0
    assert "held" in result.stderr.lower()

    pins.write_text("app = 1.0.0\n")
    holds.unlink()
    write_package(environment["src"], "app", version="2.0.0", deps=["libfoo"],
                  files={"usr/bin/app": "app-v2\n"})
    subprocess.run(
        [sys.executable, str(GARB), "repo-build", str(environment["src"]), str(environment["repo"])],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [sys.executable, str(GARB), "repo-index", str(environment["repo"]),
         "--key", str(environment["keys"] / "private.pem")],
        check=True,
        capture_output=True,
    )
    run(root, "update")
    result = run(root, "install", "--upgrade", "app", check=False)
    assert result.returncode != 0
    assert "pinned" in result.stderr.lower()
    assert (root / "usr/bin/app").read_text() == "app-v1\n"

    # The override must reach the upgrade path, not only install.
    result = run(root, "upgrade", "app", "--ignore-pins", check=False)
    assert result.returncode == 0, result.stderr
    assert (root / "usr/bin/app").read_text() == "app-v2\n"


def test_rollback_restores_content_from_a_verified_cached_archive(environment: dict) -> None:
    root = environment["root"]
    run(root, "install", "app")
    assert (root / "usr/bin/app").read_text() == "app-v1\n"

    write_package(environment["src"], "app", version="2.0.0", deps=["libfoo"],
                  files={"usr/bin/app": "app-v2\n"})
    subprocess.run(
        [sys.executable, str(GARB), "repo-build", str(environment["src"]), str(environment["repo"])],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [sys.executable, str(GARB), "repo-index", str(environment["repo"]),
         "--key", str(environment["keys"] / "private.pem")],
        check=True,
        capture_output=True,
    )
    run(root, "update")
    run(root, "install", "--upgrade", "app")
    assert (root / "usr/bin/app").read_text() == "app-v2\n"

    run(root, "rollback-generation", "1")
    assert (root / "usr/bin/app").read_text() == "app-v1\n"
    entry = json.loads((root / "var/lib/garb/db.json").read_text())["packages"]["app"]
    assert entry["version"] == "1.0.0"


def test_rollback_refuses_when_the_exact_archive_is_unavailable(environment: dict) -> None:
    root = environment["root"]
    run(root, "install", "app")
    write_package(environment["src"], "app", version="2.0.0", deps=["libfoo"],
                  files={"usr/bin/app": "app-v2\n"})
    subprocess.run(
        [sys.executable, str(GARB), "repo-build", str(environment["src"]), str(environment["repo"])],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [sys.executable, str(GARB), "repo-index", str(environment["repo"]),
         "--key", str(environment["keys"] / "private.pem")],
        check=True,
        capture_output=True,
    )
    run(root, "update")
    run(root, "install", "--upgrade", "app")
    for archive in (root / "var/cache/garb").rglob("app-1.0.0-1.garb"):
        archive.unlink()

    result = run(root, "rollback-generation", "1", check=False)
    assert result.returncode != 0
    assert "no archive" in result.stderr.lower()
    assert (root / "usr/bin/app").read_text() == "app-v2\n"
