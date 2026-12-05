# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors

"""Localization helpers for Kodi-visible strings.

The two download backends, RustyGet and stock NZBGet, share one flow and one
set of strings, written for NZBGet. ``string`` shows them with the name of the
server the user chose (``playback_backend.server_name``), so a RustyGet user
reads "Sending 4 NZBs to RustyGet...".
"""

import time

import xbmcaddon

_FALLBACK_NAME = "NeNeTeePee-Stream-Kodi"
_FALLBACK_STRINGS = {
    30011: "Install TMDBHelper Player",
    30082: "Search cache cleared",
    30083: "Searching NZBHydra for {}...",
    30084: "Querying NZBHydra2...",
    30085: "Caching {} results...",
    30086: "Loaded {} results from cache",
    30087: "No results found for {}",
    30088: "Filtering results...",
    30089: "No results after filtering for {}",
    30091: "Clear Cache",
    30092: "Settings",
    30093: "Install NeNeTeePee-Stream-Kodi Player To",
    30094: "Player installed to: {}",
    30095: "Failed to install to: {}",
    30096: "No NZB URL provided",
    30097: "Submitting NZB to nzbdav...",
    30098: "Failed to submit NZB to nzbdav",
    30099: "Download timed out after {} seconds",
    30100: "Download failed",
    30101: "Download timed out",
    30102: "Queued...",
    30103: "Fetching NZB...",
    30104: "Waiting for propagation...",
    30105: "Downloading... {}%",
    30106: "Paused",
    30107: "WebDAV authentication failed. Check credentials.",
    30108: "WebDAV server error. Retrying...",
    30109: "WebDAV connection error. Check server.",
    30110: "{} sources found",
    30111: "Sorted by relevance",
    30112: "Showing {} of {} sources after filters",
    30367: "Showing all {} sources (filters off)",
    30368: "[Enter] Download & Play     [C] Show all ({} hidden)     [Esc] Back",
    30369: "[Enter] Download & Play     [C] Show filtered     [Esc] Back",
    30370: "[Enter] Download & Play     [Esc] Back",
    30371: "FILTERED: {}",
    30400: "Unknown",
    30477: "[Hold OK 5s] Filters off",
    30478: "{} copies on {} indexers",
    30479: "{} copies",
    30480: "1 copy on {}",
    30481: "{} releases · {} sources",
    30482: "Showing {} releases ({} of {} sources) after filters",
    30483: "Showing all {} sources in {} releases (filters off)",
    30484: "Indexer",
    30485: "Size",
    30486: "Age",
    30487: "Already downloaded. Enter plays it without a new download.",
    30488: "Enter plays the top copy.",
    # The picker's panel line above 30487 / 30488 for a struck-through release.
    30770: "Struck through: a {} of this release is in the list.",
    30489: "+{} more",
    # 30115/30116/30121 are surfaced from the service-side retry/error
    # handler when strings.po hasn't been loaded yet (early in service
    # startup). Without these, the user saw a blank notification body.
    # 30055 is the excluded-groups dialog label used by router.py.
    # All five are duplicated here from
    # `resources/language/resource.language.en_gb/strings.po` so any
    # future translator change there should be mirrored here too. TODO.md §H.2-M40.
    30055: "Configure Excluded Groups...",
    30115: "Stream failed. Try an MKV version or check nzbdav server.",
    30116: "Stream failed after {} retries. Try a different source.",
    30120: "Completed but no video file found on WebDAV",
    30121: ("Playback failed to start. The stream may be unavailable or corrupted."),
    30122: "NZB submit timeout (seconds)",
    30124: (
        "nzbdav rejected the submission (HTTP {0}). "
        "Server message: {1}. Check nzbdav's logs for details."
    ),
    30193: (
        "{0} blocked the NZB download: too many requests. "
        "Wait before submitting more from that indexer or choose another source."
    ),
    30194: (
        "The selected indexer blocked the NZB download: too many requests. "
        "Wait before submitting more or choose another source."
    ),
    30163: "Indexers",
    30164: (
        "Use this if you do not have Prowlarr or NZBHydra2 set up. "
        "Enable direct indexers below, choose the indexers you use, "
        "and enter each API key."
    ),
    30165: "Enable direct Newznab indexers",
    30166: "Popular Indexers",
    30167: "Custom Newznab Indexers",
    30168: "API URL",
    30169: "Custom Indexer 1",
    30170: "Custom Indexer 2",
    30171: "Custom Indexer 3",
    30172: "Indexer Name",
    30173: "Test Direct Indexers",
    30174: "NZB.life / NZB.su",
    30175: "DrunkenSlug",
    30176: "No direct indexers configured",
    30177: "Direct indexers OK: {}/{}",
    30178: "Direct indexers failed: {}",
    30179: "NZBGeek",
    30180: "NZBFinder",
    30181: "NZBPlanet",
    30182: "DOGnzb",
    30186: "Switched to fallback stream",
    30187: "No known fallback matches found",
    30188: "Test WebDAV Connection",
    30189: "WebDAV connection OK",
    30190: "WebDAV authentication failed. Check credentials.",
    30191: "WebDAV server error. Check server logs.",
    30192: "WebDAV connection error. Check server.",
    30195: "Manage Indexers",
    30196: "Refresh NZBHydra2 Caps",
    30208: "NZBGet",
    30209: "NZBGet Backend",
    30210: "Use NZBGet instead of nzbdav for playback",
    30211: "Server URL",
    30212: "Server username",
    30213: "Server password",
    30214: "Category",
    30215: "Test server connection",
    30216: "Completed Folder (SMB or Local Path)",
    30217: "Test Completed Folder",
    30218: "Submitting NZB to NZBGet...",
    30219: "Post-processing...",
    30220: "Download failed in NZBGet",
    30221: "NZBGet not configured",
    30222: "Failed to submit NZB to NZBGet",
    30223: "No video file found in completed folder",
    30224: "NZBGet connection OK",
    30225: "NZBGet connection failed",
    30226: "Completed folder reachable",
    30227: "Completed folder not reachable",
    30364: "Already downloaded season pack - Episodes {}",
    30365: "The downloaded season pack is no longer available. Choose another result.",
    30621: "The share came back, but the video still isn't there: {}",
    30622: "{} is mounted again. Play the title again.",
    30623: (
        "The network share at {} isn't mounted. NZBGet finished the download, "
        "but Kodi can't see it."
    ),
    30624: "The completed folder {} doesn't exist on this device.",
    30625: (
        "The completed folder {} is empty. If it's a network mount, the share "
        "may not be mounted."
    ),
    30626: "This isn't in the completed folder: {}",
    30627: "The release folder has no playable video: {}",
    30628: "The video can't be read: {} ({})",
    30629: "The file looks fine from this device. Check kodi.log for details.",
    30630: "Kodi reported:",
    30631: "Close",
    30632: "Remount share",
    30633: "Couldn't remount {}: {}",
    30634: "Remounting {}. This can take up to a minute.",
    30635: "Canceled.",
    30636: "It still isn't mounted.",
    # The NZBGet download dialog and its toast (nzbget_progress.py).
    30637: "Copy {} of {}",
    30638: "Copy {}",
    30639: "downloading {}%",
    30640: "waiting in the queue",
    30641: "checking the files",
    30642: "repairing",
    30643: "unpacking",
    30644: "moving into place",
    30645: "finishing up",
    30646: "{} of {} GB",
    30647: "{} MB/s",
    30648: "about {} left",
    30649: "Copy {} failed: {}",
    30650: "{} copies failed. Last one: {}",
    30651: "Waiting for the next copy...",
    30652: "{} copies ready",
    30653: "1 copy ready",
    30654: "too many missing articles",
    30655: "it could not be repaired",
    30656: "it could not be unpacked",
    30657: "it needs a password",
    30658: "the download disk is full",
    30659: "NZBGet skipped it as a duplicate",
    30660: "the files are damaged",
    30661: "NZBGet reported {}",
    30662: "the files could not be moved",
    30663: "NZBGet could not read the NZB",
    30664: "it was removed from NZBGet",
    30665: "{} - health {}%",
    30616: "Downloading NZBs {} of {}",
    30617: "Sending {} NZBs to NZBGet...",
    30666: "Download started",
    30667: "{} x{}",
    30668: "Not sent: {}",
    30669: "{} refused {}",
    30670: "{} could not be downloaded",
    30671: "1 duplicate upload",
    30672: "{} duplicate uploads",
    30771: "1 pack under this name",
    30772: "{} packs under this name",
    30787: "1 post that is not this release",
    30788: "{} posts that are not this release",
    30773: "[Left/Right] NFO and MediaInfo",
    30774: "Page {} / {}",
    30775: "[Left/Right] Other tab",
    30776: "[Up/Down] Page",
    30777: "[Back] Close",
    30778: "Asking {} indexers for the NFO and MediaInfo...",
    30779: "Asking {} indexer for the NFO and MediaInfo...",
    30780: "No indexer has an NFO or MediaInfo for this release.",
    30781: "NEW",
    30673: "Backups: {}",
    30674: "1 twin",
    30675: "{} twins",
    30676: "1 alt",
    30677: "{} alts",
    30678: "{} of {} copies ready",
    30679: "running NZBGet's scripts",
    30680: "repairing from backups",
    30681: "{} ({})",
    30682: "1 article missing",
    30683: "{} articles missing",
    30684: "{} recovered from backups",
    30685: "{} MB rebuilt by stream repair",
    30686: "repairing live from backups",
    30687: "{} so far",
    30688: "Parity: {} on hold - not needed so far",
    30689: "Parity: {} of {} taken off hold for repair",
    30690: "Repair needs {} parity blocks - {} requested",
    30691: "{} GB",
    30692: "{} MB",
    30693: "Repair needs {} parity blocks",
    30694: "Cancel",
    30695: "Cancelling...",
    30789: "Stop this download?",
    30790: "Yes, stop it and remove it and its files from NZBGet",
    30791: "Yes, go back but keep it downloading in NZBGet",
    30792: "No, keep watching the download",
    30793: "Left downloading in NZBGet",
    30794: "Going back. The download keeps running in NZBGet.",
    30795: "Quit the release list?",
    30796: "Quit",
    30797: "Quit & drop cache (the next open searches again)",
    30798: "Cancel",
    30799: "Search cache dropped for this title",
    30800: "Could not drop the search cache for this title",
    30801: "RustyGet",
    30802: (
        "Connected, but this server is not RustyGet. Downloads still work, "
        "sent one NZB at a time. To match the server, set Playback backend "
        "to NZBGet."
    ),
    30803: "{} failed {} ({})",
    30804: "HTTP {}",
    30805: "timed out",
    30806: "no connection",
    30807: "not an NZB",
    30808: "{} failed {}",
    30696: "not downloading 1 duplicate",
    30697: "not downloading {} duplicates",
    30700: "{} copies ({} listings on {} indexers)",
    30701: "1 copy ({} listings on {} indexers)",
    30702: "1 copy",
    30703: "{} - part {} of {}",
    30704: "{} - part {}",
    30707: (
        "This release was downloaded before, but its files are no longer in "
        "the completed folder. Download it again?"
    ),
    30708: "Download again",
    30709: "Cancel",
    30710: "Finding sources",
    30711: "Identify the title",
    30712: "Search",
    30713: "Indexer responses",
    30714: "Release details",
    30715: "Prepare the list",
    30716: "Indexers",
    30718: "Log file: {}[CR]The add-on's lines start with {}.",
    30719: "{} · Season {}, Episode {}",
    30720: "{} · Season {}",
    30721: "{} (looked up)",
    30722: "No IDs supplied; searching by title",
    30723: "Reading the title",
    30724: "Waiting for {}",
    30725: "Using results saved moments ago",
    30726: "Using results saved {} min ago",
    30727: "Using results saved {} h ago",
    30728: "Nothing matched the ID; trying the title",
    30729: "{} results from {}",
    30730: "{} results",
    30731: "No results",
    30732: "The search failed",
    30733: "{} failed: {}",
    30734: "{} of {} indexers answered · {} results",
    30735: "{} results from {} indexers",
    30736: "No answer from {}",
    30737: "{} and {} more",
    30738: "searching…",
    30739: "{} results",
    30740: "1 result",
    30741: "no results",
    30742: "failed: {}",
    30743: "failed",
    30744: "Ranking {} results",
    30745: "Checking the top {} releases",
    30746: "Checking the top release",
    30747: "Asking {}",
    30748: "Turned off in settings",
    30749: "Nothing new to read for the top releases",
    30750: "MediaInfo from {}",
    30751: "NFO from {}",
    30752: "No new details for these releases",
    30753: "Refused by {}",
    30754: "No answer from {}",
    30755: "Still waiting on {}; carrying on",
    30756: "{} read",
    30757: "{}: nothing new",
    30758: "{} refused",
    30759: "{} failed",
    30760: "Filtering and sorting {} results",
    30761: "Checking what is already downloaded",
    30762: "{} of {} results match your filters",
    30763: "Opening the list",
    30764: "Playing the best match",
    30765: "Each indexer's answer appears here",
    30769: "Direct indexers",
}


# The chosen download server's name, re-read from the saved settings at most
# this often: the download dialog asks for a string several times a second.
_SERVER_NAME_TTL = 5.0
_SERVER_NAME = {"name": None, "at": 0.0}


def _server_text(text):
    """``text`` with the chosen download server's name in place of ``NZBGet``.

    Left as written: the bare name ``NZBGet`` (the stock backend's own label)
    and any sentence that names RustyGet itself, because it is telling the two
    servers apart ("this server is not RustyGet ... set Playback backend to
    NZBGet").
    """
    if "NZBGet" not in text or text == "NZBGet" or "RustyGet" in text:
        return text
    now = time.monotonic()
    name = _SERVER_NAME["name"]
    if name is None or now - _SERVER_NAME["at"] > _SERVER_NAME_TTL:
        try:
            from resources.lib.playback_backend import server_name

            name = server_name()
        except Exception:  # pylint: disable=broad-except
            name = "NZBGet"
        if not isinstance(name, str) or not name:
            name = "NZBGet"
        _SERVER_NAME.update(name=name, at=now)
    return text if name == "NZBGet" else text.replace("NZBGet", name)


def addon():
    """Return the active addon instance, or None if Kodi isn't fully up yet.

    Early in service startup, `xbmcaddon.Addon("plugin.video.nzbdav")` can raise
    RuntimeError ("unknown addon id") because the plugin subsystem hasn't finished
    registering the addon. Return None so callers fall through to their fallback
    instead of crashing the service entry point.
    """
    try:
        return xbmcaddon.Addon("plugin.video.nzbdav")
    except RuntimeError:
        return None


def addon_name():
    """Return the localized addon name from addon metadata."""
    a = addon()
    if a is None:
        return _FALLBACK_NAME
    name = a.getAddonInfo("name")
    return name if isinstance(name, str) and name else _FALLBACK_NAME


def string(msg_id):
    """Return a localized string by numeric id.

    When neither Kodi nor _FALLBACK_STRINGS knows the id, return a
    visible sentinel ``"#<id>"`` and log a warning, so missing keys
    surface in both the UI and the logs instead of being silently
    dropped (which used to leave dialogs / notifications with empty
    bodies and no clue what was wrong).
    """
    a = addon()
    if a is not None:
        value = a.getLocalizedString(msg_id)
        if isinstance(value, str) and value:
            return _server_text(value)
    fallback = _FALLBACK_STRINGS.get(msg_id, "")
    if fallback:
        return _server_text(fallback)
    try:
        import xbmc

        xbmc.log(
            "NeNeTeePee-Stream-Kodi: missing localized string id={}".format(msg_id),
            xbmc.LOGWARNING,
        )
    except Exception:  # pylint: disable=broad-except
        pass
    return "#{}".format(msg_id)


def fmt(msg_id, *args, **kwargs):
    """Format a localized string with arguments.

    Wrapped in try/except (TODO.md §H.3): if the localized template's
    placeholder count is wrong (for example, translator dropped a `{1}`) or the
    caller supplies the wrong number of args, the call would otherwise raise
    IndexError / KeyError out of every dialog and notification site.
    Fall back to the raw template plus a stringified arg list so the
    user still gets something useful, and log the underlying mismatch
    so the bad string can be fixed.
    """
    template = string(msg_id)
    # If string() returned the missing-key sentinel (#<id>) or "" (for
    # the legacy code path), the template has no placeholders. Surface
    # the id and the args the caller passed instead of producing the
    # leading-space gibberish (for example, " ('foo',)") that the suffix branch
    # used to emit on an empty template.
    if not template or template.startswith("#"):
        return "#{} args={}".format(msg_id, args)
    try:
        return template.format(*args, **kwargs)
    except (IndexError, KeyError, ValueError) as exc:
        try:
            import xbmc

            xbmc.log(
                "NeNeTeePee-Stream-Kodi: i18n.fmt({}) format failure ({}); "
                "args={!r} kwargs={!r}".format(msg_id, exc, args, kwargs),
                xbmc.LOGWARNING,
            )
        except Exception:  # pylint: disable=broad-except
            pass
        suffix = (
            " ({})".format(", ".join(repr(a) for a in args)) if args or kwargs else ""
        )
        return template + suffix
