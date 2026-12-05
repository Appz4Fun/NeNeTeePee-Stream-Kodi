# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors
"""What the NZBGet dialogs say while copies are collected, sent and downloaded.

While the NZBs are downloaded, the count is followed by the same two lines
the send stage shows, filling in as each copy arrives.

While the copies are handed to NZBGet (its health check can take most of a
minute) the dialog says what is being sent and what was left out:

    Sending 6 NZBs to NZBGet...
    abNZB, altHUB, Ninjacentral, Square Eyed, Zurg x2
    Not sent: Digital Carnage refused 1, 1 duplicate upload

A copy whose NZB could not be downloaded is named with its indexer and the
error ("Not sent: NZBgeek failed 1 (HTTP 502)"), so a failing indexer is not
mistaken for one that refuses the account.

While a copy downloads it shows these lines, as many as the dialog has room
for (eight in the add-on's own dialog, four in Kodi's):

    Copy 2 of 12 (abNZB, 4 days) - downloading 43%
    4.5 of 10.4 GB - 62 MB/s - about 1m 35s left
    Copy 1 failed: too many missing articles
    155 articles missing - 155 recovered from backups
    Parity: 3.7 GB on hold - not needed so far
    Backups: 2 twins, 3 alts
    Not sent: Digital Carnage refused 1

The sizes and the percent leave out the parity NZBGet keeps on hold: it
queues a release's extra par2 volumes paused and fetches only what a repair
asks for. When a repair does ask, the parity line turns into what was taken
off hold and a line under it gives the block counts NZBGet logged:

    Parity: 1.2 of 3.7 GB taken off hold for repair
    Repair needs 112 parity blocks - 128 requested

The first line names the copy being followed (the pick is copy 1; every
failover to a backup counts one up), the indexer that supplied it and its
age, and the stage NZBGet reports. The second line is the size, speed and
time left while it downloads; after the download it is how long the stage has
run and, when the server gives the stage's progress, how long is left
("25s so far - about 33s left"), so a long repair, unpack, move or script is
not mistaken for a hang.

More lines follow, the most important first: the most recent copy that
failed; the articles no server had and what the server recovered for them
from a twin or an alt or by stream repair; the parity; what the backups are
(a twin is a byte-identical copy the server can borrow missing articles from,
an alt is another upload kept as a fallback); and what was never sent.

Everything here is presentation: it reads the poll ``state`` and the fleet's
``FleetReport`` and never changes what the poll does. The speed is worked out
from the progress between polls, so no extra NZBGet call is made.
"""

import re
import time

from resources.lib.http_util import calculate_age
from resources.lib.i18n import fmt, string

# NZBGet ``listgroups`` statuses -> the stage shown on the first line.
_STAGE_STRINGS = {
    "QUEUED": 30640,
    "PAUSED": 30640,
    "PP_QUEUED": 30641,
    "LOADING_PARS": 30641,
    "VERIFYING_SOURCES": 30641,
    "VERIFYING_REPAIRED": 30641,
    "REPAIRING": 30642,
    "RENAMING": 30643,
    "UNPACKING": 30643,
    "MOVING": 30644,
    "EXECUTING_SCRIPT": 30679,
    "STREAM_REPAIRING": 30680,
    "PP_FINISHED": 30645,
}
_DOWNLOADING = frozenset(("DOWNLOADING", "FETCHING"))

# NZBGet history statuses -> why a copy failed. The part after the slash
# decides; "DELETED/HEALTH" and "FAILURE/HEALTH" read the same. Pairs, not a
# dict literal: a scanner reads a "PASSWORD" key beside a value as a secret.
_REASON_STRINGS = dict(
    (
        ("HEALTH", 30654),
        ("PAR", 30655),
        ("REPAIRABLE", 30655),
        ("UNPACK", 30656),
        ("PASSWORD", 30657),
        ("DISK", 30658),
        ("SPACE", 30658),
        ("DUPE", 30659),
        ("COPY", 30659),
        ("DAMAGED", 30660),
        ("BAD", 30660),
        ("MOVE", 30662),
        ("FETCH", 30663),
        ("SCAN", 30663),
        ("MANUAL", 30664),
    )
)
_GENERIC_REASON = 30661

# The speed is averaged over the samples of about this many seconds.
_RATE_WINDOW = 30.0
_MB_PER_GB = 1024.0


class FleetReport:
    """What happened to each copy while one play collected its NZBs.

    Filled in by the collector (kept, dropped, duplicate) and read by the
    dialog text below. ``blocked`` is the play's set of indexers that refused
    an NZB (``FleetDedup.blocked_indexers``): a dropped copy from one of them
    is reported as refused by that indexer, any other as not downloaded, by
    indexer and error when the fetch noted them (``FETCH_FAILURE``).
    """

    def __init__(self, blocked=None):
        self.sent = []  # indexer name per kept copy, in the order kept
        self._rows = []  # the kept rows; each gets ``_nzbid`` once accepted
        self.refused = {}  # indexer name -> copies dropped after it refused
        # Copies whose download failed: (indexer name, reason code) -> count.
        self.failures = {}
        self.failed = 0  # copies dropped with no indexer or error on record
        self.duplicates = 0  # copies that were the same posting as a kept one
        # Listings not downloaded at all: another indexer's listing of an
        # upload already in hand (same size, posted within two minutes).
        self.mirrors = 0
        self._mirror_links = set()
        # Copies downloaded and found to be a pack that holds the release
        # among other files (a season listed under one episode's name).
        self.packs = 0
        # Copies downloaded and found to be another post under the release's
        # name: files of their own, at a size far from the release's.
        self.strays = 0
        self._blocked = blocked if blocked is not None else set()

    @staticmethod
    def _indexer(row):
        return str((row or {}).get("indexer") or "").strip()

    def kept(self, row):
        # The listing that supplied the NZB, when a mirror stood in for the
        # release's first listing (``nzbget_fleet_dedup.SUPPLIED_BY``).
        supplier = str((row or {}).get("_supplied_by") or "").strip()
        self.sent.append(supplier or self._indexer(row))
        if isinstance(row, dict):
            self._rows.append(row)

    def copy_source(self, nzbid):
        """ "abNZB, 4 days" for the kept copy NZBGet knows as ``nzbid``, or "".

        The indexer that supplied the copy and how long ago it was posted.
        Empty for a job this play did not send (an adopted download).
        """
        if nzbid is None:
            return ""
        for row, name in zip(self._rows, self.sent):
            if str(row.get("_nzbid")) == str(nzbid):
                age = calculate_age(row.get("pubdate") or "") or row.get("age") or ""
                return ", ".join(part for part in (name, str(age)) if part)
        return ""

    def duplicate(self):
        self.duplicates += 1

    def pack(self):
        self.packs += 1

    def stray(self):
        self.strays += 1

    def mirror(self, row):
        """Count ``row`` as a second listing of an upload, once per listing.

        The play groups its listings more than once (a refill, a later
        phase), so a listing is remembered by its link.
        """
        link = (row or {}).get("link") if isinstance(row, dict) else None
        key = link if isinstance(link, str) and link else id(row)
        if key not in self._mirror_links:
            self._mirror_links.add(key)
            self.mirrors += 1

    def dropped(self, row):
        name = self._indexer(row)
        if name and name.lower() in self._blocked:
            self.refused[name] = self.refused.get(name, 0) + 1
            return
        failure = _fetch_failure(row)
        if failure:
            self.failures[failure] = self.failures.get(failure, 0) + 1
        else:
            self.failed += 1

    def not_sent(self):
        """How many copies were found but not kept."""
        return (
            sum(self.refused.values())
            + sum(self.failures.values())
            + self.failed
            + self.duplicates
            + self.packs
            + self.strays
        )

    def found(self):
        return len(self.sent) + self.not_sent()


# A backup NZBGet holds in history and can still promote on a failover.
_PARKED_STATUS = "DELETED/DUPE"

# The indexer line stops adding names past this many characters.
_INDEXER_LINE_WIDTH = 64

# Row key: why a copy's NZB could not be downloaded, as ``(indexer name,
# reason code)``. Set by the fetch (``nzbget_fleet_dedup``) on the copy's
# first listing and read by ``FleetReport.dropped``.
FETCH_FAILURE = "_fetch_failure"

# Reason codes of a failed NZB download. An HTTP error is "http:<status>".
REASON_TIMEOUT = "timeout"
REASON_CONNECTION = "connection"
REASON_NOT_NZB = "not_nzb"
_FETCH_REASON_STRINGS = {
    REASON_TIMEOUT: 30805,
    REASON_CONNECTION: 30806,
    REASON_NOT_NZB: 30807,
}


def http_reason(status):
    """The reason code of an HTTP error reply, or "" for no real status."""
    if (
        isinstance(status, int)
        and not isinstance(status, bool)
        and 100 <= status <= 599
    ):
        return "http:{}".format(status)
    return ""


def fetch_reason_text(code):
    """ "HTTP 502", "timed out", "no connection", "not an NZB", or ""."""
    code = code if isinstance(code, str) else ""
    if code.startswith("http:") and code[5:].isdigit():
        return fmt(30804, code[5:])
    string_id = _FETCH_REASON_STRINGS.get(code)
    return string(string_id) if string_id else ""


def _fetch_failure(row):
    """``(indexer name, reason code)`` noted on a dropped copy, or None.

    A row read back from a JSON cache carries the pair as a list, so both
    shapes count; anything else is ignored.
    """
    noted = row.get(FETCH_FAILURE) if isinstance(row, dict) else None
    if not isinstance(noted, (tuple, list)) or len(noted) != 2:
        return None
    name, code = noted
    if not isinstance(name, str) or not name.strip():
        return None
    return name.strip(), code if isinstance(code, str) else ""


def indexers_line(report, wide=False):
    """ "abNZB, altHUB, Zurg x2": where the kept copies came from, or "".

    Kodi's progress dialog has one narrow line for it, so the names stop at
    ``_INDEXER_LINE_WIDTH`` characters with "+2 more". The add-on's own
    dialog wraps its text (``wide``), so every indexer is named.
    """
    counts = {}
    for name in getattr(report, "sent", None) or []:
        if name:
            counts[name] = counts.get(name, 0) + 1
    labels = [
        fmt(30667, name, count) if count > 1 else name
        for name, count in sorted(counts.items(), key=lambda item: item[0].lower())
    ]
    shown = []
    for index, label in enumerate(labels):
        if not wide and shown and len(", ".join(shown + [label])) > _INDEXER_LINE_WIDTH:
            shown.append(fmt(30489, len(labels) - index))
            break
        shown.append(label)
    return ", ".join(shown)


def not_sent_line(report, mirrors=True):
    """ "Not sent: Digital Carnage refused 1, 11 duplicate uploads", or "".

    A copy whose download failed is named with its indexer and the error
    ("NZBgeek failed 1 (HTTP 502)"); one with neither on record is counted as
    "1 could not be downloaded".

    The duplicate count is every listing that was the same upload as a copy
    kept: the ones never downloaded (another indexer's listing of it, unless
    ``mirrors`` is False) and the ones downloaded and then found to be the
    same posting.
    """
    if not isinstance(report, FleetReport):
        return ""
    duplicates = report.duplicates + (report.mirrors if mirrors else 0)
    parts = [
        fmt(30669, name, count)
        for name, count in sorted(report.refused.items(), key=lambda i: i[0].lower())
    ]
    parts.extend(_failure_parts(report))
    if report.failed:
        parts.append(fmt(30670, report.failed))
    if duplicates:
        parts.append(_counted(duplicates, 30671, 30672))
    if report.packs:
        parts.append(_counted(report.packs, 30771, 30772))
    if report.strays:
        parts.append(_counted(report.strays, 30787, 30788))
    return fmt(30668, ", ".join(parts)) if parts else ""


def _failure_parts(report):
    """["NZBgeek failed 1 (HTTP 502)", ...] for the downloads that failed."""
    failures = getattr(report, "failures", None) or {}
    parts = []
    for (name, code), count in sorted(
        failures.items(), key=lambda item: (item[0][0].lower(), item[0][1])
    ):
        reason = fetch_reason_text(code)
        parts.append(
            fmt(30803, name, count, reason) if reason else fmt(30808, name, count)
        )
    return parts


def collecting_message(report, done, total, wide=False):
    """The dialog text while the copies' NZBs are downloaded.

    The count is of uploads. Beside it, how many more listings are not being
    downloaded because another indexer lists the same upload ("Downloading
    NZBs 3 of 10 - not downloading 10 duplicates"); one of those is still
    tried if its upload's first listing fails. Under it: the indexers that
    have delivered so far, and anything already refused, not downloaded or
    found to be a duplicate.
    """
    count = fmt(30616, done, total)
    mirrors = getattr(report, "mirrors", 0) if isinstance(report, FleetReport) else 0
    if mirrors:
        # Listings of uploads already being fetched from another indexer.
        count = "{} - {}".format(count, _counted(mirrors, 30696, 30697))
    lines = [
        count,
        indexers_line(report, wide),
        not_sent_line(report, mirrors=False),
    ]
    return "[CR]".join(line for line in lines if line)


def sending_message(report, total, wide=False):
    """The dialog text while the copies are handed to NZBGet."""
    lines = [fmt(30617, total), indexers_line(report, wide), not_sent_line(report)]
    return "[CR]".join(line for line in lines if line)


def backup_kinds(rows, owned, current):
    """Count the owned backups NZBGet marked as twins or alts.

    ``rows`` are history rows; a server that sets no ``DupeKind`` parameter
    (stock NZBGet) yields ``{}``. Only a parked backup counts: a
    ``DELETED/DUPE`` row the server can still promote. ``current`` (the copy
    being downloaded) is not a backup, and a copy that was promoted and failed
    keeps its mark but is no longer one.
    """
    wanted = {str(nzbid) for nzbid in owned or [] if str(nzbid) != str(current)}
    kinds = {}
    for row in rows or []:
        if not isinstance(row, dict) or str(row.get("NZBID")) not in wanted:
            continue
        if str(row.get("Status") or "").upper() != _PARKED_STATUS:
            continue
        for parameter in row.get("Parameters") or []:
            if isinstance(parameter, dict) and parameter.get("Name") == "DupeKind":
                kind = str(parameter.get("Value") or "").lower()
                key = "twin" if kind.startswith("twin") else "alt" if kind else ""
                if key:
                    kinds[key] = kinds.get(key, 0) + 1
    return kinds


def kinds_line(kinds):
    """ "Backups: 2 twins, 3 alts", or "" when the server did not say."""
    parts = []
    if (kinds or {}).get("twin"):
        parts.append(_counted(kinds["twin"], 30674, 30675))
    if (kinds or {}).get("alt"):
        parts.append(_counted(kinds["alt"], 30676, 30677))
    return fmt(30673, ", ".join(parts)) if parts else ""


def _counted(count, one_id, many_id):
    return string(one_id) if count == 1 else fmt(many_id, count)


def record_failure(state, status):
    """Remember that the copy being followed failed, and why."""
    failed = state.setdefault("failed", [])
    failed.append((copy_number(state), str(status or "")))


def next_copy(state):
    """A backup took over: count the copy up and forget the old speed."""
    state["copy_number"] = copy_number(state) + 1
    state.pop("rate_samples", None)


def copy_number(state):
    """The copy being followed: 1 for the pick, +1 per failover."""
    number = state.get("copy_number", 1)
    return number if isinstance(number, int) and number > 0 else 1


def total_copies(fleet):
    """How many copies this download sent to NZBGet, or 0 when unknown."""
    owned = (fleet or {}).get("owned_nzbids")
    if owned is None:
        return 0
    try:
        return len(list(owned() or []))
    except Exception:  # pylint: disable=broad-except
        return 0


def failure_reason(status):
    """A short reason for an NZBGet history status ("FAILURE/HEALTH")."""
    detail = str(status or "").upper().rsplit("/", 1)[-1]
    msg_id = _REASON_STRINGS.get(detail)
    if msg_id is not None:
        return string(msg_id)
    return fmt(_GENERIC_REASON, str(status or "").upper() or "FAILURE")


def _copy_label(state, fleet):
    number = copy_number(state)
    total = total_copies(fleet)
    if total >= number and total > 1:
        label = fmt(30637, number, total)
    else:
        label = fmt(30638, number)
    report = (fleet or {}).get("report")
    source = (
        report.copy_source(state.get("current"))
        if isinstance(report, FleetReport)
        else ""
    )
    return fmt(30681, label, source) if source else label


# A stage's running time is shown once it has lasted this long.
_STAGE_TIME_FROM = 5


def _stage(group, state=None):
    """ "downloading 43%", "unpacking 43%", "unpacking - part 13 of 45"."""
    status = str(group.get("status") or "").upper()
    if status in _DOWNLOADING:
        return fmt(30639, group.get("percent", 0))
    label = string(_STAGE_STRINGS.get(status, 30645))
    percent = stage_percent(group)
    if percent is not None:
        return "{} {}%".format(label, percent)
    part, total = unpack_part(state, group)
    if part and total:
        return fmt(30703, label, part, total)
    if part:
        return fmt(30704, label, part)
    return label


def _stage_time_line(group, state=None, now=None):
    """ "25s so far - about 33s left" for a post-processing stage, or "".

    The time left is worked out from the stage's own progress when NZBGet
    reports a percent for it (a repair). An unpack reports none, only the
    archive volume it is on: its time left is worked out from how long the
    volumes seen so far took (``note_unpack``).
    """
    if str(group.get("status") or "").upper() in _DOWNLOADING:
        return ""
    seconds = _megabytes(group.get("post_seconds"))
    parts = []
    if seconds >= _STAGE_TIME_FROM:
        parts.append(fmt(30687, _duration(seconds)))
    percent = stage_percent(group)
    if percent is not None:
        if parts:
            parts.append(fmt(30648, _duration(seconds * (100 - percent) / percent)))
    else:
        left = unpack_seconds_left(state, group, now)
        if left is not None:
            parts.append(fmt(30648, _duration(left)))
    return " - ".join(parts)


# --- an unpack's progress, from the volume it is on -------------------------

# "Extracting from name.part13.rar" (or the old "name.r11"): the archive and
# its volume. The same suffixes mark a downloaded file as a volume.
_VOLUME_SUFFIX = r"(?:\.part(\d+)\.rar|\.r(\d{2,3})|\.rar)\s*$"
_EXTRACTING = re.compile(r"Extracting from (.*?)" + _VOLUME_SUFFIX, re.IGNORECASE)
# A downloaded file's log line ends with its name.
_DOWNLOADED_FILE = re.compile(r"Successfully downloaded .*?([^/\\]+)$")
_VOLUME_NAME = re.compile(r"^(.*?)" + _VOLUME_SUFFIX, re.IGNORECASE)
# The pace is taken over the volumes seen since this many seconds ago at
# most, so a slow start (the disk busy with another copy) does not set it.
_PACE_WINDOW = 300


def _archive(name):
    """An archive's name without folders, for matching it across texts."""
    return re.split(r"[/\\]", str(name or "").strip())[-1].lower()


def _volume(text):
    """``(archive, volume)`` an "Extracting from ..." text names, or None.

    The volume is counted from 1: name.rar is the first of the old naming,
    name.r00 the second.
    """
    match = _EXTRACTING.search(str(text or ""))
    if not match:
        return None
    if match.group(2):
        number = int(match.group(2))
    elif match.group(3):
        number = int(match.group(3)) + 2
    else:
        number = 1
    return (_archive(match.group(1)), number) if number > 0 else None


def _volume_number(text):
    """Which volume an "Extracting from ..." text names, counted from 1."""
    found = _volume(text)
    return found[1] if found else None


def rar_volumes(log_lines):
    """How many RAR volumes each archive of a download has, or None.

    ``{archive: volumes}`` from the download's log: one "Successfully
    downloaded .../name.part07.rar" line per file. A job can hold several
    archives, each with its own volumes. None when the log names no volume
    (files still obfuscated, or no RAR).
    """
    volumes = {}
    for line in log_lines or ():
        if not isinstance(line, str):
            continue
        match = _DOWNLOADED_FILE.search(line.strip())
        name = _VOLUME_NAME.match(match.group(1)) if match else None
        if name:
            volumes.setdefault(_archive(name.group(1)), set()).add(
                match.group(1).lower()
            )
    return {archive: len(files) for archive, files in volumes.items()} or None


def note_unpack(state, group, now=None):
    """Remember when the unpack moved on to each volume, for the time left.

    Called on every poll. The marks are kept per followed copy and per
    archive: they start again when the unpack moves to the job's next
    archive, and are dropped when the copy changes or the job leaves the
    unpack.
    """
    if not isinstance(state, dict):
        return
    now = time.monotonic() if now is None else now
    unpacking = str(group.get("status") or "").upper() == "UNPACKING"
    found = _volume(group.get("post_text")) if unpacking else None
    if found is None:
        if not unpacking:
            state.pop("unpack", None)
        return
    archive, part = found[0], found[1]
    seen = state.get("unpack")
    copy = state.get("current")
    if not isinstance(seen, dict) or seen.get("copy") != copy:
        seen = {"copy": copy, "archive": archive, "marks": [], "reads": 0}
        seen["totals"] = None
        state["unpack"] = seen
    marks = seen["marks"]
    if seen.get("archive") != archive or (marks and part < marks[-1][0]):
        seen["archive"] = archive
        del marks[:]
    if not marks or part > marks[-1][0]:
        marks.append((part, now))
        del marks[:-64]


def unpack_part(state, group):
    """``(volume, of how many)`` for the unpack being followed, or Nones.

    The count is the current archive's own. It is left out when the log did
    not name that archive, or names fewer volumes than the one in hand.
    """
    seen = state.get("unpack") if isinstance(state, dict) else None
    if (
        not isinstance(seen, dict)
        or not seen.get("marks")
        or str(group.get("status") or "").upper() != "UNPACKING"
    ):
        return None, None
    part = seen["marks"][-1][0]
    totals = seen.get("totals")
    total = totals.get(seen.get("archive")) if isinstance(totals, dict) else None
    if not _is_count(total) or total < part:
        total = None
    return part, total


def unpack_seconds_left(state, group, now=None):
    """Seconds until the unpack is through its last volume, or None.

    From the pace of the volumes seen in the last few minutes: at least two
    volume changes, and the total must be known.
    """
    part, total = unpack_part(state, group)
    if not part or not total:
        return None
    now = time.monotonic() if now is None else now
    marks = [m for m in state["unpack"]["marks"] if now - m[1] <= _PACE_WINDOW]
    if len(marks) < 3:
        marks = state["unpack"]["marks"][-3:]
    if len(marks) < 3 or marks[-1][0] == marks[0][0]:
        return None
    pace = (marks[-1][1] - marks[0][1]) / float(marks[-1][0] - marks[0][0])
    left = (total - part + 1) * pace - (now - marks[-1][1])
    return max(left, 0.0)


def health_line(group):
    """ "155 articles missing - 155 recovered from backups", or "".

    What no server had, and what the server got back from the release's other
    copies: whole articles from a twin or alt, or bytes rebuilt by stream
    repair. Nothing on a clean download.
    """
    missing = int(_megabytes(group.get("failed_articles")))
    recovered = int(_megabytes(group.get("recovered_articles")))
    rebuilt_mb = int(_megabytes(group.get("recovered_mb")))
    parts = []
    if missing:
        parts.append(_counted(missing, 30682, 30683))
    if recovered:
        parts.append(fmt(30684, recovered))
    elif rebuilt_mb:
        parts.append(fmt(30685, rebuilt_mb))
    if group.get("live_repairing") is True:
        parts.append(string(30686))
    return " - ".join(parts)


def stage_percent(group):
    """The post-processing stage's own percent (1 to 99), or None.

    None while downloading, and for a stage NZBGet gives no progress for (a
    move, a script): the bar then keeps the download's 100%.
    """
    if str(group.get("status") or "").upper() in _DOWNLOADING:
        return None
    percent = _megabytes(group.get("post_percent"))
    return int(percent) if 1 <= percent <= 99 else None


def _megabytes(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return number if number > 0 else 0.0


def _rate(state, downloaded, now):
    """MB per second over the recent polls, or 0.0 with too little to go on."""
    samples = state.setdefault("rate_samples", [])
    if samples and downloaded < samples[-1][1]:
        # The counter went back: another job, or NZBGet restarted it.
        del samples[:]
    samples.append((now, downloaded))
    while len(samples) > 2 and now - samples[0][0] > _RATE_WINDOW:
        samples.pop(0)
    elapsed = now - samples[0][0]
    if elapsed <= 0:
        return 0.0
    return max(downloaded - samples[0][1], 0.0) / elapsed


def _duration(seconds):
    """ "45s", "1m 35s", "2h 5m"."""
    seconds = int(max(seconds, 0))
    if seconds < 60:
        return "{}s".format(seconds)
    minutes, seconds = divmod(seconds, 60)
    if minutes < 60:
        return "{}m {}s".format(minutes, seconds)
    hours, minutes = divmod(minutes, 60)
    return "{}h {}m".format(hours, minutes)


def _size(megabytes):
    """ "3.7 GB", or "350 MB" under a tenth of a gigabyte."""
    if megabytes < _MB_PER_GB / 10:
        return fmt(30692, int(round(megabytes)))
    return fmt(30691, "{:.1f}".format(megabytes / _MB_PER_GB))


def _parity_hold(state, group):
    """(on hold now, the most that was on hold) for the copy being followed.

    The most seen is the parity the release came with; what is no longer on
    hold was taken off for a repair. Kept per followed copy: a backup that
    takes over starts its own count.
    """
    held = _megabytes(group.get("parity_hold_mb"))
    seen = state.setdefault("parity_seen", {})
    copy = state.get("current")
    if seen.get("copy") != copy:
        seen.clear()
        seen["copy"] = copy
    seen["most"] = max(seen.get("most", 0.0), held)
    return held, seen["most"]


def parity_requested(state, group):
    """Megabytes of parity taken off hold for the copy being followed."""
    held, most = _parity_hold(state, group)
    return max(most - held, 0.0)


def parity_lines(state, group):
    """The parity line and, when a repair asked for blocks, the block line.

    Nothing for a release with no parity on hold (none posted, or a server
    set to download all of it).
    """
    held, most = _parity_hold(state, group)
    if most < 1:
        return []
    requested = most - held
    if requested < 1:
        return [fmt(30688, _size(held))]
    lines = [fmt(30689, _size(requested), _size(most))]
    blocks = state.get("parity_blocks") or {}
    needed = blocks.get("needed")
    asked = blocks.get("requested")
    if _is_count(needed) and needed > 0:
        if _is_count(asked) and asked > 0:
            lines.append(fmt(30690, needed, asked))
        else:
            lines.append(fmt(30693, needed))
    return lines


# NZBGet's log lines for a repair: how many blocks it is short of, and each
# par2 volume it takes off hold ("...vol015+16.par2" holds 16 blocks).
_BLOCKS_NEEDED = re.compile(r"Need more (\d+) par-block")
_VOLUME_UNPAUSED = re.compile(
    r"Unpausing .*\.vol\d+\+(\d+)\.par2 for par-recovery", re.IGNORECASE
)


def parity_blocks(log_lines):
    """What a download's log says its repair needs, or None when it says nothing.

    ``needed`` is the count in the first "Need more N par-block(s)" line, the
    blocks the repair was short of when it began asking. ``requested`` is
    the blocks in the par2 volumes taken off hold for it, which is never
    fewer: volumes come in fixed sizes.
    """
    needed = None
    requested = 0
    for line in log_lines or ():
        if not isinstance(line, str):
            continue
        match = _BLOCKS_NEEDED.search(line)
        if match and needed is None:
            needed = int(match.group(1))
        match = _VOLUME_UNPAUSED.search(line)
        if match:
            requested += int(match.group(1))
    if needed is None and not requested:
        return None
    return {
        "needed": needed if needed is not None else requested,
        "requested": requested,
    }


def _size_line(state, group, now):
    """ "4.5 of 10.4 GB - 62 MB/s - about 1m 35s left", or "" when unknown.

    The total leaves out the parity on hold, which the download will not
    fetch unless a repair asks for it.
    """
    total = _megabytes(group.get("total_mb"))
    total = max(total - _megabytes(group.get("parity_hold_mb")), 0.0) or total
    downloaded = min(_megabytes(group.get("downloaded_mb")), total)
    if not total:
        return ""
    parts = [
        fmt(
            30646,
            "{:.1f}".format(downloaded / _MB_PER_GB),
            "{:.1f}".format(total / _MB_PER_GB),
        )
    ]
    if str(group.get("status") or "").upper() in _DOWNLOADING:
        rate = _rate(state, downloaded, now)
        if rate >= 0.05:
            parts.append(fmt(30647, "{:.1f}".format(rate) if rate < 10 else int(rate)))
            parts.append(fmt(30648, _duration((total - downloaded) / rate)))
    return " - ".join(parts)


def failed_line(state):
    """ "Copy 1 failed: ...", or the count and last reason, or ""."""
    failed = state.get("failed") or []
    if not failed:
        return ""
    number, status = failed[-1]
    reason = failure_reason(status)
    if len(failed) == 1:
        return fmt(30649, number, reason)
    return fmt(30650, len(failed), reason)


# Kodi's progress dialog shows at most this many lines; beyond the copy line
# and the size or time line, the most important of the rest are kept. The
# add-on's own dialog says how many it has room for (``max_lines``).
_MAX_LINES = 4


def progress_message(state, group, fleet=None, now=None, max_lines=None):
    """The dialog text for a copy that is in NZBGet's queue."""
    now = time.monotonic() if now is None else now
    if not _is_count(max_lines) or max_lines < _MAX_LINES:
        max_lines = _MAX_LINES
    downloading = str(group.get("status") or "").upper() in _DOWNLOADING
    head = [
        "{} - {}".format(_copy_label(state, fleet), _stage(group, state)),
        # While it downloads: size, speed, time left. After: how long the
        # stage has run and how long is left, from the stage's own progress
        # or, for an unpack, from the pace of its volumes.
        (
            _size_line(state, group, now)
            if downloading
            else _stage_time_line(group, state, now)
        ),
    ]
    # In order of importance: a copy that failed, articles that were missing,
    # the parity, what the backups are, what was never sent.
    rest = (
        [failed_line(state), health_line(group)]
        + parity_lines(state, group)
        + [
            kinds_line(state.get("backup_kinds")),
            not_sent_line((fleet or {}).get("report")),
        ]
    )
    lines = [line for line in head if line]
    lines += [line for line in rest if line][: int(max_lines) - len(lines)]
    return "[CR]".join(lines)


def waiting_message(state):
    """The dialog text between copies: why the last one failed, then waiting.

    Empty when no copy has failed, so the caller keeps its own text for the
    short gap between a job leaving the queue and reaching the history.
    """
    line = failed_line(state)
    if not line:
        return ""
    return "{}[CR]{}".format(line, string(30651))


def ready_toast(copies, health=None, report=None):
    """The short toast once NZBGet accepts the copies.

    No brackets and no commas: the notification call replaces both with
    look-alike characters most skin fonts cannot draw, and the toast is
    narrow, so the long sentence lost its last characters ("(100% health)"
    showed as "(10"). When fewer copies are usable than were found (one
    refused, one a duplicate, one dead on the server) it says so:
    "6 of 8 copies ready".
    """
    found = report.found() if isinstance(report, FleetReport) else 0
    if not _is_count(copies) or copies < 1:
        label = string(30666)
    elif found > copies:
        label = fmt(30678, copies, found)
    elif copies == 1:
        label = string(30653)
    else:
        label = fmt(30652, copies)
    if _is_count(health) and health >= 0:
        return fmt(30665, label, int(health))
    return label


def _is_count(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)
