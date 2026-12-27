#!/usr/bin/env python3
"""Make the package of the broker: one file that holds what the install needs and nothing else.

  python3 scripts/build_broker_package.py        dist/uncode-broker-<version>.tar.gz, and its SHA-256 beside it

The same files give the same bytes, on any machine and with any Python: names in order, no times, no
owners, and no compression, because two versions of zlib may compress one text in two ways. So anyone can
build it from the repository and compare the SHA-256.
"""
import hashlib
import importlib.util
import io
import os
import struct
import sys
import tarfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def gzip_stored(data):
    """A gzip file that keeps the bytes as they are, in blocks of 65,535 (RFC 1951 and 1952)."""
    out = [b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff"]
    for at in range(0, len(data), 65535):
        block = data[at:at + 65535]
        out += [struct.pack("<BHH", at + 65535 >= len(data), len(block), len(block) ^ 0xFFFF), block]
    return b"".join(out + [struct.pack("<II", zlib.crc32(data), len(data) & 0xFFFFFFFF)])


def main():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("uncode", os.path.join(ROOT, "broker", "uncode.py"))
    uncode = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(uncode)
    name = f"uncode-broker-{uncode.VERSION}"
    tar = io.BytesIO()
    with tarfile.open(fileobj=tar, mode="w", format=tarfile.USTAR_FORMAT) as out:
        for path in sorted([*uncode.files(ROOT), "broker/install.sh"]):
            with open(os.path.join(ROOT, path), "rb") as fh:
                data = fh.read()
            entry = tarfile.TarInfo(f"{name}/{path}")
            entry.size, entry.mode = len(data), 0o755 if path.endswith(".sh") else 0o644
            out.addfile(entry, io.BytesIO(data))
    data = gzip_stored(tar.getvalue())
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    file = os.path.join(ROOT, "dist", name + ".tar.gz")
    line = f"{hashlib.sha256(data).hexdigest()}  {name}.tar.gz\n"
    for path, what in ((file, data), (file + ".sha256", line.encode())):
        with open(path, "wb") as fh:
            fh.write(what)
    print(f"{os.path.relpath(file)}, {len(data)} bytes\n{line}", end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
