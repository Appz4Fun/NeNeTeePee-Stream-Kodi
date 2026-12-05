# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors
# pylint: disable=cyclic-import,unused-import

"""NZBGet backend resolver: submit to NZBGet, wait, play from SMB.

Reached only when the playback backend is NZBGet; ``resolver.resolve`` delegates
here. Honors the same ``setResolvedUrl``-on-failure contract as the nzbdav
path: exactly one resolution per exit, failures resolve False.
"""

import contextlib
import hashlib
import os
import threading
import time
from urllib.parse import unquote

import xbmc
import xbmcgui
import xbmcplugin

from resources.lib import (
    nzb_cache,
    nzbget_api,
    nzbget_dialog,
    nzbget_progress,
    nzbget_submit_ledger,
    playback_backend,
)
from resources.lib.download_ledger import record_download
from resources.lib.http_util import notify as _notify
from resources.lib.http_util import redact_text as _redact_text
from resources.lib.i18n import addon_name as _addon_name
from resources.lib.i18n import fmt as _fmt  # noqa: F401  (nzbget_bulk uses it)
from resources.lib.i18n import string as _string
from resources.lib.nzbget_resolver_dupes import (  # noqa: E402,F401
    _HEALTHCHECK_LOCK,
    _HEALTHCHECK_WARNED,
    _MAX_EXTRA_BACKUPS,
    _MAX_VETO_REPLACEMENTS,
    _append_one_backup,
    _canceled_resolve_nzbids,
    _canceled_resolve_split,
    _copy_vetoed_after_append,
    _dupe_check_disabled,
    _extra_backups_from_loader,
    _fill_done,
    _fleet_spool_base,
    _hydra_uploads_for_fleet,
    _is_copy_failure,
    _is_copy_veto_status,
    _load_extra_candidates,
    _pick_rescue_callable,
    _preexisting_success_ids,
    _read_poll_interval,
    _rescue_late,
    _rescue_or_exhausted,
    _rescue_plain_pick,
    _submit_candidates,
    _usable_backup_link,
    _warn_if_healthcheck_pauses,
)
from resources.lib.nzbget_resolver_smb import (  # noqa: E402,F401
    _SMB_LIST_RETRY_INTERVAL,
    _SMB_MAX_DEPTH,
    _SMB_READ_PROBE_BYTES,
    _SMB_RESOLVE_BUDGET,
    SMB_UNREADABLE,
    VIDEO_EXTENSIONS,
    _drive_resolve_dialog,
    _is_video_name,
    _largest_video_in_dir,
    _largest_video_in_tree,
    _report_smb_inventory,
    _smb_exact_mapping,
    _smb_fallback_mapping,
    _smb_file_size,
    _smb_inventory,
    _smb_video_candidates_in_tree,
    _smb_video_is_readable,
    _smb_video_scan_in_tree,
    _warn_unreadable_smb_video,
    nzbget_smb_target,
    pick_largest_video,
    resolve_smb_video,
)
from resources.lib.season_pack import requested_episode as _requested_episode

# Same extensions the WebDAV path uses (webdav.py VIDEO_EXTENSIONS).
_POLL_INTERVAL = 2.0

# After a tracked member fails, wait up to this long for NZBGet to promote a
# duplicate backup into the queue before declaring the whole group failed (#372
# round 2). Promotion is immediate server-side; this only absorbs the poll gap.
_PROMOTION_GRACE = 20

# Follow-mode grace (seconds) when the pick died DELETED/COPY (#372 r6): the
# pick never entered the queue, so no server-side failover is pending for it --
# only the worker's own appends can surface a sibling (and ``is_submitting``
# already extends the wait for that). A short grace turns a wasted ~20 seconds stall
# into a prompt rescue/exhaustion decision. Defined here (not in
# nzbget_resolver_dupes.py) because this is its only consumer.
_COPY_VETO_GRACE = 5


def poll_nzbget_job(
    nzbid,
    dialog,
    monitor,
    timeout,
    settings_getter=None,
    interval=_POLL_INTERVAL,
    dupe_key="",
    fleet=None,
):
    """Wait for an NZBGet job (or its duplicate group) to reach a terminal state.

    Returns a dict whose ``outcome`` is one of ``success``, ``failed``, ``canceled``,
    ``timeout``, or ``aborted`` and, on success, the exact terminal ``nzbid`` plus
    ``job_name`` and ``dest_dir``. Drives the progress dialog: download % from
    listgroups, then a post-processing message once the job leaves the active
    queue.

    When ``dupe_key`` is set (#372 round 2) the poll follows NZBGet's automatic
    failover: if the tracked member fails, a promoted backup (a new active NZBID
    under the same DupeKey) is tracked instead, or an already-completed group
    member is played, before the resolve is reported failed. ``fleet`` carries
    ``owned_nzbids`` (the pick + every backup this resolve appended), which
    scopes failover tracking to THIS resolve, and an optional
    ``is_submitting`` callable that keeps the poll from declaring the group
    exhausted while backups are still being appended (the foreground fleet
    sends every backup before polling, so it passes none) -- an overlapping play of the
    same release shares the stable DupeKey, and its active download must never
    be adopted (or later canceled). NZBGet preserves NZBIDs across
    history<->queue moves, so a promoted backup always surfaces under an id
    that this fleet submitted.

    ``timeout`` is enforced against the wall clock (``time.monotonic``) so a
    slow/stalled NZBGet box whose RPCs take far longer than ``interval``
    can't stretch the configured budget—see the sibling nzbdav poll loop.
    """
    deadline = time.monotonic() + timeout
    state = {
        "current": nzbid,
        "promotion_deadline": None,
        "exclude": None,
        "paused_nzbids": (),
        # #372 r6 COPY-veto rescue: the original pick id, a sticky flag set when
        # THAT pick died DELETED/COPY (never entered the queue), and a one-shot
        # guard so the FORCE re-submit is attempted at most once per resolve.
        "pick": nzbid,
        "copy_vetoed": False,
        "rescued": False,
    }
    if dupe_key:
        state["stale_successes"] = _stale_successes(dupe_key, settings_getter, fleet)
    while time.monotonic() < deadline:
        if dialog.iscanceled():
            # Carry the CURRENTLY tracked NZBID (the promoted backup once
            # failover switched; None in group-follow mode) and any
            # paused-promoted member ids, so the cancel path can final-delete
            # exactly this resolve's downloads.
            return {
                "outcome": "canceled",
                "nzbid": state["current"],
                "paused_nzbids": state["paused_nzbids"],
            }
        if _dialog_detached(dialog):
            # "Go back but keep it downloading": nothing is deleted.
            return {"outcome": "detached", "nzbid": state["current"]}
        terminal = _poll_tick(state, dialog, settings_getter, dupe_key, fleet)
        if terminal is not None:
            return terminal
        if monitor.waitForAbort(interval):
            return {"outcome": "aborted"}
    return {"outcome": "timeout"}


def _stale_successes(dupe_key, settings_getter, fleet):
    """Same-key SUCCESS ids that predate this resolve (group-follow ignores them).

    This fleet's own members are never stale: with the foreground fleet, a
    backup appended early can complete before the poll even starts, and it
    must stay playable.
    """
    fleet = fleet or {}
    owned_nzbids = fleet.get("owned_nzbids")
    owned = list(owned_nzbids() or []) if owned_nzbids is not None else []
    # The foreground fleet snapshots BEFORE it submits: a success another
    # resolve produced while this fleet was still downloading/sending is not
    # stale and must stay playable.
    preexisting = fleet.get("preexisting_successes")
    if preexisting is None:
        preexisting = _preexisting_success_ids(dupe_key, settings_getter)
    # str/int tolerant: some NZBGet builds serialize history NZBIDs as strings.
    # Same-key jobs that were still QUEUED when the fleet ran (known only when
    # its history read failed) finished during this resolve: not stale.
    live = list(fleet.get("queue_era_nzbids") or [])
    return tuple(
        nzbid
        for nzbid in preexisting
        if not nzbget_api._nzbid_in(nzbid, owned)
        and not nzbget_api._nzbid_in(nzbid, live)
    )


def _update_active_dialog(dialog, group, state=None, fleet=None):
    """Update the progress dialog for an in-queue (still-present) job.

    Names the copy being followed and its stage (the download percent, or
    checking / repairing / unpacking / moving instead of a frozen
    "Downloading... 100%"), the size, speed and time left while it
    downloads, and any earlier copy that failed. See ``nzbget_progress``.
    """
    message = nzbget_progress.progress_message(
        state if state is not None else {},
        group,
        fleet,
        # The add-on's own dialog has room for more lines than Kodi's.
        max_lines=getattr(dialog, "max_lines", None),
    )
    # After the download the bar follows the stage (an unpack at 43%) when
    # NZBGet reports its progress, instead of resting at the download's 100%.
    stage = nzbget_progress.stage_percent(group)
    dialog.update(group["percent"] if stage is None else stage, message)


# The backups' twin/alt marks are read from NZBGet's history until every
# backup has one, at most this many times per followed copy and this many
# polls apart (about four minutes at the default interval). The server works
# the marks out after the submit, a couple of copies at a time, so a large
# fleet's arrive over a while; history can be large on a busy server, so the
# reads are spaced out and stop once nothing is missing.
_KIND_READS = 12
_KIND_READ_EVERY = 10


def _refresh_backup_kinds(state, fleet, settings_getter):
    """Note how many owned backups NZBGet marks as twins or alts.

    Display only and best-effort: a server without the marks (stock NZBGet),
    a play with no backups, or a failed history read leaves the line out.
    """
    owned = (fleet or {}).get("owned_nzbids")
    if owned is None:
        return
    copy = nzbget_progress.copy_number(state)
    if state.get("kinds_copy") != copy:
        state["kinds_copy"] = copy
        state["kinds_reads"] = 0
        state["kinds_ticks"] = 0
    ticks = state["kinds_ticks"]
    state["kinds_ticks"] = ticks + 1
    if state["kinds_reads"] >= _KIND_READS or ticks % _KIND_READ_EVERY:
        return
    state["kinds_reads"] += 1
    try:
        ids = list(owned() or [])
        if len(ids) < 2:
            state["kinds_reads"] = _KIND_READS
            return
        rows = nzbget_api.history_rows(settings_getter)
        if rows is None:
            return  # the read failed: keep what the last one found
        kinds = nzbget_progress.backup_kinds(rows, ids, state.get("current"))
    except Exception:  # pylint: disable=broad-except
        return
    # A read that finds none replaces the count too: once the last parked
    # backup has been promoted there are no backups left to show.
    state["backup_kinds"] = kinds
    if kinds and sum(kinds.values()) >= len(ids) - 1:
        state["kinds_reads"] = _KIND_READS  # every backup is marked


# The download's own log is read for its parity block counts while a repair
# has parity off hold, this many polls apart: one small call, display only.
_PARITY_READ_EVERY = 5


def _refresh_parity_blocks(state, group, settings_getter):
    """Note the parity block counts NZBGet logged for the followed copy.

    Read only once parity was taken off hold for it, which is when the log
    has the counts. Best-effort: an unreadable log leaves the line out.
    """
    try:
        if nzbget_progress.parity_requested(state, group) < 1:
            state.pop("parity_blocks", None)
            state["parity_ticks"] = 0
            return
        ticks = state.get("parity_ticks", 0)
        state["parity_ticks"] = ticks + 1
        if ticks % _PARITY_READ_EVERY:
            return
        lines = nzbget_api.par_log(state.get("current"), settings_getter)
        blocks = nzbget_progress.parity_blocks(lines)
        if blocks is not None:
            state["parity_blocks"] = blocks
    except Exception:  # pylint: disable=broad-except
        return


# The download's log is read for its RAR volume count once the unpack is on
# a volume, at most this many times per copy (a read can fail).
_VOLUME_READS = 3


def _refresh_unpack(state, group, settings_getter):
    """Follow the unpack's volumes, for "part 13 of 45" and the time left.

    NZBGet gives an unpack no percent, only the volume it is extracting
    from. How many there are is read from the download's own log, once.
    Display only and best-effort.
    """
    try:
        nzbget_progress.note_unpack(state, group)
        seen = state.get("unpack")
        if not isinstance(seen, dict) or seen.get("totals"):
            return
        if seen.get("reads", 0) >= _VOLUME_READS:
            return
        seen["reads"] = seen.get("reads", 0) + 1
        lines = nzbget_api.file_log(state.get("current"), settings_getter)
        seen["totals"] = nzbget_progress.rar_volumes(lines)
    except Exception:  # pylint: disable=broad-except
        return


def _update_waiting_dialog(dialog, state):
    """The dialog between copies: the last failure, or "Post-processing..."."""
    dialog.update(100, nzbget_progress.waiting_message(state) or _string(30219))


def _poll_tick(state, dialog, settings_getter, dupe_key, fleet=None):
    """One poll iteration. Returns a terminal outcome dict, or None to continue.

    Tracks ``state["current"]`` (the NZBID being followed). When it leaves the
    queue as a failure and ``dupe_key`` is set, drops into group-follow mode
    (``current=None``): plays an already-completed group member, or switches to a
    promoted backup, or -- if none appears within ``_PROMOTION_GRACE`` -- reports
    the group failed.
    """
    if state["current"] is not None:
        outcome = _tick_tracked_member(state, dialog, settings_getter, dupe_key, fleet)
        if outcome is not _FOLLOW_GROUP:
            return outcome
    return _tick_group_follow(state, dialog, settings_getter, dupe_key, fleet)


# Sentinel returned by _tick_tracked_member so "the tracked member failed but
# its DupeKey group may fail over" is distinguishable from both a terminal
# outcome dict and the plain keep-waiting None.
_FOLLOW_GROUP = object()


def _tick_tracked_member(state, dialog, settings_getter, dupe_key, fleet=None):
    """Poll the currently tracked NZBID (the ``state["current"]`` branch).

    Returns a terminal outcome dict, None to keep waiting, or ``_FOLLOW_GROUP``
    when the member failed under a ``dupe_key`` and the caller must drop into
    group-follow mode for this same tick (no extra poll interval is lost).
    """
    current = state["current"]
    group = nzbget_api.group_status(current, settings_getter=settings_getter)
    if group["present"]:
        _refresh_backup_kinds(state, fleet, settings_getter)
        _refresh_parity_blocks(state, group, settings_getter)
        _refresh_unpack(state, group, settings_getter)
        _update_active_dialog(dialog, group, state, fleet)
        state["promotion_deadline"] = None
        return None
    hist = nzbget_api.history_status(current, settings_getter=settings_getter)
    if not hist["present"]:
        # Not in queue, not yet in history—brief hand-off gap; keep waiting.
        _update_waiting_dialog(dialog, state)
        return None
    return _tick_tracked_member_terminal(state, hist, current, dupe_key, fleet)


def _tick_tracked_member_terminal(state, hist, current, dupe_key, fleet):
    """Handle the tracked member's terminal history row (#372 r6 split).

    Extracted from ``_tick_tracked_member`` (Codacy complexity feedback on
    PR #406): the group-absent/history-absent "keep waiting" checks stay in
    the caller, this handles every terminal outcome once ``hist`` is present
    -- success, a plain-submit COPY-veto rescue, or arming DupeKey
    group-follow. Same return contract as ``_tick_tracked_member``.
    """
    if hist["success"]:
        return {
            "outcome": "success",
            "dest_dir": hist["dest_dir"],
            "nzbid": hist.get("nzbid", current),
            "job_name": hist.get("job_name", ""),
        }
    # The dialog names this failure from here on, so a switch to a backup (or
    # a re-submit of the pick) is never silent.
    nzbget_progress.record_failure(state, hist["status"])
    if not dupe_key:
        # Plain submit: a DELETED/COPY veto (content already in history, never
        # queued) is recoverable by a one-shot FORCE re-submit (#372 r6);
        # anything else ends the poll as before.
        if _is_copy_veto_status(hist["status"]) and _rescue_plain_pick(state, fleet):
            return None
        return {"outcome": "failed", "status": hist["status"]}
    # The tracked member failed but a DupeKey group may fail over. Remember
    # its id: NZBGet's queue->history transition is not atomic, so it can
    # still linger in listgroups for a tick -- exclude it below so the
    # promotion scan can't re-select the failed member as its own promotion.
    state["exclude"] = current
    state["current"] = None
    # Only the ORIGINAL pick's COPY death arms the FORCE rescue: it never got a
    # real attempt, so no server-side promotion is coming from it -- a short
    # grace instead of the full 20 seconds (a later-adopted backup's genuine failure
    # neither sets nor clears the sticky flag; the pick still earns its rescue).
    grace = _PROMOTION_GRACE
    if current == state.get("pick") and _is_copy_veto_status(hist["status"]):
        state["copy_vetoed"] = True
        grace = _COPY_VETO_GRACE
    state["promotion_deadline"] = time.monotonic() + grace
    return _FOLLOW_GROUP


def _tick_group_follow(state, dialog, settings_getter, dupe_key, fleet):
    """Group-follow mode: the tracked member failed; follow the DupeKey group.

    Plays an already-completed group member, re-tracks a promoted backup THIS
    resolve owns, or -- once the promotion grace expires with nothing pending
    -- reports the group exhausted. A foreign same-key active (an overlapping
    play of the same release) is never adopted: the poll holds instead, its
    SUCCESS is played via the history lookup, and its failure frees the key
    for the fleet's parked backups.
    """
    succeeded = nzbget_api.history_success_by_dupekey(
        dupe_key,
        exclude_nzbids=state.get("stale_successes"),
        settings_getter=settings_getter,
    )
    if succeeded["present"]:
        return {
            "outcome": "success",
            "dest_dir": succeeded["dest_dir"],
            "nzbid": succeeded.get("nzbid"),
            "job_name": succeeded.get("job_name", ""),
        }
    promoted = nzbget_api.active_group_by_dupekey(
        dupe_key, exclude_nzbid=state["exclude"], settings_getter=settings_getter
    )
    if _adopt_owned_promotion(state, dialog, promoted, fleet):
        return None
    foreign_active = promoted["present"]
    state["paused_nzbids"] = _owned_paused_ids(promoted, fleet)
    if (
        state["promotion_deadline"] is not None
        and time.monotonic() >= state["promotion_deadline"]
    ):
        if _promotion_still_pending(promoted, fleet, foreign_active):
            # A promotion can still materialize: extend the grace so it keeps
            # its window (bounded by the outer poll timeout either way). A
            # COPY-vetoed pick re-arms on its OWN short grace, not the full
            # 20 seconds -- nothing server-side is pending for it either way, so
            # re-checking promptly after the worker drains still matters
            # (Codex review on PR #406: re-arming on _PROMOTION_GRACE here
            # defeated the whole point of the short grace).
            grace = _COPY_VETO_GRACE if state.get("copy_vetoed") else _PROMOTION_GRACE
            state["promotion_deadline"] = time.monotonic() + grace
        else:
            # No backup was promoted within the grace window. If the pick died
            # DELETED/COPY, attempt the one-shot FORCE rescue before declaring
            # the group exhausted (#372 r6); otherwise this is the unchanged
            # FAILURE/DUPE outcome.
            terminal = _rescue_or_exhausted(state, fleet)
            if terminal is not None:
                return terminal
            # Rescued: state["current"] now tracks the FORCE re-submit; fall
            # through to the dialog update and keep polling.
    _update_waiting_dialog(dialog, state)
    return None


def _adopt_owned_promotion(state, dialog, promoted, fleet):
    """Track a promoted backup THIS resolve owns; False otherwise (#372 r5).

    A present-but-foreign active (an overlapping play of this release under
    the same stable DupeKey) is left to the caller to HOLD on -- it must never
    become ``state["current"]``, which the cancel path final-deletes.
    """
    if not promoted["present"] or not _owned_nzbid(promoted["nzbid"], fleet):
        return False
    state["current"] = promoted["nzbid"]
    state["promotion_deadline"] = None
    state["paused_nzbids"] = ()
    nzbget_progress.next_copy(state)
    _update_active_dialog(dialog, promoted, state, fleet)
    return True


def _owned_paused_ids(promoted, fleet):
    """This resolve's paused-promoted member ids from the promotion scan.

    Foreign paused same-key rows (another play's) are dropped -- they must
    never reach the cancel set.
    """
    return tuple(
        nzbid
        for nzbid in promoted.get("paused_nzbids") or ()
        if _owned_nzbid(nzbid, fleet)
    )


def _owned_nzbid(nzbid, fleet):
    """Whether ``nzbid`` belongs to THIS resolve (#372 round 5).

    ``fleet["owned_nzbids"]`` returns the pick plus every backup the worker has
    appended so far; NZBGet preserves NZBIDs across history<->queue moves, so a
    promoted backup from this fleet always matches. Without a fleet (plain polls,
    direct test calls) everything counts as owned -- the pre-round-5 behavior.
    """
    owned = (fleet or {}).get("owned_nzbids")
    if owned is None:
        return True
    # str/int tolerant: listgroups can serialize a promoted NZBID as a string.
    return nzbget_api._nzbid_in(nzbid, tuple(owned()))


def _promotion_still_pending(promoted, fleet, foreign_active=False):
    """True while group exhaustion must NOT be declared at grace expiry.

    Three waits: the backup worker is still appending candidates (a
    fast-failing pick can beat a slow indexer's 30 seconds NZB fetch); a same-key
    member sits PAUSED in the queue (for example, NZBGet globally paused when the
    backup was promoted) -- it can still resume; or a FOREIGN same-key active
    exists (an overlapping play of this release) -- its outcome either
    yields a playable SUCCESS or frees the key for the fleet's backups. All bounded by
    the outer poll timeout.
    """
    is_submitting = (fleet or {}).get("is_submitting")
    if is_submitting is not None and is_submitting():
        return True
    return foreign_active or bool(promoted.get("paused_present"))


_DEFAULT_TIMEOUT = 3600
_TIMEOUT_MIN = 60
_TIMEOUT_MAX = 86400

# Probe budget when reusing an already-completed job's folder: the files are
# either visible now or the history row is stale—a short window absorbs a
# share waking up without delaying the fallback submit the way the
# post-download 60 seconds settle budget would.
_SMB_REUSE_PROBE_BUDGET = 3.0

_DEFAULT_POLL_INTERVAL = 1
_POLL_INTERVAL_MIN = 1
_POLL_INTERVAL_MAX = 60


def _bind_getter(settings_getter):
    if settings_getter is not None:
        return settings_getter
    import xbmcaddon

    addon = xbmcaddon.Addon("plugin.video.nzbdav")

    # Kodi's ``Addon.getSetting`` takes a single positional id; the
    # injectable ``settings_getter`` contract is ``(key, default)``. Bind
    # the real getter to that two-arg shape so the call sites don't raise
    # ``TypeError`` under real Kodi (tests inject their own two-arg getter
    # and never hit this branch).
    def getter(key, default=""):
        value = addon.getSetting(key)
        return value if value else default

    return getter


def _read_settings(settings_getter):
    getter = _bind_getter(settings_getter)
    smb_root = getter("nzbget_smb_root", "").strip()
    # Default to the settings.xml schema default so a URL left untouched on the
    # injected-getter (RunScript/widget) path isn't read as empty -> "not
    # configured." See nzbget_api._DEFAULT_URL.
    url = getter("nzbget_url", nzbget_api._DEFAULT_URL).strip()
    try:
        timeout = int(getter("download_timeout", "") or _DEFAULT_TIMEOUT)
    except (TypeError, ValueError):
        timeout = _DEFAULT_TIMEOUT
    timeout = max(timeout, _TIMEOUT_MIN)
    timeout = min(timeout, _TIMEOUT_MAX)
    return url, smb_root, timeout


def _resolve_failure(handle, message=None):
    if message:
        _notify(_addon_name(), message, 5000)
    xbmcplugin.setResolvedUrl(handle, False, xbmcgui.ListItem())
    # Mirror resolver.resolve()'s failure contract: clear the video playlist
    # so Kodi doesn't advance to / retry the stale item TMDBHelper queued for
    # the resolve that just failed (the v0.6.8 retry-loop guard).
    xbmc.PlayList(xbmc.PLAYLIST_VIDEO).clear()


def _reuse_completed_job(completed_job, ctx, requested_episode=None, on_inventory=None):
    """Probe an already-completed history match's SMB folder.

    Returns the playable video URL when the corroborated ``completed_job``
    still holds a video over SMB (the picker-reuse fast path), ``None`` so
    the caller proceeds to the normal submit flow, or the falsy
    ``SMB_UNREADABLE`` sentinel when the video is visible but never became
    readable (the caller must fail closed rather than re-submit).
    """
    if not (isinstance(completed_job, dict) and completed_job.get("dest_dir")):
        return None
    reuse_folder = nzbget_smb_target(
        ctx.smb_root, completed_job["dest_dir"], ctx.category, ctx.completed_base
    )
    if not reuse_folder:
        return None
    if requested_episode is None:
        requested_episode = _requested_episode(ctx.episode_context)
    if on_inventory is None and ctx.episode_context is not None:
        from resources.lib.season_pack_recording import inventory_recorder

        on_inventory = inventory_recorder(
            "nzbget",
            completed_job.get("nzbid"),
            completed_job.get("name", ""),
            completed_job.get("dest_dir"),
            ctx.episode_context,
        )
    result = resolve_smb_video(
        reuse_folder,
        dialog=ctx.dialog,
        interval=ctx.interval,
        budget=_SMB_REUSE_PROBE_BUDGET,
        requested_episode=requested_episode,
        on_inventory=on_inventory,
    )
    from resources.lib.nzbget_resolver_diag import note_probe

    note_probe(ctx, reuse_folder, result, on_inventory)
    return result


def _handle_poll_failure(
    outcome,
    nzbid,
    settings_getter,
    on_failure,
    cancel_event=None,
    poll_result=None,
    submitted_nzbids=None,
    adopted_nzbids=None,
):
    """Dispatch a non-success poll outcome to its failure callback.

    Returns ``(handled, leave_job)``: ``handled`` is True when ``outcome`` was
    a terminal failure (the caller returns), ``leave_job`` documents the
    timeout/aborted policy of deliberately NOT canceling the job so it can
    finish for a later retry. The success outcome returns ``(False, False)``
    so the caller proceeds to the SMB resolve. ``poll_result`` (the poll's
    terminal dict) carries the currently tracked member and any
    paused-promoted member ids; ``submitted_nzbids`` are the fleet's appends.
    ``adopted_nzbids`` are backups an EARLIER play sent (the resubmit ledger):
    the poll may track them, but a cancel never deletes them -- another
    resolve may still rely on them. A cancel stops what is downloading (the
    pick, the tracked or paused-promoted member) and keeps this play's parked
    backups for a replay to reuse (see ``_canceled_resolve_split``). The
    deletes run in the background, so a stalled NZBGet never holds the cancel
    (or its dialog cleanup) open.
    """
    if outcome in ("timeout", "aborted"):
        on_failure(_string(30101))
        return True, True
    if outcome == "detached":
        # The user went back and left the download running: no deletes, and
        # no cancel event (a backup append still in flight must not be
        # deleted as a late cancel).
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: left the NZBGet download running "
            "(nzbid {}) on the user's word.".format(nzbid),
            xbmc.LOGINFO,
        )
        on_failure(_string(30793))
        return True, True
    if outcome == "canceled":
        if cancel_event is not None:
            cancel_event.set()  # stop the backup worker first
        running, backups = _canceled_resolve_split(
            nzbid, poll_result, submitted_nzbids, adopted_nzbids
        )
        missing = set(
            str(job) for job in (poll_result or {}).get("unrecorded_nzbids", []) or []
        )
        running += [job for job in backups if str(job) in missing]
        backups = [job for job in backups if str(job) not in missing]
        _cancel_jobs_in_background(running, settings_getter, backups=backups)
        on_failure(None)
        return True, False
    if outcome == "failed":
        # A COPY-shaped terminal (the FORCE rescue could not be performed or was
        # itself refused) gets the honest "already in history, re-queue failed"
        # message; every other failure keeps the generic one (#372 r6).
        on_failure(_string(30231) if _is_copy_failure(poll_result) else _string(30220))
        return True, False
    return False, False


def _resolve_completed_smb(
    dest_dir, ctx, requested_episode=None, on_inventory=None, catalog_job=None
):
    """Map a completed job's DestDir onto SMB and find the playable video.

    Returns the video URL, ``None`` when the mapping yields no folder or no
    video appears within the resolve budget (both the same caller-facing
    failure, error string 30223), or the falsy ``SMB_UNREADABLE`` sentinel
    when the video stayed visible but unreadable (its own toast already
    fired).
    """
    smb_folder = nzbget_smb_target(
        ctx.smb_root, dest_dir, ctx.category, ctx.completed_base
    )
    if not smb_folder:
        return None
    if requested_episode is None:
        requested_episode = _requested_episode(ctx.episode_context)
    if on_inventory is None and ctx.episode_context is not None and catalog_job:
        from resources.lib.season_pack_recording import inventory_recorder

        on_inventory = inventory_recorder(
            "nzbget",
            catalog_job.get("job_id"),
            catalog_job.get("job_name", ""),
            catalog_job.get("folder"),
            ctx.episode_context,
        )
    result = resolve_smb_video(
        smb_folder,
        dialog=ctx.dialog,
        interval=ctx.interval,
        requested_episode=requested_episode,
        on_inventory=on_inventory,
    )
    from resources.lib.nzbget_resolver_diag import note_probe

    note_probe(ctx, smb_folder, result, on_inventory)
    return result


class _SubmitCtx:  # pylint: disable=too-few-public-methods
    """Resolved settings + callbacks threaded into the submit flow.

    Bundles everything ``_run_nzbget_backend`` already has (SMB root, category,
    completed base, progress dialog, poll interval, timeout) plus the flow's
    callbacks/getter, so the submit helpers stay within the parameter budget.
    ``settings_getter``, ``on_success``, ``on_failure`` are attached by the
    builder after construction.
    """

    def __init__(self, smb_root, category, completed_base, dialog, interval, timeout):
        self.smb_root = smb_root
        self.category = category
        self.completed_base = completed_base
        self.dialog = dialog
        self.interval = interval
        self.timeout = timeout
        self.settings_getter = None
        # The stock NZBGet backend: upstream ``append`` only, no appendfleet.
        self.stock_nzbget = False
        self.on_success = None
        self.on_failure = None
        # NZBGet Smart-Duplicates submission (#372): the picker-computed
        # dict with keys ``key``, ``pick_score``, ``backups``, threaded from the resolve
        # params.
        self.dupe = None
        self.episode_context = None
        self.season_pack_record = None
        # Set on user-cancel so the background backup worker stops submitting
        # more duplicates (#372 round 2).
        self.cancel_event = threading.Event()
        # NZBIDs the fleet has appended so far -- the cancel path deletes
        # exactly these (plus pick/tracked), never a whole-key sweep.
        self.submitted_nzbids = []
        # Backups an EARLIER play parked in NZBGet under this DupeKey that the
        # fleet skipped re-sending (nzbget_submit_ledger): this resolve follows
        # a failover onto them, but a cancel never deletes them.
        self.adopted_nzbids = []
        # Same-key SUCCESS ids snapshotted before the fleet submitted anything
        # (None: the poll snapshots them itself).
        self.preexisting_successes = None
        # True when the foreground fleet stopped for a Kodi shutdown (vs a
        # user cancel): its appended jobs are left to finish.
        self.fleet_aborted = False
        # The pick's downloaded NZB parked on disk, re-sent by the FORCE
        # rescue; deleted when the resolve ends. ``pick_nzb_bytes`` holds it
        # only when no temp folder could take it.
        self.pick_nzb_path = None
        self.pick_nzb_bytes = None
        # The display name of the indexer the pick was listed by (the picker
        # row's), and of the one that supplied the parked NZB above (a mirror
        # may have). Sent to NZBGet with the NZB; empty when not known.
        self.pick_indexer = ""
        self.pick_nzb_indexer = ""
        # ``(folder, "miss"|"unreadable")`` from the last completed-folder
        # lookup that found nothing playable; feeds the failure dialog
        # (nzbget_resolver_diag).
        self.smb_probe = None
        self.smb_probe_inventory = None


def _gone_completed_folder(completed_job, ctx):
    """Return a completed match's folder when its files are verifiably gone.

    ``None`` when there is no match, the folder still holds the download, or
    the file system can't say (share not mounted, unreadable): only proof
    that the files were deleted may turn a "play it" into a new download.
    """
    if not (isinstance(completed_job, dict) and completed_job.get("dest_dir")):
        return None
    root = getattr(ctx, "smb_root", "")
    if not root:
        return None
    folder = nzbget_smb_target(
        root,
        completed_job["dest_dir"],
        getattr(ctx, "category", ""),
        getattr(ctx, "completed_base", None),
    )
    if not folder:
        return None
    from resources.lib import completed_presence

    return folder if completed_presence.files_gone(root, folder) else None


def _dialog_canceled(dialog):
    try:
        return bool(dialog.iscanceled())
    except Exception:  # pylint: disable=broad-except
        return False


def _dialog_detached(dialog):
    """True once the cancel menu's "go back, keep it downloading" was chosen."""
    return getattr(dialog, "detached", False) is True


def _confirm_redownload(folder):
    """Ask whether to download a release whose finished files were deleted.

    True for "Download again". Back, Cancel, or a dialog Kodi refuses to show
    all decline: a new download is never started without a yes. The folder
    goes to the log only: Kodi clips a long path instead of wrapping it.
    """
    xbmc.log(
        "NeNeTeePee-Stream-Kodi: the finished download is no longer in the "
        "completed folder, asking whether to download again: {}".format(
            _redact_text(folder)
        ),
        xbmc.LOGINFO,
    )
    try:
        return bool(
            xbmcgui.Dialog().yesno(
                _addon_name(),
                _string(30707),
                nolabel=_string(30709),
                yeslabel=_string(30708),
            )
        )
    except Exception as exc:  # pylint: disable=broad-except
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: download-again prompt failed: {}".format(exc),
            xbmc.LOGWARNING,
        )
        return False


def _completed_share_down(completed_job, ctx):
    """True when a completed match exists but its share is not mounted."""
    if not (isinstance(completed_job, dict) and completed_job.get("dest_dir")):
        return False
    if ctx.smb_probe is None:
        return False
    from resources.lib.nzbget_resolver_diag import share_down

    return share_down(ctx)


def _reuse_or_submit(ctx, nzb_url, title, completed_job, meta):
    """Play a corroborated completed match if present, else run the submit.

    ``meta`` is ``(download_pubdate, download_size)``. Corroborated picker
    reuse: the router tagged this selection against a SUCCESS history row
    (exact name + size/pubdate gates), so play the already-completed files
    instead of re-submitting—NZBGet's duplicate check (DupeCheck=yes by
    default) dupe-deletes a re-submission of a SUCCESS item, which would fail
    the resolve. A pack-row miss fails that explicit selection without
    submitting its neighboring online rows. Returns ``leave_job`` for the
    caller's finally.
    """
    if ctx.season_pack_record is not None:
        from resources.lib.season_pack_reuse import reuse_exact_job

        pack_reuse = reuse_exact_job(
            ctx.season_pack_record,
            ctx.episode_context,
            "nzbget",
            settings_getter=ctx.settings_getter,
        )
        if pack_reuse.state == "valid":
            ctx.on_success(pack_reuse.stream_url)
            return False
        if pack_reuse.state == "stale":
            try:
                _notify(_addon_name(), _string(30365), 4000)
            except Exception:  # pylint: disable=broad-except
                # Kodi rejecting the toast must not interrupt failure handling.
                pass
        # A pack row is one explicit selection, never shorthand for an online
        # provider. Stale, transient, and unreadable validation all fail
        # closed; the user can choose an ordinary result separately. Stale
        # and unreadable already showed their own specific toast, so only
        # transient failures get the generic one.
        failure_message = (
            None if pack_reuse.state in ("stale", "unreadable") else _string(30223)
        )
        ctx.on_failure(failure_message)
        return False

    # The picker tagged this pick "DL" from NZBGet's history, which outlives
    # the files. When they are verifiably gone, skip the probe (it would only
    # wait out its budget) and ask before downloading again.
    gone_folder = _gone_completed_folder(completed_job, ctx)
    reuse_url = None if gone_folder else _reuse_completed_job(completed_job, ctx)
    if reuse_url:
        ctx.on_success(reuse_url)
        return False
    if _dialog_detached(ctx.dialog):
        # The user went back while the finished files were looked for: that
        # is no reason to send the release to NZBGet again.
        ctx.on_failure(None)
        return False
    if reuse_url is SMB_UNREADABLE:
        # The completed files are visible but never became readable (the
        # stale-SMB-session case). Re-submitting the SUCCESS row would only
        # get dupe-deleted and bury the restart-Kodi hint that already
        # toasted, so fail closed without a second notification.
        ctx.on_failure(None)
        return False
    if _completed_share_down(completed_job, ctx):
        # The completed copy exists but its share isn't mounted. A re-submit
        # would only be dupe-deleted against that SUCCESS row, so fail here
        # and let the failure dialog offer the remount.
        ctx.on_failure(_string(30223))
        return False
    if not nzb_url:
        ctx.on_failure(_string(30223))
        return False
    if not gone_folder and not _dialog_canceled(ctx.dialog):
        # The probe can wake an automounted share that the first look found
        # unmounted; look once more now that it has had its turn.
        gone_folder = _gone_completed_folder(completed_job, ctx)
    if gone_folder and not _confirm_redownload(gone_folder):
        ctx.on_failure(None)
        return False
    try:
        return _submit_poll_resolve(ctx, nzb_url, title, meta[0], meta[1])
    finally:
        _discard_parked_pick(ctx, nzb_url)


def _discard_parked_pick(ctx, nzb_url=None):
    """Drop the pick NZB ``submit_fleet`` parked for the FORCE rescue.

    After a USER cancel (not a Kodi shutdown) the file is kept in
    ``nzb_cache`` for a day instead: the cancel deleted the pick from NZBGet,
    and a replay re-sends this file rather than grabbing it from the indexer
    again. Otherwise it is deleted.
    """
    path = getattr(ctx, "pick_nzb_path", None)
    if path:
        canceled = getattr(ctx, "cancel_event", None)
        user_cancel = (
            canceled is not None
            and canceled.is_set()
            and not getattr(ctx, "fleet_aborted", False)
        )
        if not (user_cancel and nzb_url and nzb_cache.keep(nzb_url, path)):
            with contextlib.suppress(OSError):
                os.remove(path)
        ctx.pick_nzb_path = None
    if getattr(ctx, "pick_nzb_bytes", None) is not None:
        ctx.pick_nzb_bytes = None


def _close_dialog(dialog):
    """Close the progress dialog, swallowing any teardown error."""
    if dialog is None:
        return
    try:
        dialog.close()
    except Exception:  # pylint: disable=broad-except
        pass


def _build_submit_ctx(
    settings_getter,
    smb_root,
    dialog,
    timeout,
    on_success,
    on_failure,
    dupe=None,
):
    """Read the per-submit NZBGet context once for the submit flow.

    Resolves the poll interval, the category (NZBGet nests categorized
    completed output under a per-category subfolder by default, so the SMB
    target must include that segment), and the global completed base used to
    map a history DestDir onto the SMB root regardless of category/custom
    layout (None when unavailable -> nzbget_smb_target falls back). Attaches
    the flow's getter + callbacks so the submit helpers can stay low-arity, plus
    the picker-computed NZBGet Smart-Duplicates submission (#372).

    The getter is kept AS-IS (``None`` on the real Kodi handle-based path): the
    primary submit + poll must read auth via ``_get_settings``'s raw
    ``xbmcaddon`` branch so an intentionally blank ``nzbget_username`` is not
    default-substituted to ``nzbget``. The background backup thread instead reads
    from a main-thread SNAPSHOT (see ``_spawn_dupe_backups``).
    """
    interval = _read_poll_interval(settings_getter)
    _u, _user, _pw, category = nzbget_api._get_settings(settings_getter=settings_getter)
    completed_base = nzbget_api.completed_base_dir(settings_getter=settings_getter)
    ctx = _SubmitCtx(smb_root, category, completed_base, dialog, interval, timeout)
    ctx.settings_getter = settings_getter
    ctx.stock_nzbget = playback_backend.is_stock_nzbget(settings_getter)
    ctx.on_success = on_success
    ctx.on_failure = on_failure
    ctx.dupe = dupe
    return ctx


def _submit_poll_resolve(ctx, nzb_url, title, download_pubdate, download_size):
    """Submit the NZB, poll to completion, then resolve+play the SMB video.

    Returns ``leave_job`` (True only on the timeout/aborted policy where the job
    is left running for a later retry) for the caller's finally. It does NOT
    reuse an existing job by name here: a bare name match has no
    size/pubdate/indexer corroboration, so a same-named repost could play the
    wrong job; NZBGet's own dupe handling covers a still-in-flight re-submit.

    When the picker computed a Smart-Duplicates submission (#372), the pick and
    every backup are downloaded, deduplicated, and sent together first
    (``nzbget_fleet_run.submit_fleet``, behind the progress dialog), the pick
    at the top DupeScore so NZBGet keeps it the active download (the one this
    poll tracks); otherwise it is a plain single submit unchanged from
    pre-#372.
    """
    getter = ctx.settings_getter
    dupe_key = (ctx.dupe or {}).get("key") or ""
    if dupe_key:
        from resources.lib.nzbget_fleet_run import submit_fleet

        # submit_fleet snapshots same-key successes (abortably) BEFORE it
        # submits anything, into ctx.preexisting_successes.
        nzbid, error = submit_fleet(ctx, nzb_url, title, dupe_key)
        if ctx.cancel_event.is_set():
            if getattr(ctx, "fleet_aborted", False):
                # Kodi is shutting down: like the poll's ``aborted`` outcome,
                # leave anything already appended to finish for a later retry.
                ctx.on_failure(_string(30101))
                return True
            # User cancel while finding/downloading/sending: delete whatever
            # this resolve already appended -- in the background, so a stalled
            # NZBGet can't hold the cancel (and the dialog) open -- then exit.
            if ctx.submitted_nzbids:
                # The pick goes; its parked backups stay for a replay.
                pick_id = getattr(ctx, "fleet_pick_nzbid", None)
                missing = getattr(ctx, "bulk_unrecorded_nzbids", None) or []
                _cancel_jobs_in_background(
                    ([pick_id] if pick_id else [])
                    + [job for job in missing if job != pick_id],
                    getter,
                    backups=[
                        job
                        for job in ctx.submitted_nzbids
                        if job != pick_id and job not in missing
                    ],
                )
            ctx.on_failure(None)
            return False
    else:
        nzbid, error = _submit_pick(ctx, nzb_url, title, dupe_key)
    if not nzbid and _dialog_detached(ctx.dialog):
        # The user went back before anything was queued (for example while
        # the fleet looked for a completed copy's files): nothing to play,
        # nothing to diagnose.
        ctx.on_failure(None)
        return False
    completed_url = getattr(ctx, "bulk_completed_url", None)
    if completed_url:
        ctx.on_success(completed_url)
        return False
    if not nzbid:
        # Surface the specific (already-redacted) NZBGet message—auth vs dupe
        # vs "append returned 0"—per the spec error table, else the generic.
        ctx.on_failure(
            None
            if getattr(ctx, "bulk_reuse_unreadable", False)
            else error or _string(30222)
        )
        return False

    def _owned_fleet_nzbids():
        # The pick plus every backup appended -- failover tracking and cancel
        # stay scoped to exactly this resolve's downloads. The fleet records
        # the pick in submitted_nzbids too, so dedupe (order kept).
        owned = [nzbid] + list(getattr(ctx, "submitted_nzbids", None) or [])
        owned += list(getattr(ctx, "adopted_nzbids", None) or [])
        return list(dict.fromkeys(owned))

    result = poll_nzbget_job(
        nzbid,
        ctx.dialog,
        xbmc.Monitor(),
        ctx.timeout,
        settings_getter=getter,
        interval=ctx.interval,
        dupe_key=dupe_key,
        fleet={
            "owned_nzbids": _owned_fleet_nzbids,
            # What the collection kept and left out, for the dialog text.
            "report": getattr(ctx, "fleet_report", None),
            "preexisting_successes": getattr(ctx, "preexisting_successes", None),
            "queue_era_nzbids": getattr(ctx, "queue_era_nzbids", None),
            # #372 r6: a confirmed COPY veto (pick died DELETED/COPY, group
            # otherwise exhausted) is recovered by a one-shot FORCE re-submit of
            # the pick. Built on both the fleet and plain paths (the dict is
            # always passed to the poll).
            "rescue": (
                None
                if getattr(ctx, "bulk_fleet", False)
                else _pick_rescue_callable(ctx, nzb_url, title, pick_nzbid=nzbid)
            ),
        },
    )
    if getattr(ctx, "bulk_unrecorded_nzbids", None):
        result["unrecorded_nzbids"] = ctx.bulk_unrecorded_nzbids
    handled, leave_job = _handle_poll_failure(
        result["outcome"],
        nzbid,
        getter,
        ctx.on_failure,
        cancel_event=ctx.cancel_event,
        poll_result=result,
        submitted_nzbids=list(getattr(ctx, "submitted_nzbids", None) or []),
        adopted_nzbids=list(getattr(ctx, "adopted_nzbids", None) or []),
    )
    if handled:
        return leave_job
    _play_completed_download(
        ctx,
        result["dest_dir"],
        title,
        download_pubdate,
        download_size,
        job_id=result.get("nzbid"),
        job_name=result.get("job_name") or title,
    )
    return leave_job


def _cancel_jobs_in_background(nzbids, settings_getter, backups=()):
    """Best-effort cancel cleanup on a daemon thread (never blocks a cancel).

    ``nzbids`` (the pick and any running member) are final-deleted from
    history and queue, and forgotten by the resubmit ledger once NZBGet
    confirms. ``backups`` are final-deleted from the QUEUE only: parked ones
    stay in history (and in the ledger) for a replay to reuse. The connection
    settings are read here, on the resolve thread; the thread only sees that
    snapshot. A thread that can't start skips the cleanup.
    """
    url, user, password, category = nzbget_api._get_settings(settings_getter)
    snapshot = {
        "nzbget_url": url,
        "nzbget_username": user,
        "nzbget_password": password,
        "nzbget_category": category,
    }

    def _cleanup():
        try:
            deleted = nzbget_api.cancel_jobs(
                nzbids,
                settings_getter=lambda key, default="": snapshot.get(key, default),
            )
            if deleted:
                # Gone from NZBGet: a replay must send them again. A failed
                # delete keeps the ledger, so a replay still reuses the jobs.
                nzbget_submit_ledger.forget(nzbids)
            if backups:
                nzbget_api.cancel_queued_jobs(
                    backups,
                    settings_getter=lambda key, default="": snapshot.get(key, default),
                )
        except Exception as exc:  # pylint: disable=broad-except
            xbmc.log(
                "NeNeTeePee-Stream-Kodi: NZBGet cancel cleanup failed: {}".format(
                    _redact_text(str(exc))
                ),
                xbmc.LOGWARNING,
            )

    try:
        threading.Thread(
            target=_cleanup, name="nzbdav-nzbget-cancel", daemon=True
        ).start()
    except Exception as exc:  # pylint: disable=broad-except
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: NZBGet cancel cleanup thread failed: {}".format(
                exc
            ),
            xbmc.LOGWARNING,
        )


def _submit_pick(ctx, nzb_url, title, dupe_key):
    """Append the pick as a plain single submit (no Smart-Duplicates fleet).

    The fleet path (``dupe_key`` set) goes through
    ``nzbget_fleet_run.submit_fleet`` instead; ``dupe_key`` is accepted for the
    FORCE-rescue call shape. Returns ``append_nzb``'s ``(nzbid, error)``.
    """
    dupe = ctx.dupe or {}
    return nzbget_api.append_nzb(
        nzb_url,
        title,
        settings_getter=ctx.settings_getter,
        dupe_key=dupe_key,
        dupe_score=int(dupe.get("pick_score") or 0) if dupe_key else 0,
        dupe_mode="SCORE",
        indexer=getattr(ctx, "pick_indexer", ""),
    )


def _play_completed_download(
    ctx,
    dest_dir,
    title,
    download_pubdate,
    download_size,
    job_id=None,
    job_name="",
):
    """Ledger-record the completed download, then resolve+play it over SMB.

    Recording happens BEFORE the SMB mapping, which can still fail without
    un-completing the download (fail-soft): the picker's "DL" tag must reflect
    the box's history even when the share is unreachable right now. When
    failover completed a BACKUP (a different upload with its own pubdate), that
    backup's post-date is recorded too, so the picker's repost-guard -- which
    only tags rows whose pubdate the ledger knows -- recognizes it.
    """
    record_download(title, download_pubdate, download_size)
    _record_fleet_pubdates(getattr(ctx, "dupe", None), title, job_id)
    if _dialog_detached(ctx.dialog):
        # Finished while the user was choosing to go back: leave it there.
        ctx.on_failure(None)
        return
    video_url = _resolve_completed_smb(
        dest_dir,
        ctx,
        catalog_job={
            "job_id": job_id,
            "job_name": job_name or title,
            "folder": dest_dir,
        },
    )
    if video_url is SMB_UNREADABLE:
        # Downloaded fine but never became readable over SMB: the specific
        # restart-Kodi toast already fired, so skip the misleading generic
        # "No video file found" one.
        ctx.on_failure(None)
        return
    if not video_url:
        # Going back from the cancel menu while the file settled is not a
        # missing video.
        ctx.on_failure(None if _dialog_detached(ctx.dialog) else _string(30223))
        return
    ctx.on_success(video_url)


def _record_fleet_pubdates(dupe, title, completed_nzbid=None):
    """Ledger-record the fleet member that COMPLETED, under its own title (#372).

    Parked Smart-Duplicate backups never download -- only the member NZBGet
    finished (``completed_nzbid``, the poll's terminal NZBID) has files on
    disk, so only its post-date may vouch for a picker row. A backup can carry
    a different name than the pick (same release, other spelling), and the
    picker looks the ledger up by each row's own title, so it is recorded under
    ITS title (``title``, the pick's, only when it has none). A completed
    member without a pubdate (an NZBHydra duplicate upload) has nothing to
    record. record_download is best-effort and dedups epochs.
    """
    if completed_nzbid is None:
        return
    dupe = dupe or {}
    rows = list(dupe.get("backups") or []) + list(dupe.get("extras") or [])
    for row in rows:
        # str/int tolerant: the terminal history NZBID may be a string.
        if row.get("pubdate") and nzbget_api._same_nzbid(
            row.get("_nzbid"), completed_nzbid
        ):
            record_download(row.get("title") or title, row["pubdate"])


def _manifest_dupe_submission(nzb_url, title, params, settings_getter=None):
    """Join explicit manifest sources to the tracked Smart-Duplicates flow.

    The manifest already defines the selected group, so include every distinct
    alternative, bounded by ``nzbget_max_backups`` like any NZBGet fleet (0
    turns manifest backups off). The fleet still enforces DupeCheck and
    cancellation. Hash the exact group to avoid exposing URL credentials in
    NZBGet's DupeKey.
    """
    from resources.lib.router_play import _parse_max_backups

    sources = params.get("_source_urls")
    if not isinstance(sources, list):
        return params.get("_nzbget_dupe")
    urls = list(
        dict.fromkeys([nzb_url] + [u for u in sources if isinstance(u, str) and u])
    )
    if len(urls) < 2:
        return None
    getter = _bind_getter(settings_getter)
    # Same gate as a picker fleet (_dupe_max_backups): the NZBGet cap (0 = off).
    cap = _parse_max_backups(getter("nzbget_max_backups", "-1") or "-1")
    if cap == 0:
        return None
    # Hash credential-stripped identities: a regenerated manifest with a
    # rotated apikey or session token keeps the same DupeKey (and so the
    # resubmit ledger's held backups).
    identities = sorted({nzbget_submit_ledger.link_key(url) or url for url in urls})
    key = hashlib.sha256("\n".join(identities).encode("utf-8")).hexdigest()
    backups = [{"link": url, "title": title} for url in urls[1:]]
    return {
        "key": "btad:" + key,
        "backups": backups,
        "max_backups": cap,
    }


def _run_nzbget_backend(  # pylint: disable=too-many-arguments
    nzb_url,
    title,
    settings_getter,
    on_success,
    on_failure,
    download_identity=(None, None),
    completed_job=None,
    dupe=None,
    *,
    season_pack_record=None,
    episode_context=None,
    pick_indexer="",
):
    """Shared NZBGet flow: reuse completed files, else submit -> poll -> SMB.

    Calls ``on_success(video_url)`` exactly once on success, or
    ``on_failure(message)`` exactly once on any failure (``message`` is ``None``
    for the silent cancel exit); this core guarantees a single terminal callback
    and owns the progress dialog. ``download_identity`` is the
    ``(download_pubdate, download_size)`` pair recording the selected result's
    identity in the ledger for the picker's "DL" tag; ``episode_context``
    supplies the exact season/episode requested by the router. ``completed_job``
    is the corroborated history match played directly (nothing submitted) when
    its ``dest_dir`` still holds a playable video over SMB. ``dupe`` is the
    picker-computed NZBGet Smart-Duplicates submission (#372). ``pick_indexer``
    is the display name of the indexer the selected result came from, sent to
    NZBGet with its NZB.
    """
    dialog = None
    leave_job = False
    from resources.lib.nzbget_resolver_diag import diagnosed_failure

    holder = {}
    on_failure = diagnosed_failure(holder, on_failure)
    try:
        url, smb_root, timeout = _read_settings(settings_getter)
        if not all((url, smb_root)):
            on_failure(_string(30221))
            return

        dialog = nzbget_dialog.open_dialog(_addon_name(), _string(30218))
        ctx = _build_submit_ctx(
            settings_getter,
            smb_root,
            dialog,
            timeout,
            on_success,
            on_failure,
            dupe=dupe,
        )
        holder["ctx"] = ctx
        ctx.pick_indexer = str(pick_indexer or "")
        ctx.episode_context = (
            dict(episode_context) if isinstance(episode_context, dict) else None
        )
        ctx.season_pack_record = (
            dict(season_pack_record) if isinstance(season_pack_record, dict) else None
        )
        leave_job = _reuse_or_submit(
            ctx, nzb_url, title, completed_job, download_identity
        )
    except Exception as exc:  # pylint: disable=broad-except
        # str(exc) can echo the indexer nzb_url (apikey=...) or the
        # smb://user:pass@host root—redact before logging.
        xbmc.log(
            ("NeNeTeePee-Stream-Kodi: NZBGet resolve error: {}").format(
                _redact_text(str(exc))
            ),
            xbmc.LOGERROR,
        )
        on_failure(_string(30121))
    finally:
        _close_dialog(dialog)
        # leave_job documents the timeout policy: on a timeout or aborted outcome
        # the code deliberately does NOT cancel_job so the download can finish later.
        _ = leave_job


def _apply_resume(listitem, resume_seconds):
    """Set the playback resume point on the ListItem, if any.

    The resolver scrubs the stale plugin/TMDBHelper bookmark before handing
    off to NZBGet and passes its resume position here so a replay continues
    where the user left off instead of restarting from zero.
    """
    try:
        seconds = float(resume_seconds or 0)
    except (TypeError, ValueError):
        return
    if seconds > 0:
        listitem.setProperty("StartOffset", str(seconds))


def _arm_playback_monitor(video_url, resume_seconds, resume_key):
    """Hand the SMB session to the background ``NzbdavPlayer`` monitor.

    Writes the same Home-window properties resolver's
    ``_set_playback_monitor_properties`` sets (same keys/order) so the
    monitor—gated on ``nzbdav.active="true"``—picks up the NZBGet/SMB
    playback and persists a resume point under ``nzbdav.resume_key`` on
    stop. Without this the SMB path is never monitored, so no resume point is
    ever saved or read for it.

    ``resume_key`` is the resolver-supplied release identity; it falls back to
    ``video_url`` so a direct script/widget play (no identity threaded) still
    keys resume on the playable URL. Mirror resolver's keys but avoid importing
    it here so the two resolvers don't form an import cycle.
    """
    home = xbmcgui.Window(10000)
    home.setProperty("nzbdav.stream_url", video_url)
    home.setProperty("nzbdav.resume_key", resume_key or video_url)
    home.setProperty("nzbdav.resume_offset", str(resume_seconds))
    home.setProperty("nzbdav.stream_title", video_url.rsplit("/", 1)[-1])
    home.setProperty("nzbdav.active", "true")


def resolve_and_play_nzbget(
    handle, params, settings_getter=None, resume_seconds=0.0, resume_key=""
):
    """NZBGet entry for the handle-based ``resolve`` path (``/play``).

    Delivers the finished file via ``setResolvedUrl``—exactly one
    resolution per exit (success True, every failure False). ``resume_seconds``
    carries the scrubbed bookmark's resume position onto the ListItem;
    ``resume_key`` is the release identity the background monitor persists the
    new resume point under (falling back to the SMB URL when absent).
    """
    nzb_url = unquote(params.get("nzburl", ""))
    title = unquote(params.get("title", "")) or "submission"

    def on_success(video_url):
        from resources.lib import playback_context

        listitem = xbmcgui.ListItem(path=video_url)
        _apply_resume(listitem, resume_seconds)
        with playback_context.handoff(play_url=video_url) as session:
            playback_context.prepare_playback(
                listitem,
                playback_context.metadata_from_params(params),
                session_token=session,
            )
            _arm_playback_monitor(video_url, resume_seconds, resume_key)
            xbmcplugin.setResolvedUrl(handle, True, listitem)

    def on_failure(message):
        _resolve_failure(handle, message)

    _run_nzbget_backend(
        nzb_url,
        title,
        settings_getter,
        on_success,
        on_failure,
        download_identity=(
            params.get("_download_pubdate"),
            params.get("_download_size"),
        ),
        completed_job=params.get("_nzbget_completed_job"),
        dupe=_manifest_dupe_submission(nzb_url, title, params, settings_getter),
        season_pack_record=params.get("_season_pack"),
        episode_context=params.get("_episode_context"),
        pick_indexer=params.get("_selected_indexer", ""),
    )


def play_nzbget(
    nzb_url,
    title,
    params=None,
    settings_getter=None,
    resume_seconds=0.0,
    resume_key="",
):
    """NZBGet entry for the handle-less ``resolve_and_play`` path.

    ``resolve_and_play`` (TMDBHelper ``/resolve``, the in-addon search
    picker, and script-play) has no plugin handle, so the finished SMB file
    is started with ``xbmc.Player().play`` and failures only notify—
    mirroring the nzbdav ``resolve_and_play`` "no setResolvedUrl" contract.
    ``resume_seconds`` carries the scrubbed bookmark's resume position;
    ``resume_key`` is the release identity the background monitor persists the
    new resume point under (falling back to the SMB URL when absent).
    """
    resolve_params = params or {}
    if settings_getter is None:
        settings_getter = resolve_params.get("_settings_getter")

    def on_success(video_url):
        from resources.lib import playback_context

        listitem = xbmcgui.ListItem(path=video_url)
        _apply_resume(listitem, resume_seconds)
        with playback_context.handoff(play_url=video_url) as session:
            playback_context.prepare_playback(
                listitem,
                playback_context.metadata_from_params(resolve_params),
                session_token=session,
            )
            _arm_playback_monitor(video_url, resume_seconds, resume_key)
            xbmc.Player().play(video_url, listitem)

    def on_failure(message):
        if message:
            _notify(_addon_name(), message, 5000)

    _run_nzbget_backend(
        nzb_url,
        title,
        settings_getter,
        on_success,
        on_failure,
        download_identity=(
            resolve_params.get("_download_pubdate"),
            resolve_params.get("_download_size"),
        ),
        completed_job=resolve_params.get("_nzbget_completed_job"),
        dupe=_manifest_dupe_submission(nzb_url, title, resolve_params, settings_getter),
        season_pack_record=resolve_params.get("_season_pack"),
        episode_context=resolve_params.get("_episode_context"),
        pick_indexer=resolve_params.get("_selected_indexer", ""),
    )
