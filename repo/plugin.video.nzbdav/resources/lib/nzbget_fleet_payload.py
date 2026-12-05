# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors
"""Stream base64 fleet JSON to a private temporary file, without buffering bodies."""

import base64
import contextlib
import json
import os
import tempfile

from resources.lib import nzb_indexer_meta


@contextlib.contextmanager
def fleet_payload(header, members):
    """A mapping for small callers, or a seekable encoded JSON request for spools."""
    paths = [row["ContentPath"] for row in members if "ContentPath" in row]
    if not paths:
        yield None
        return
    with tempfile.TemporaryFile(dir=os.path.dirname(paths[0])) as out:
        out.write(b'{"id": 1, "method": "appendfleet", "params": [')
        out.write(json.dumps(header).encode("utf-8")[1:-1])
        for member in members:
            out.write(b", ")
            out.write(json.dumps(member["NZBFilename"]).encode("utf-8"))
            out.write(b", ")
            _write_content(out, member)
        out.write(b"]}")
        out.seek(0)
        yield out


def _write_content(out, member):
    """Base64 in pieces divisible by three, so padding appears only last."""
    path = member.get("ContentPath")
    if path is None:
        out.write(json.dumps(member.get("Content", member.get("URL"))).encode("utf-8"))
        return
    out.write(b'"')
    with open(path, "rb") as source:
        # The start of the NZB with its indexer tag added (empty when the
        # member names no indexer); the spool file itself is left as fetched.
        carry = nzb_indexer_meta.read_start(source, member.get("Indexer"))
        for chunk in iter(lambda: source.read(48 * 1024), b""):
            data = carry + chunk if carry else chunk
            whole = len(data) - len(data) % 3
            out.write(base64.b64encode(data[:whole]))
            carry = data[whole:]
        out.write(base64.b64encode(carry))
    out.write(b'"')
