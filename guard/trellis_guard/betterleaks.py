"""The one version of Betterleaks the guard runs, checked against its fixed fingerprints.

It moves only by a pull request here, and is looked at again by 31 March 2027 (D60).
"""

import hashlib
import io
import platform
import tarfile
import urllib.request

VERSION = "1.10.1"
RELEASE = f"https://github.com/betterleaks/betterleaks/releases/download/v{VERSION}"
# machine: (release name, fingerprint of the download, fingerprint of the program inside it)
BUILDS = {
    "x86_64": ("linux_x64",
               "c174b42d7aa60caf58c0c3e555c0e4bed01fe6b0d99a412bce777b5af4ce913e",
               "506082605cad984abd6ecf979a5f00fd6d701bc3ab2104a6029b1d068b3e320c"),
    "aarch64": ("linux_arm64",
                "62a63199f9f61a6b5e5a6f58f048493db20fbc8c770014f4d903a4d97886e1bf",
                "a83657a5747c35ed35e0ef9a8a3d60ded4b29713e27856c2fbe7c63a1b972cb0"),
}


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


def build():
    found = BUILDS.get(platform.machine())
    if platform.system() != "Linux" or not found:
        raise SystemExit("trellis guard: it runs on Linux, on x86-64 or arm64")
    return found


def is_the_pinned_one(path):
    try:
        return fingerprint(path.read_bytes()) == build()[2]
    except OSError:
        return False


def install(path, download=None):
    """Put the pinned program at `path`, from its GitHub release or from a file of it already here."""
    if is_the_pinned_one(path):
        return
    name, packed, program = build()
    if download is None:
        with urllib.request.urlopen(f"{RELEASE}/betterleaks_{VERSION}_{name}.tar.gz", timeout=120) as response:
            download = response.read()
    if fingerprint(download) != packed:
        raise SystemExit("trellis guard: the Betterleaks download does not match its fingerprint, not installed")
    with tarfile.open(fileobj=io.BytesIO(download), mode="r:gz") as archive:
        data = archive.extractfile("betterleaks").read()
    if fingerprint(data) != program:
        raise SystemExit("trellis guard: the Betterleaks program does not match its fingerprint, not installed")
    new = path.with_name(path.name + ".new")
    new.write_bytes(data)
    new.chmod(0o700)
    new.replace(path)
