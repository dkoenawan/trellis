"""Where the guard lives, the real git and gh behind its stand-ins, and the GitHub behind a URL."""

import functools
import os
import re
import shlex
import subprocess
import urllib.parse
from pathlib import Path

HOME = Path(__file__).resolve().parents[2]  # ~/.trellis: this file is ~/.trellis/lib/trellis_guard/
BIN = HOME / "bin"
HOOKS = HOME / "hooks"
EXEC = HOME / "git-core"  # git's own folder, with the stand-in as its `git`
MARK = "trellis-guard-stand-in"  # in every stand-in, so that none of them is taken for the real program
PROOF = "trellis-guard-proof"

PROXY_HOSTS = ("127.0.0.1", "localhost")
GITHUB_HOSTS = ("github.com", "www.github.com", "ssh.github.com")


class CannotCheck(Exception):
    """The guard cannot run or cannot read what is going out, so it refuses."""


def is_stand_in(file):
    try:
        with open(file, "rb") as opened:
            return MARK.encode() in opened.read(256)
    except OSError:
        return False


def real_program(name):
    """The first `name` on PATH that is not a stand-in, of this install or another."""
    for folder in os.environ.get("PATH", "").split(os.pathsep) + ["/usr/local/bin", "/usr/bin", "/bin"]:
        found = Path(folder or ".").absolute() / name
        if found.is_file() and os.access(found, os.X_OK) and not is_stand_in(found):
            return str(found)  # not resolved: some programs go by the name they are started under
    return None


def guarded_exec():
    """Whether git-core is there to use. It follows a newer git's own folder by adding what is new."""
    try:
        source, seen = (EXEC / ".source").read_text().split("\n")[:2]
        now = str(os.stat(source).st_mtime_ns)
        if now != seen:
            mirror(Path(source))
    except (OSError, ValueError):
        return False
    return os.access(EXEC / "git", os.X_OK)


def mirror(source):
    """Link every program of git's folder into ours, except git itself."""
    for each in source.iterdir():
        if each.name not in ("git", "git-push") and not os.path.lexists(EXEC / each.name):
            os.symlink(each, EXEC / each.name)
    (EXEC / ".source").write_text(f"{source}\n{os.stat(source).st_mtime_ns}\n")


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


def ssh_command():
    """The ssh that git would use, as its settings may name one with settings of its own."""
    named = os.environ.get("GIT_SSH_COMMAND") or text_of(git("config", "--get", "core.sshCommand",
                                                              check=False).stdout)
    return shlex.split(named) if named else [os.environ.get("GIT_SSH") or "ssh"]


def ssh_host(alias):
    """The host an SSH name stands for, as ssh's own settings give it."""
    try:
        program, *options = ssh_command()
        done = run(program, [*options, "-G", "--", alias], timeout=10)
    except (OSError, ValueError, subprocess.TimeoutExpired):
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
    if host == "gist.github.com":
        return "unknown", None  # anyone with its link can read a gist
    if host not in GITHUB_HOSTS and ssh:
        named, host = host, ssh_host(host) or ""
        # A name like github.com-work that ssh does not know is a setting we cannot see, not a host.
        if not host or host == named and "github" in named:
            return "unknown", None
    if host not in GITHUB_HOSTS:
        return "other", None
    found = slug(path)
    return ("github", found) if found else ("unknown", None)


@functools.lru_cache  # asked once for each repository: a guarded command is a short process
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
