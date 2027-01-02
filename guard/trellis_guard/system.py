"""Where the guard lives, the real git and gh behind its stand-ins, and the GitHub behind a URL."""

import os
import re
import subprocess
import urllib.parse
from pathlib import Path

HOME = Path(__file__).resolve().parents[2]  # ~/.trellis: this file is ~/.trellis/lib/trellis_guard/
BIN = HOME / "bin"
HOOKS = HOME / "hooks"
PROOF = "trellis-guard-proof"

PROXY_HOSTS = ("127.0.0.1", "localhost")
GITHUB_HOSTS = ("github.com", "www.github.com", "ssh.github.com")


class CannotCheck(Exception):
    """The guard cannot run or cannot read what is going out, so it refuses."""


def real_program(name):
    """The first `name` on PATH that is not one of the guard's stand-ins."""
    ours = BIN / name
    for folder in os.environ.get("PATH", "").split(os.pathsep) + ["/usr/local/bin", "/usr/bin", "/bin"]:
        found = Path(folder or ".") / name
        if found.is_file() and os.access(found, os.X_OK) and found.resolve() != ours.resolve():
            return str(found.resolve() if found.is_symlink() else found)
    return None


def run(program, args, **options):
    return subprocess.run([program, *args], capture_output=True, **options)


def git(*args, data=None, check=True, globals_=()):
    """The real git, reading objects as they are: a replaced object would hide what is really sent."""
    environment = {**os.environ, "GIT_NO_REPLACE_OBJECTS": "1"}
    done = run(real_program("git"), [*globals_, *args], input=data, env=environment)
    if check and done.returncode:
        raise CannotCheck(f"git {args[0]} failed")
    return done.stdout if check else done


def text_of(raw):
    return raw.decode("utf-8", errors="replace").strip()


def slug(path):
    parts = [part for part in path.strip("/").split("/") if part]
    if len(parts) < 2:
        return None
    return f"{parts[0]}/{parts[1].removesuffix('.git')}"


def ssh_host(alias):
    """The host an SSH name stands for, as ssh's own settings give it."""
    try:
        done = run("ssh", ["-G", "--", alias], timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(r"^hostname (\S+)$", done.stdout.decode(errors="replace"), re.M)
    return found.group(1).lower() if done.returncode == 0 and found else None


def destination(url):
    """("github", "owner/name"), ("other", None) for anywhere else, or ("unknown", None)."""
    if "::" in url:
        return "unknown", None
    if "://" in url:
        parsed = urllib.parse.urlsplit(url)
        scheme, host, path = parsed.scheme.lower(), (parsed.hostname or "").lower(), parsed.path
        if scheme == "file":
            return "other", None
        # A cloud thread reaches GitHub through a proxy on its own machine, as /git/owner/name.
        if host in PROXY_HOSTS and path.startswith("/git/"):
            found = slug(path.removeprefix("/git/"))
            return ("github", found) if found else ("unknown", None)
        ssh = "ssh" in scheme
    else:
        head, colon, path = url.partition(":")
        if not colon or "/" in head:
            return "other", None  # a folder on this machine
        host, ssh = head.rpartition("@")[2].lower(), True
    if host not in GITHUB_HOSTS and ssh:
        host = ssh_host(host) or ""
        if "." not in host:
            return "unknown", None
    if host not in GITHUB_HOSTS:
        return "other", None
    found = slug(path)
    return ("github", found) if found else ("unknown", None)


def visibility(repository):
    """"public", "private" or "internal", or None when GitHub does not say."""
    gh = real_program("gh")
    if not gh or not repository:
        return None
    environment = {k: v for k, v in os.environ.items() if k not in ("GH_REPO", "GH_HOST")}
    try:
        done = run(gh, ["api", f"repos/{repository}", "--jq", ".visibility"], env=environment, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    said = text_of(done.stdout)
    return said if done.returncode == 0 and said in ("public", "private", "internal") else None


def is_closed(found):
    """Private to the world, as far as GitHub says."""
    return found in ("private", "internal")


def remote_repositories(globals_=()):
    """The GitHub repositories the current folder's remotes point to, by remote name."""
    listed = git("remote", "-v", globals_=globals_, check=False)
    found = {}
    for line in listed.stdout.decode(errors="replace").splitlines():
        name, _, rest = line.partition("\t")
        url = rest.rsplit(" ", 1)[0]
        kind, repository = destination(url)
        if kind == "github":
            found.setdefault(name, []).append(repository)
    return {name: list(dict.fromkeys(values)) for name, values in found.items()}


def main_repository(remotes):
    """The repository gh and the lists would mean: upstream's or origin's, else the first."""
    for name in ("upstream", "github", "origin", *remotes):
        if name in remotes:
            return remotes[name][0]
    return None
