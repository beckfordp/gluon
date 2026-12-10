# SPDX-License-Identifier: MIT

"""What the sandbox scripts share (bin/sandbox-setup, -save, -restore, -export; plans/private/sandbox.md).

The sandbox (ADR 0028) has no GitHub access, so the repos created there exist
nowhere else until they are pushed from the laptop (plans/rust-port/user-service/plan.md RUST-5.6), and
gluon itself has no git history there. These lists say what must be carried
across a teardown.
"""

import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

GLUON = Path(__file__).resolve().parent.parent.parent

PORTS = (
    (Path("services") / "user-service", Path("services") / "user-service-rs"),
    (Path("services") / "notification-service", Path("services") / "notification-service-rs"),
    (Path("services") / "cart-service", Path("services") / "cart-service-rs"),
    (Path("services") / "catalog-service", Path("services") / "catalog-service-rs"),
    (Path("services") / "inventory-service", Path("services") / "inventory-service-rs"),
    (Path("services") / "fulfilment-service", Path("services") / "fulfilment-service-rs"),
    (Path("services") / "payment-service", Path("services") / "payment-service-rs"),
    (Path("services") / "order-service", Path("services") / "order-service-rs"),
)
"""Scala service → its Rust port, each started or done in the sandbox; add a line per new port.
bin/sandbox-export exports both sides (the Rust one once it exists on the laptop); a Rust
side first created in the sandbox is saved once it is a git repo."""

SHARED_REPOS = (
    Path("tests") / "contract",
    Path("lib") / "purerest",
    Path("lib") / "gluon-rs",
    Path("tools") / "gluon-kube",
    Path("tools") / "rust-service-template",
    Path("tests") / "acceptance",
    Path("frontends") / "gshop",
    Path("apps") / "gfood",
    Path("apps") / "ggrocery",
    Path("apps") / "gyachting",
)
"""Repos every port needs: the contract harness, purerest/purekafka as the reference
for the shared Rust layer, gluon-rs, that layer (TD-43), gluon-kube, the simulated
gluon-local the ports run in (ADR 0030), the cargo-generate service template each port
starts from (all-Rust prep P3), and the Playwright acceptance suite with the gshop
frontend it drives (bin/run-acceptance). Also the applications on the platform (gfood,
ggrocery, gyachting), each fleshed out in a sandbox session of its own (bin/sandbox-export --app)."""

SANDBOX_REPOS = (
    Path("tests") / "contract",
    *(rust for _, rust in PORTS),
    Path("lib") / "gluon-rs",
    Path("tools") / "gluon-kube",
    Path("tests") / "acceptance",
    Path("frontends") / "gshop",
    Path("apps") / "gfood",
    Path("apps") / "ggrocery",
    Path("apps") / "gyachting",
    Path("tests") / "performance-rs",
)
"""Git repos the sandbox commits to, relative to gluon's root: the harness, the Rust ports,
gluon-rs (created on the laptop; RPN-7 and RPN-8 add to it), gluon-kube (created in
the sandbox, ADR 0030; its first order is the contract harness and the first port, so
bin/sandbox-review's aliases keep their indices), and the acceptance suite and gshop,
run in the sandbox on gluon-kube, the applications, and the Rust perf harness (PERF),
created in the sandbox."""

NESTED_REPO_DIRS = ("services", "frontends", "tools", "lib", "tests", "apps")
"""gluon's gitignored directories of independent repos; only their README.md is gluon's."""

PLATFORM_EXCLUDES = frozenset(
    {
        ".git",
        ".venv",
        "__pycache__",
        "node_modules",
        "target",
        ".DS_Store",
        ".obsidian",
        ".idea",
        "sandbox-out",
    }
)
"""Names never part of gluon's own files: VCS data, build output, editor state, sandbox patches."""

PATCH_DIR = GLUON / "sandbox-out"
"""Where bin/sandbox-save writes each sandbox repo's commits as plain .patch files (TD-32):
the sandbox's all-code download drops .git and archives, but keeps the workspace's text."""


def platform_files(root: Path = GLUON) -> list[Path]:
    """gluon's own files (not the nested repos' contents), relative to `root`, sorted."""
    files: list[Path] = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        parts = relative.parts
        if any(part in PLATFORM_EXCLUDES for part in parts):
            continue
        if parts[0] in NESTED_REPO_DIRS and relative != Path(parts[0]) / "README.md":
            continue
        if path.is_file() and not path.is_symlink():
            files.append(relative)
    return files


APP_LEFT_OUT = frozenset({Path("lib") / "purerest", *(scala for scala, _ in PORTS)})
"""Repos an application's export (bin/sandbox-export --app) leaves out: the Scala services
the Rust ports were made from and purerest, their reference. An application builds on the
ports. The other applications are left out too: each session starts from its own."""

APPS = Path("apps")
"""Where the applications' repos live."""


PERF = (Path("tests") / "performance", Path("tests") / "performance-rs")
"""The Scala Gatling harness (gluon-performance) → the Rust perf harness built from it in the
sandbox (bin/sandbox-export --perf). The Scala side travels as a read-only reference."""

PERF_REPOS = frozenset(
    {
        *(rust for _, rust in PORTS),
        Path("lib") / "gluon-rs",
        Path("tools") / "gluon-kube",
        Path("tests") / "contract",
        Path("tests") / "acceptance",
        Path("frontends") / "gshop",
        *PERF,
    }
)
"""What a perf session's export (--perf) holds: the Rust ports under load, the shared Rust
layer, gluon-kube to run them in, the contract harness (the ports' tests read its fixtures),
the acceptance suite and gshop (a sanity check beside the perf runs), and both harnesses.
No Scala service, purerest, service template or application."""


def export_repos(root: Path = GLUON, app: str | None = None, perf: bool = False) -> list[Path]:
    """The nested repos bin/sandbox-export copies: SHARED_REPOS and both sides of each port
    that exist under `root`, sorted; for `app`, without APP_LEFT_OUT and the other apps;
    for `perf`, PERF_REPOS."""
    wanted = {*SHARED_REPOS, *(repo for port in PORTS for repo in port)}
    if perf:
        wanted = set(PERF_REPOS)
    elif app is not None:
        wanted = {r for r in wanted - APP_LEFT_OUT if r.parent != APPS or r.name == app}
    return sorted(repo for repo in wanted if (root / repo).is_dir())


def git_repos(root: Path = GLUON) -> list[Path]:
    """Every git repo in the NESTED_REPO_DIRS under `root`, relative to it, sorted."""
    return sorted(
        git.parent.relative_to(root) for d in NESTED_REPO_DIRS for git in (root / d).glob("*/.git")
    )


BUILD_DIRS = frozenset({"target", ".bsp", "__pycache__", ".metals", ".bloop"})
"""Build-output directory names removed unasked before every export and save: regenerable,
and too big for the sandbox's download."""

KEPT = frozenset({".claude", ".venv", "node_modules"})
"""Never removed: tool state and dev environments (none is exported)."""


def build_output(repo: Path) -> list[Path]:
    """Build-output directories (BUILD_DIRS) in `repo`, bar KEPT."""
    ignored = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory"],
        capture_output=True, text=True, check=True,
    ).stdout
    build = [Path(p) for p in ignored.split("\0") if p.endswith("/") and Path(p).name in BUILD_DIRS]
    return [repo / p for p in sorted(build) if not any(part in KEPT for part in p.parts)]


def size(path: Path) -> int:
    """Bytes under `path`."""
    if path.is_file():
        return path.stat().st_size
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink())


def remove(path: Path) -> None:
    """Removes a file or a directory tree."""
    shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()


def remove_build_output(repos: Sequence[Path]) -> int:
    """Removes the build output in `repos`, printing each directory; returns how many."""
    build = [path for repo in repos for path in build_output(repo)]
    built = 0
    for path in build:
        built += (bytes_ := size(path))
        remove(path)
        print(f"removed   dir  {path.relative_to(GLUON)} ({bytes_ / 2**20:.1f} MiB)")
    print(f"clean     {len(build)} build-output dirs removed ({built / 2**20:.0f} MiB)")
    return len(build)
