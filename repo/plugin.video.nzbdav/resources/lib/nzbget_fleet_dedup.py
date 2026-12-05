# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors

"""Same-release selection and same-posting dedup for the NZBGet duplicate fleet.

The NZBGet backend submits every NZB of the picked release as a Smart-Duplicates
backup (#372). Two NZBs that describe the SAME Usenet posting add nothing as a
backup, so this module collapses them before submission:

* **Same listing** (no fetch): several indexers list one posting with the same
  size and a post date within ``SAME_LISTING_WINDOW_SECONDS``. Only one listing
  per posting is fetched, which saves scarce indexer grabs; the others stay as
  fallbacks for a grab that fails.
* **Same posting** (after fetch): two NZBs sharing more than 1% of their article
  Message-IDs (measured against the smaller set) are the same posting -- an
  indexer re-lists a posting with one re-uploaded segment, while distinct
  postings share none. A byte-identical repost with 0% shared IDs is a
  DIFFERENT posting and the best kind of backup, so it is kept.

* **Same files** (after fetch, no article read): an NZB gives the size of
  every segment, and a repost of the same files gives the same sizes in the
  same order (``posting_payload``). Two postings whose matching files make
  up 90% of the smaller one's bytes hold the same files. A backup that is
  such a twin of the pick goes ahead of the other backups; a backup that
  holds the pick's files among a good deal of other files (``holds_more``)
  is a pack listed under the release's name, and is not sent as a copy of
  it.

Release identity (``release_match.same_release``) uses size only when neither
row names a group: postings of one release can differ by GBs.
"""

import collections
import functools
import io
import os
import shutil
import socket
import tempfile
import threading
import time
import zlib
from array import array

import xbmc

from resources.lib import (
    newznab_attrs,
    nzb_fingerprint_scan,
    nzbget_progress,
    release_match,
)
from resources.lib.http_util import pubdate_to_epoch, redact_text

# Row key: the indexer whose listing supplied a cluster's NZB. Kept importable
# from here for existing callers.
from resources.lib.nzb_indexer_meta import SUPPLIED_BY  # noqa: F401

# The one "same release" rule, shared with the picker's copy grouping; kept
# importable from here for existing callers.
same_release = release_match.same_release

SAME_LISTING_WINDOW_SECONDS = 120
PREFETCH_WINDOW = 4

# A fingerprint keeps EVERY article's CRC32 (no sampling, so the 1% rule is
# exact) in an ``array('I')`` built by appending: 4 bytes per article, with no
# set or sorted copy ever materialized, so even a large remux fleet (and four
# fingerprints being built at once) stays small on a CoreELEC box.
_SAME_POSTING_SHARE = 0.01


def _size_bytes(row):
    try:
        return int(str(row.get("size") or "").strip())
    except (TypeError, ValueError):
        return 0


@functools.lru_cache(maxsize=8192)
def _epoch(date_text):
    # The picker compares every listing of a release with the others of its
    # size, on each open: a date is parsed once, not once per comparison.
    return pubdate_to_epoch(date_text)


def _posted_epoch(row):
    epoch = row.get("_posted_epoch")
    if isinstance(epoch, int) and epoch > 0:
        return epoch
    pubdate = row.get("pubdate")
    if isinstance(pubdate, str):
        return _epoch(pubdate) if pubdate else None
    return pubdate_to_epoch(pubdate) if pubdate else None


def _usenet_epoch(row):
    """When the release was posted, from the indexer's ``usenetdate``, or None."""
    usenetdate = row.get("usenetdate")
    return _epoch(usenetdate) if isinstance(usenetdate, str) else None


def _close(left, right):
    return (
        left is not None
        and right is not None
        and abs(left - right) <= SAME_LISTING_WINDOW_SECONDS
    )


def _posted_together(left, right):
    """Whether the two rows' post times are within the same-listing window.

    A row's ``pubdate`` is often when its indexer added the release, which
    differs between indexers for one upload; ``usenetdate`` is when it was
    posted. When both rows have the real post time, only that is compared:
    one upload added hours apart is one upload, and two uploads added in
    the same minute are two. Otherwise the dates the rows do have are
    compared, as before, plus one row's real post time against the other's
    only date (some indexers already put the post time there).
    """
    left_posted = _usenet_epoch(left)
    right_posted = _usenet_epoch(right)
    if left_posted is not None and right_posted is not None:
        return _close(left_posted, right_posted)
    left_listed = _posted_epoch(left)
    right_listed = _posted_epoch(right)
    return (
        _close(left_listed, right_listed)
        or _close(left_posted, right_listed)
        or _close(left_listed, right_posted)
    )


def _told_apart(left, right):
    """Whether what the indexers say of the two posts shows they differ.

    Two posters, each named by an address, or one release with a password
    and one without. A detail one row lacks, or a poster written without an
    address, decides nothing.
    """
    left_poster = newznab_attrs.poster_address(left)
    right_poster = newznab_attrs.poster_address(right)
    if left_poster and right_poster and left_poster != right_poster:
        return True
    left_password = newznab_attrs.password_flag(left)
    right_password = newznab_attrs.password_flag(right)
    return (
        left_password is not None
        and right_password is not None
        and left_password != right_password
    )


def same_listing(left, right):
    """Whether two indexer rows list the same posting.

    Equal size and post times within ``SAME_LISTING_WINDOW_SECONDS`` of each
    other (``_posted_together``), unless the rows name different posters or
    disagree on whether the release has a password (``_told_apart``). Rows
    missing a size or a parseable date never match.

    The window stays short even for one poster: the same files posted again
    an hour later, or twice side by side, are separate uploads with their
    own articles, which is exactly what makes them worth having as backups.
    """
    if not isinstance(left, dict) or not isinstance(right, dict):
        return False
    size = _size_bytes(left)
    if size <= 0 or size != _size_bytes(right):
        return False
    if not _posted_together(left, right):
        return False
    return not _told_apart(left, right)


class PostingFingerprint(array):
    """A posting fingerprint that also carries what its files are.

    The ``array('I')`` of article CRC32s every caller compares, plus
    ``payload`` (``posting_payload``'s value for the same NZB, or None).
    """

    payload = None


# Matching files must make up this share of the smaller posting's bytes for
# two postings to hold the same files. One shared file never does: unrelated
# posts share a sample or a proof picture.
SAME_FILES_SHARE = 0.9
# Two postings of the same files differ by their repair data at most.
_TWIN_SIZE_FACTOR = 1.1
# A posting this many times the pick's size that holds the pick's files is a
# pack, not a copy (``filter._SIZE_OUTLIER_FACTOR``).
_PACK_SIZE_FACTOR = 1.35


def posting_payload(files):
    """What ``nzb_fingerprint_scan.FileSizes.files`` says of a posting.

    ``(bytes, {signature: bytes}, episodes)``: the bytes of every file that
    is not repair data; of each file whose segment sizes identify it, the
    bytes under its signature (two equal files add up); and the episodes
    its files' subjects name. None when no file can be identified, as for a
    posting cut into articles of one fixed size.
    """
    total = 0
    known = {}
    episodes = set()
    for size, signature, is_par2, episode in files or ():
        if is_par2:
            continue
        total += size
        if signature is not None:
            known[signature] = known.get(signature, 0) + size
        if episode is not None:
            episodes.add(episode)
    if not known or total <= 0:
        return None
    return total, known, frozenset(episodes)


def _shared_bytes(left, right):
    """The bytes of the files two payloads both hold."""
    small, large = (left, right) if len(left[1]) <= len(right[1]) else (right, left)
    return sum(
        min(size, large[1][signature])
        for signature, size in small[1].items()
        if signature in large[1]
    )


def same_files(left, right):
    """Whether two postings hold the same files (``posting_payload`` values).

    Their matching files make up ``SAME_FILES_SHARE`` of the smaller one's
    bytes and the two are about one size. False when either is unknown.
    """
    if not left or not right:
        return False
    small, large = sorted((left[0], right[0]))
    return (
        large <= small * _TWIN_SIZE_FACTOR
        and _shared_bytes(left, right) >= SAME_FILES_SHARE * small
    )


def holds_more(posting, pick):
    """Whether ``posting`` is a pack that holds ``pick`` among other things.

    A season pack listed under one episode's name: nearly all of the pick's
    bytes are in it and it is ``_PACK_SIZE_FACTOR`` times the pick's size
    or more. What the extra is decides:

    * its files name two or more episodes: a pack;
    * its files name one episode: not a pack, however large. A pick whose
      own NZB was cut short is smaller than a complete repost of the same
      files, and that repost is the copy to keep;
    * its files name no episode (obfuscated subjects, anime numbering): a
      pack when the files the pick does not have come to as much as the
      pick again.

    False when either payload is unknown.
    """
    if not posting or not pick:
        return False
    shared = _shared_bytes(posting, pick)
    if posting[0] < pick[0] * _PACK_SIZE_FACTOR or shared < SAME_FILES_SHARE * pick[0]:
        return False
    if posting[2]:
        return len(posting[2]) > 1
    return posting[0] - shared >= pick[0]


def posting_fingerprint(nzb_bytes):
    """``posting_fingerprint_file`` for an NZB already in memory.

    Parsed with the same streaming, element-detaching parser (over an
    in-memory stream), so a segment-heavy NZB never becomes a full tree.
    None for unparseable or unsafe XML or an NZB without segment Message-IDs.
    """
    if not nzb_bytes:
        return None
    return posting_fingerprint_file(io.BytesIO(bytes(nzb_bytes)))


def _fast_fingerprint(path):
    """The fast read's fingerprint for ``path``, None, or ``UNUSUAL``.

    ``path`` is a file path or a seekable binary stream. ``UNUSUAL`` sends the
    caller to the XML walk. A fingerprint is only returned for a document the
    safe XML reader also finds well-formed and safe: the scan says where the
    Message-IDs are, ``xml_safety`` says whether the document is valid, and a
    document it refuses has no fingerprint (None), exactly as when walked.
    """
    from resources.lib.xml_safety import ParseError, UnsafeXmlError, check_well_formed

    sizes = nzb_fingerprint_scan.FileSizes()
    try:
        if hasattr(path, "read"):
            try:
                found = nzb_fingerprint_scan.scan_fingerprint(path, sizes)
            finally:
                path.seek(0)
        else:
            with open(path, "rb") as stream:
                found = nzb_fingerprint_scan.scan_fingerprint(stream, sizes)
        if found is nzb_fingerprint_scan.UNUSUAL:
            return found
        check_well_formed(path)
        return _with_payload(found, sizes)
    except (ParseError, UnsafeXmlError):
        return None
    except (OSError, ValueError):
        return nzb_fingerprint_scan.UNUSUAL


def posting_fingerprint_file(path):
    """The posting fingerprint of an NZB file (a path or a binary stream).

    An ``array('I')`` of every article's CRC32 (document order), appended
    straight into the compact array -- 4 bytes per article, no intermediate
    set or sort.

    Only a real NZB counts: a ``<segment>`` is hashed when it sits at
    ``nzb/file/segments/segment``, so other well-formed XML that merely
    contains ``<segment>`` tags (an indexer error page, say) has no
    fingerprint and the caller tries the next listing.

    EVERY element is detached from its parent as soon as it ends (segments,
    files, and ``<head>``/``<meta>`` alike), so memory is the fingerprint (4
    bytes per article) plus the open path, never the document. None for
    unparseable or unsafe XML or an NZB without segment Message-IDs.

    A plainly written NZB (every indexer's) is read by
    ``nzb_fingerprint_scan`` first: the same fingerprint from one pass over
    the bytes, about five times faster. Anything it finds unusual is walked
    here with the XML parser, which stays the authority.
    """
    # One fingerprint at a time. The work holds the interpreter, so four
    # running together on four fetch threads only take turns at it and each
    # ends up slower than it would alone (measured on a CoreELEC box: 4.2 s
    # each instead of 1.5 s). The downloads themselves still overlap.
    with _FINGERPRINT_LOCK:
        fast = _fast_fingerprint(path)
        if fast is not nzb_fingerprint_scan.UNUSUAL:
            return fast
        return _walked_fingerprint(path)


_FINGERPRINT_LOCK = threading.Lock()


def _with_payload(hashes, sizes):
    """``hashes`` as a ``PostingFingerprint`` carrying ``sizes``' payload."""
    fingerprint = PostingFingerprint("I", hashes)
    fingerprint.payload = posting_payload(sizes.files)
    return fingerprint


def _walked_fingerprint(path):
    """``posting_fingerprint_file`` by the XML parser (see there)."""
    from resources.lib.xml_safety import ParseError, UnsafeXmlError, safe_iterparse

    hashes = array("I")
    sizes = nzb_fingerprint_scan.FileSizes()
    stack = []
    names = []
    try:
        for event, elem in safe_iterparse(path, events=("start", "end")):
            if event == "start":
                stack.append(elem)
                names.append(_local_name(elem.tag))
                if names == _FILE_PATH:
                    subject = str(elem.get("subject") or "")
                    sizes.open_file(subject.encode("utf-8", "replace"))
                continue
            stack.pop()
            name = names.pop()
            if name == "segment" and names == _SEGMENT_PATH:
                msgid = (elem.text or "").strip().strip("<>").lower()
                if msgid:
                    hashes.append(zlib.crc32(msgid.encode("utf-8")))
                # Digits and nothing else, as the fast read takes them.
                size = str(elem.get("bytes") or "")
                digits = size.isascii() and size.isdigit()
                sizes.add([size.encode("ascii")] if digits else [], 1)
            elif name == "file" and names == _FILE_PATH[:-1]:
                sizes.close_file()
            if stack:
                # Detach, not just clear: an emptied child still sits in its
                # parent until the parent ends. Each parent then holds at most
                # one finished child at a time, so ``remove`` stays O(1).
                stack[-1].remove(elem)
    except (OSError, ParseError, UnsafeXmlError, ValueError):
        return None
    return _with_payload(hashes, sizes) if hashes else None


# The ancestors of a real NZB segment: <nzb><file><segments><segment>.
_SEGMENT_PATH = ["nzb", "file", "segments"]
# A real NZB file element: <nzb><file>.
_FILE_PATH = ["nzb", "file"]


def _local_name(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


# Overlap is counted a chunk of the probe at a time, so a comparison never
# boxes more than this many CRC32s into a Python set at once.
_PROBE_CHUNK = 65536


def _shares_posting(fingerprint, other):
    """Whether two fingerprints share more than 1% of the smaller article set.

    Never materializes either fingerprint as one big set: each 64k-article
    slice of ``fingerprint`` becomes a small set that is intersected with
    ``other`` (iterated in C), stopping as soon as the threshold is crossed.
    """
    smaller = min(len(fingerprint), len(other))
    if smaller == 0:
        return False
    needed = smaller * _SAME_POSTING_SHARE
    shared = 0
    for start in range(0, len(fingerprint), _PROBE_CHUNK):
        chunk = set(fingerprint[start : start + _PROBE_CHUNK])
        shared += len(chunk.intersection(other))
        if shared > needed:
            return True
    return False


def same_posting(left, right):
    """Whether two fingerprints share more than 1% of the smaller article set."""
    if not left or not right:
        return False
    return _shares_posting(left, right)


class FleetDedup:
    """Listings and postings already covered by one fleet (the pick included).

    ``spool_base`` is the directory the fleet's NzbSpool folders go under
    (resolved on the resolve thread; None = the system temp directory).
    ``progress`` is an optional ``(phase, done, total)`` callback for the
    resolve's progress dialog.
    """

    # Fingerprints held in memory at once; past this they spill to disk (a
    # 600k-article remux NZB is ~2.4 MiB), so an unlimited fleet of huge
    # NZBs keeps a bounded footprint on a CoreELEC box.
    MEMORY_BUDGET = 16 * 1024 * 1024

    def __init__(self, pick=None, spool_base=None, progress=None):
        self._listings = [pick] if isinstance(pick, dict) else []
        # Each entry is an in-memory ``array('I')`` or the path it spilled to.
        self._fingerprints = []
        # Kept this round but not (yet) in NZBGet, as ``(token, entry)``: still
        # deduped against, but dropped at the round's end unless committed by
        # a successful append. Callers hold the token, never the array, so a
        # spilled fingerprint really leaves memory.
        self._pending = []
        self._last_token = 0
        self._in_memory = 0
        self._spill_dir = None
        self.spool_base = spool_base
        self.progress = progress
        # Indexers (lower-cased names) that refused an NZB during this play.
        # Every fetcher the play creates shares this set, so a refusal in one
        # collection phase also spares the later ones (loader extras, refills).
        self.blocked_indexers = set()
        # What happened to each copy this play found (kept, refused, not
        # downloaded, duplicate): the progress dialog and the toast read it.
        self.report = nzbget_progress.FleetReport(self.blocked_indexers)
        # Optional zero-arg callable: True once Kodi is shutting down (vs a
        # user cancel) -- late appends are then left to finish, not deleted.
        self.aborted = None
        # What the pick's files are (``posting_payload``), once it is fetched.
        self._pick_payload = None
        # The listed sizes of the copies seen so far, and the pick's
        # (``stray_from_pick``).
        self._listed_sizes = []
        self._pick_listed = 0
        # What each counted posting's files are: a posting seen again (one
        # skipped, or forgotten after a failed append) is not counted twice.
        self._sized_postings = set()

    def clusters(self, candidates):
        """Group ``candidates`` into same-listing clusters, in rank order.

        A candidate that lists an already-COVERED posting (the pick, or a
        backup this fleet already sent -- see ``remember_listing``) is dropped.
        Each returned cluster is a list whose head is its best-ranked listing;
        the rest are fallbacks for a failed grab. Nothing is remembered here: a
        posting whose every listing failed stays uncovered, so a later phase
        (NZBHydra uploads, loader extras) can still supply a working mirror.
        """
        clusters = []
        for candidate in candidates:
            covered = [
                known for known in self._listings if same_listing(candidate, known)
            ]
            if covered:
                self._note_mirror(candidate, covered)
                continue
            home = None
            for cluster in clusters:
                if same_listing(candidate, cluster[0]):
                    home = cluster
                    break
            if home is None:
                clusters.append([candidate])
            else:
                self._note_mirror(candidate, home)
                home.append(candidate)
        return clusters

    def _note_mirror(self, candidate, same):
        """Report ``candidate`` as another listing of an upload in ``same``.

        Not when it is one of those listings itself: a later phase is handed
        the rows an earlier one already sent.
        """
        link = candidate.get("link") if isinstance(candidate, dict) else None
        if link and any(
            isinstance(row, dict) and row.get("link") == link for row in same
        ):
            return
        self.report.mirror(candidate)

    def remember_listing(self, row):
        """Mark ``row``'s posting covered (call once its NZB reached NZBGet).

        Every listing in a cluster is within the same-listing window of its
        head, so remembering the head covers the whole cluster.
        """
        if isinstance(row, dict):
            self._listings.append(row)

    def note_pick(self, fingerprint):
        """Remember what the pick's files are, to compare backups with."""
        self._pick_payload = getattr(fingerprint, "payload", None)

    def twin_of_pick(self, fingerprint):
        """Whether a backup holds the same files as the pick, posted anew."""
        return same_files(getattr(fingerprint, "payload", None), self._pick_payload)

    def note_listed_size(self, row, fingerprint=None):
        """Count ``row``'s listed size towards the release's typical size.

        Call it once per distinct posting in hand (the pick, and each backup
        downloaded that is not the same posting as one already counted): a
        second listing of the pick's own NZB must not make the pick's size
        look like the release's usual one.
        """
        size = _size_bytes(row) if isinstance(row, dict) else 0
        payload = getattr(fingerprint, "payload", None)
        if payload:
            files = (payload[0], frozenset(payload[1]))
            if files in self._sized_postings:
                return
            self._sized_postings.add(files)
        if size > 0:
            self._listed_sizes.append(size)
            if row.get("_is_pick"):
                self._pick_listed = size

    def stray_from_pick(self, fingerprint, row):
        """Whether a backup is another post listed under the release's name.

        Its files are not the pick's (``SAME_FILES_SHARE`` of the smaller of
        the two is not shared), its files come to ``_PACK_SIZE_FACTOR`` times
        the pick's or more, or that much less, and its listed size is that far
        from the median listed size of the copies seen so far while the
        pick's is not. A broken post, a mislabelled episode, or one payload
        posted under several release names: none of them is a copy of the
        release, and the size rule of the ranking only sees it when the
        release has three listed copies. False when anything is unknown.
        """
        posting = getattr(fingerprint, "payload", None)
        pick = self._pick_payload
        if not posting or not pick or len(self._listed_sizes) < 3:
            return False
        small, large = sorted((posting[0], pick[0]))
        if small <= 0 or large < small * _PACK_SIZE_FACTOR:
            return False
        if _shared_bytes(posting, pick) >= SAME_FILES_SHARE * small:
            return False
        typical = sorted(self._listed_sizes)[len(self._listed_sizes) // 2]

        def off(size):
            return size <= 0 or not (
                typical / _PACK_SIZE_FACTOR <= size <= typical * _PACK_SIZE_FACTOR
            )

        listed = _size_bytes(row)
        return listed > 0 and off(listed) and not off(self._pick_listed)

    def pack_around_pick(self, fingerprint):
        """Whether a backup is a pack that holds the pick among other files."""
        return holds_more(getattr(fingerprint, "payload", None), self._pick_payload)

    def known_posting(self, fingerprint):
        """Whether ``fingerprint`` is the same posting as one sent or kept."""
        entries = self._fingerprints + [entry for _token, entry in self._pending]
        if not fingerprint or not entries:
            return False
        return any(
            _shares_posting(fingerprint, _load_fingerprint(entry)) for entry in entries
        )

    def remember_posting(self, fingerprint):
        """Hold ``fingerprint`` for this round; its token for ``commit_posting``.

        Only the stored entry is kept (in memory within the budget, else its
        spill file); drop the array itself once this returns. None when there
        is no fingerprint.
        """
        if not fingerprint:
            return None
        self._last_token += 1
        self._pending.append((self._last_token, self._store(fingerprint)))
        return self._last_token

    def commit_posting(self, token):
        """Mark a posting covered for good (its NZB reached NZBGet).

        ``token`` is what ``remember_posting`` returned; a fingerprint array
        that was never remembered is stored directly.
        """
        if token is None:
            return
        if isinstance(token, int):
            for index, (held, entry) in enumerate(self._pending):
                if held == token:
                    del self._pending[index]
                    self._fingerprints.append(entry)
                    return
            return
        if token:
            self._fingerprints.append(self._store(token))

    def end_round(self):
        """Forget postings kept this round that never reached NZBGet.

        A row whose append failed (or whose body couldn't be stored) does not
        block a later phase's mirror of the same posting.
        """
        for _token, entry in self._pending:
            self._forget(entry)
        self._pending = []

    def close(self):
        """Delete any spilled fingerprints (call when the fleet is done)."""
        if self._spill_dir is not None:
            shutil.rmtree(self._spill_dir, ignore_errors=True)
            self._spill_dir = None

    def _store(self, fingerprint):
        """Keep ``fingerprint`` in memory within the budget, else on disk."""
        size = len(fingerprint) * fingerprint.itemsize
        if self._in_memory + size <= self.MEMORY_BUDGET:
            self._in_memory += size
            return fingerprint
        path = self._spill_path()
        if path is not None:
            try:
                with open(path, "wb") as handle:
                    fingerprint.tofile(handle)
                return path
            except OSError:
                _remove_quietly(path)
        # No disk either: keep it (exact dedup beats an unbounded re-grab).
        self._in_memory += size
        return fingerprint

    def _forget(self, entry):
        if isinstance(entry, str):
            _remove_quietly(entry)
        else:
            self._in_memory = max(0, self._in_memory - len(entry) * entry.itemsize)

    def _spill_path(self):
        if self._spill_dir is None:
            for parent in (self.spool_base, None):
                try:
                    self._spill_dir = tempfile.mkdtemp(
                        prefix="nzbdav-fingerprints-", dir=parent
                    )
                    break
                except (OSError, TypeError, ValueError):
                    continue
        if self._spill_dir is None:
            return None
        try:
            handle, path = tempfile.mkstemp(dir=self._spill_dir, suffix=".crc")
        except OSError:
            # Disk full or out of inodes: _store keeps it in memory instead.
            return None
        os.close(handle)
        return path


def _load_fingerprint(entry):
    """An in-memory fingerprint, or one read back from its spill file."""
    if not isinstance(entry, str):
        return entry
    loaded = array("I")
    try:
        with open(entry, "rb") as handle:
            loaded.frombytes(handle.read())
    except OSError:
        return array("I")
    return loaded


class NzbSpool:
    """Unique NZB bodies held on disk until every one has been sent to NZBGet.

    One private ``nzbdav-fleet-*`` folder per batch, under ``base_dir`` (Kodi's
    temp folder) or the system temp directory. A body that cannot be written
    (no folder, disk full) is kept in memory only while the in-memory total
    stays under ``MEMORY_BUDGET``; past it ``save`` returns None and the
    caller drops that backup, so a spool failure never exhausts a CoreELEC
    box's RAM (the pick is always kept). ``close`` deletes the folder and
    everything in it.
    """

    MEMORY_BUDGET = 64 * 1024 * 1024

    def __init__(self, base_dir=None):
        self._dir = None
        # Set by ``degrade`` once the temp disk fills up mid-fleet.
        self._full = False
        self._count = 0
        self._in_memory = 0
        # reserve() runs on the parallel fetch threads.
        self._lock = threading.Lock()
        for parent in (base_dir, None):
            try:
                self._dir = tempfile.mkdtemp(prefix="nzbdav-fleet-", dir=parent)
                break
            except (OSError, TypeError, ValueError):
                continue

    def save(self, body, required=False):
        """Store ``body``; returns a ``load`` handle (a path, the bytes, or None).

        None means the body could be neither written nor held within the
        memory budget: the caller drops that backup (re-fetching it would cost
        another indexer grab on the resolve thread). ``required`` (the pick)
        is always kept, in memory if need be.
        """
        path = self.reserve()
        if path is not None:
            try:
                with open(path, "wb") as handle:
                    handle.write(body)
                return path
            except OSError:
                # A partial write (disk full) must not hold space.
                _remove_quietly(path)
        if not required and self._in_memory + len(body) > self.MEMORY_BUDGET:
            return None
        self._in_memory += len(body)
        return body

    def on_disk(self):
        """Whether new bodies still go to disk (else they are held in memory)."""
        return self._dir is not None and not self._full

    def degrade(self):
        """Stop handing out spool paths (the temp disk filled up mid-fleet).

        Files already spooled stay (and are deleted by ``close``); later
        bodies take the bounded in-memory path.
        """
        self._full = True

    def reserve(self):
        """A fresh file path in the spool folder (thread-safe), or None."""
        if self._dir is None or self._full:
            return None
        with self._lock:
            self._count += 1
            count = self._count
        return os.path.join(self._dir, "{:05d}.nzb".format(count))

    def release(self, handle):
        """Free a handle once its whole send round is done.

        An in-memory body gives its bytes back to the budget; a spooled file is
        deleted, so a capped fleet's later replacement rounds have room on a
        small temp partition.
        """
        if isinstance(handle, (bytes, bytearray)):
            self._in_memory = max(0, self._in_memory - len(handle))
        elif handle:
            _remove_quietly(handle)

    @staticmethod
    def load(handle):
        """The stored body, or None when it can no longer be read."""
        if handle is None or isinstance(handle, (bytes, bytearray)):
            return handle
        try:
            with open(handle, "rb") as stored:
                return stored.read()
        except OSError:
            return None

    def close(self):
        if self._dir is not None:
            shutil.rmtree(self._dir, ignore_errors=True)
            self._dir = None


def _remove_quietly(path):
    """Delete a spool file; a missing or locked one is not an error."""
    try:
        os.remove(path)
    except OSError as exc:
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: NZBGet fleet spool cleanup: {}".format(exc),
            xbmc.LOGDEBUG,
        )


def _stopped(events):
    return any(event is not None and event.is_set() for event in events)


def _fetch_cluster(cluster, fetch, stop_events):
    """Fetch the first listing of ``cluster`` that returns a valid NZB.

    Returns ``(head, payload, fingerprint)``: always the cluster's HEAD (its
    best-ranked listing), so a mirror that supplies the bytes never changes the
    slot's title or DupeScore -- every listing in a cluster is the same
    posting, only the head's download URL failed. A body counts only when it
    parses as an NZB with article Message-IDs, so an HTTP-200 login or
    rate-limit page falls through to the next listing. ``payload`` is a spool
    path or NZB bytes; it and ``fingerprint`` are None when every listing
    failed. Stops between listings once any of ``stop_events`` fires.
    """
    head = cluster[0]
    # A note left by an earlier round's try of this copy is out of date.
    head.pop(nzbget_progress.FETCH_FAILURE, None)
    for member in cluster:
        if _stopped(stop_events):
            break
        if _skip_blocked(fetch, member):
            continue
        result = _try_fetch(fetch, member)
        if isinstance(result, _Failed):
            _note_failure(head, member, result.reason)
            continue
        if result is NOT_FETCHED:
            # Our own limit, not the indexer's reply: nothing is noted, so
            # the dialog does not blame an indexer that was never asked.
            _log_fetch(member, "not asked, no room to hold another NZB in memory")
            continue
        payload, fingerprint = _as_payload(result)
        _log_fetch(member, "ok" if fingerprint else "no usable NZB in the reply")
        if not fingerprint:
            _note_failure(head, member, nzbget_progress.REASON_NOT_NZB)
        if fingerprint:
            # The head keeps the slot; note which listing supplied the bytes,
            # so the dialog names the indexer that delivered, not one that
            # refused.
            head[SUPPLIED_BY] = _indexer(member)
            head.pop(nzbget_progress.FETCH_FAILURE, None)
            return head, payload, fingerprint
    return head, None, None


class _NotFetched:  # pylint: disable=too-few-public-methods
    """A fetch that made no request. Falsy, like the None of an unusable reply."""

    def __bool__(self):
        return False


# What a fetcher returns for a listing it did not ask the indexer for (its
# own limit, such as no room for another in-memory body). The listing counts
# as not delivered, but not as a failure of its indexer.
NOT_FETCHED = _NotFetched()


def _as_payload(result):
    """Normalize a fetch result to ``(payload, fingerprint)``.

    A fetch returns either NZB bytes (fingerprinted here) or an already
    spooled ``(path, fingerprint)`` pair (streamed to disk and fingerprinted
    by the fetch itself).
    """
    if isinstance(result, tuple):
        return result
    if not result:
        return None, None
    fingerprint = posting_fingerprint(result)
    return (result, fingerprint) if fingerprint else (None, None)


# HTTP statuses that mean the indexer refuses this account for now (bad key,
# download allowance used up, rate limit), not that one NZB is missing.
_BLOCK_STATUSES = frozenset((401, 403, 429))


class _Failed:  # pylint: disable=too-few-public-methods
    """A listing's fetch that raised, with its reason code for the dialog."""

    def __init__(self, reason=""):
        self.reason = reason


def _failure_reason(exc):
    """Why a fetch raised, as a ``nzbget_progress`` reason code ("" unknown).

    An HTTP error reply is "http:<status>". A timeout is told from any other
    network error (``URLError`` wraps the socket's own error in ``reason``).
    """
    reason = nzbget_progress.http_reason(getattr(exc, "code", None))
    if reason:
        return reason
    inner = getattr(exc, "reason", None)
    for error in (exc, inner):
        # socket.timeout is its own class before Python 3.10.
        if isinstance(error, (socket.timeout, TimeoutError)):
            return nzbget_progress.REASON_TIMEOUT
    for error in (exc, inner):
        if isinstance(error, OSError):
            return nzbget_progress.REASON_CONNECTION
    return ""


def _note_failure(head, member, reason):
    """Note on the copy's ``head`` which named listing failed first, and why.

    Read by ``FleetReport.dropped`` when no listing of the copy delivers, so
    the dialog names the indexer and the error.
    """
    name = _indexer(member)
    if name and nzbget_progress.FETCH_FAILURE not in head:
        head[nzbget_progress.FETCH_FAILURE] = (name, reason)


def _try_fetch(fetch, member):
    """One listing's fetch result, or a ``_Failed`` (logged) when it raises.

    A refusal (``_BLOCK_STATUSES``) is remembered on ``fetch`` -- in the set
    its play's ``FleetDedup`` shares with every fetcher of that play -- so the
    play's later listings from that indexer are skipped instead of each
    costing a request that will be refused too.
    """
    try:
        return fetch(member["link"])
    except Exception as exc:  # pylint: disable=broad-except
        status = getattr(exc, "code", None)
        blocked = status in _BLOCK_STATUSES and _remember_block(fetch, member)
        _log_fetch(
            member,
            "failed{}, trying the next listing: {}".format(
                " (skipping this indexer for the rest of this play)" if blocked else "",
                redact_text(str(exc)),
            ),
        )
        return _Failed(_failure_reason(exc))


def _indexer(member):
    return str(member.get("indexer") or "").strip()


def _blocked_indexers(fetch, create=False):
    """The indexers that refused this play, kept on its fetcher (or None)."""
    blocked = getattr(fetch, "blocked_indexers", None)
    if blocked is None and create:
        try:
            fetch.blocked_indexers = blocked = set()
        except AttributeError:
            return None  # a fetcher that can't carry state: nothing is skipped
    return blocked


def _remember_block(fetch, member):
    """Note that ``member``'s indexer refused; False when it can't be kept."""
    name = _indexer(member).lower()
    blocked = _blocked_indexers(fetch, create=True) if name else None
    if blocked is None:
        return False
    blocked.add(name)
    return True


def _skip_blocked(fetch, member):
    """True (logged) for a backup listing from an indexer that refused earlier.

    The pick is never skipped: it is the release the user chose, and it is
    fetched first.
    """
    if member.get("_is_pick"):
        return False
    blocked = _blocked_indexers(fetch)
    if not blocked or _indexer(member).lower() not in blocked:
        return False
    _log_fetch(member, "skipped, this indexer refused an NZB earlier in this play")
    return True


def _log_fetch(member, outcome):
    """One log line per listing: which indexer, and how the fetch went."""
    xbmc.log(
        "NeNeTeePee-Stream-Kodi: NZBGet duplicate backup NZB fetch from {}: "
        "{}".format(_indexer(member) or "an unnamed indexer", outcome),
        xbmc.LOGDEBUG,
    )


class _Fetch:
    """One cluster's fetch, run on its own daemon thread or inline.

    A daemon thread per fetch (never a ``ThreadPoolExecutor``, whose workers
    are non-daemon and joined at interpreter exit) keeps an in-flight indexer
    request from delaying Kodi shutdown. When a thread cannot start (thread
    exhaustion on a small box) the fetch is skipped rather than run inline --
    an inline request could not be canceled -- and the cluster reports no body
    (that backup is dropped; for the pick the resolve reports the failure).
    """

    def __init__(self, cluster, fetch, stop_events):
        self._args = (cluster, fetch, stop_events)
        self._done = threading.Event()
        self._value = (cluster[0], None, None)

    def start(self):
        try:
            threading.Thread(
                target=self._run, name="nzbdav-nzbget-prefetch", daemon=True
            ).start()
        except Exception as exc:  # pylint: disable=broad-except
            xbmc.log(
                "NeNeTeePee-Stream-Kodi: NZBGet fleet fetch thread failed to "
                "start, leaving the NZB to NZBGet: {}".format(exc),
                xbmc.LOGWARNING,
            )
            self._done.set()
        return self

    def _run(self):
        try:
            self._value = _fetch_cluster(*self._args)
        finally:
            self._done.set()

    def result(self, stop_events=(), on_wait=None):
        """The fetch's result; abandons the wait once a stop event fires.

        Waits in short slices, calling ``on_wait`` between them (the caller's
        chance to notice a dialog cancel or Kodi shutdown), so a stalled
        indexer never pins the resolve thread for its whole HTTP timeout. An
        abandoned fetch finishes on its daemon thread and is ignored.
        """
        while not self._done.wait(_WAIT_SLICE_SECONDS):
            if on_wait is not None:
                on_wait()
            if _stopped(stop_events):
                return self._value[0], None, None
        return self._value


# How often a wait on an in-flight fetch re-checks for a cancel or shutdown.
_WAIT_SLICE_SECONDS = 0.2


def fetch_cluster_abortable(cluster, fetch, stop_events=(), on_wait=None):
    """Fetch one cluster off-thread and wait abortably; ``(head, body, fp)``."""
    return _Fetch(cluster, fetch, stop_events).start().result(stop_events, on_wait)


def call_abortable(  # pylint: disable=too-many-arguments
    func, stop_events=(), on_wait=None, default=None, on_late=None, deadline=None
):
    """Run ``func()`` on a daemon thread; ``default`` if stopped or failed.

    For a slow NZBGet/indexer call on the resolve thread: the wait re-checks
    ``on_wait``/``stop_events`` every slice, so a dialog cancel or Kodi
    shutdown abandons it at once. A thread that cannot start, or a raising
    ``func``, yields ``default``. ``on_late(value)`` runs on the worker thread
    when ``func`` finishes AFTER the wait was abandoned (e.g. to delete an
    append that landed after a cancel). ``deadline`` (seconds) abandons the
    wait once it passes, like a stop event, returning ``default``.
    """
    done = threading.Event()
    lock = threading.Lock()
    box = {"value": default, "abandoned": False}

    def _run():
        try:
            box["value"] = func()
        except Exception as exc:  # pylint: disable=broad-except
            xbmc.log(
                "NeNeTeePee-Stream-Kodi: NZBGet fleet call failed: {}".format(
                    redact_text(str(exc))
                ),
                xbmc.LOGDEBUG,
            )
        finally:
            with lock:
                done.set()
                late = box["abandoned"]
        if late and on_late is not None:
            on_late(box["value"])

    try:
        threading.Thread(target=_run, name="nzbdav-nzbget-lookup", daemon=True).start()
    except Exception as exc:  # pylint: disable=broad-except
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: NZBGet fleet lookup thread failed to start: "
            "{}".format(exc),
            xbmc.LOGWARNING,
        )
        return default
    give_up_at = None if deadline is None else time.monotonic() + deadline
    while not done.wait(_WAIT_SLICE_SECONDS):
        if on_wait is not None:
            on_wait()
        overdue = give_up_at is not None and time.monotonic() >= give_up_at
        if overdue or _stopped(stop_events):
            with lock:
                if not done.is_set():
                    box["abandoned"] = True
                    return default
            break
    return box["value"]


def prefetched_clusters(  # pylint: disable=too-many-arguments
    clusters,
    fetch,
    cancel_event=None,
    window=PREFETCH_WINDOW,
    demand=None,
    on_wait=None,
):
    """Yield ``(head, body, fingerprint)`` per cluster in order, ``window`` ahead.

    Fetches overlap on daemon threads while results are consumed strictly in
    rank order (DupeScores stay rank-ordered) and at most ``window`` bodies are
    held in memory at once. ``demand`` (a zero-arg callable, or None for
    unbounded) reports how many more items the caller can still use: fetches
    in flight never exceed it, so a capped round never grabs an NZB it will
    not consume. ``on_wait`` (optional) is called while waiting on a slow fetch,
    so the caller can raise ``cancel_event`` on a dialog cancel or Kodi
    shutdown. Stops early once ``cancel_event`` fires. Closing the generator
    (a cancel, or the caller's cap being met) stops every in-flight fetch from
    moving on to its cluster's next listing and starts no new ones.
    """
    # ``window`` may be a callable re-read before each refill (the fleet
    # serializes fetches once its spool can only hold bodies in memory).
    window_of = window if callable(window) else (lambda: window)
    stop = threading.Event()
    stop_events = (cancel_event, stop)
    pending = collections.deque()
    remaining = iter(clusters)

    def _wanted():
        size = max(1, int(window_of()))
        limit = demand() if demand is not None else None
        return size if limit is None else max(0, min(size, limit))

    def _refill():
        while len(pending) < _wanted():
            cluster = next(remaining, None)
            if cluster is None:
                return
            pending.append(_Fetch(cluster, fetch, stop_events).start())

    try:
        _refill()
        while pending:
            # Hand the item over without keeping a local reference: a caller
            # that stops consuming (its round's demand met) leaves this frame
            # suspended, and a still-bound ``item`` would pin the yielded NZB
            # body (up to 100 MiB for the pick) through the whole send.
            ready = [pending.popleft().result(stop_events, on_wait)]
            if _stopped(stop_events):
                return
            yield ready.pop()
            # Refill only once the caller asks for more, and only up to what
            # it can still use: a caller that stops here never pays for
            # another grab.
            _refill()
    finally:
        stop.set()
