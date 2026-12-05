# Changelog

All notable changes to the **NeNeTeePee-Stream-Kodi addon** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

[![Latest Release](https://img.shields.io/github/v/release/Appz4Fun/NeNeTeePee-Stream-Kodi?label=latest&color=FF570A)](https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/latest)

---

## Quick navigation

| Version | Released | What it's about |
|---|---|---|
| [Unreleased](#unreleased--main) | on `main` | RustyGet and NZBGet as separate Playback backend choices (the old NZBGet choice is RustyGet; the new one uses only the stock NZBGet API); NFO and MediaInfo viewer in the picker (Left or Right on a release), with `NFO` and `MEDIAINFO` tags on the rows; One row per upload in the picker: names with no group listed together, a cut-short or re-named listing takes its upload's tags, a picker open in about half the time; Search progress window between play and the picker, with per-indexer results and failures; episode searches list the requested episode only, and a daily show's requested night; normalized release names in the picker, HYBRID as its own attribute and colored tag, Dolby Digital Plus / Atmos / DTS:X read correctly, three audio ranking tiers, CiNEPHiLES and FraMeSToR pinned first in their resolution |
| **[2.0.0-rc.1](#200-rc1--2026-11-09)** | 2026-11-09 | List compacted picker (one row per release), one same-release rule for the picker and NZBGet backups, more NZB copies rank first among relevance ties, release groups read in more names; playback failure dialog with file and mount diagnosis, one-tap share remount; backend-specific playback options under Playback backend; NZBGet backups independent of the nzbdav fallback switch; next episode after one ends, including season rollover |
| **[2.0.0-beta.3](#200-beta3--2026-10-11)** | 2026-10-11 | Renamed NeNeTeePee-Stream-Kodi, StreamNZB backend and one Playback backend section, NZBGet duplicate backups in one request, complete media filters and resolution-then-HDR-then-REMUX ranking, picker show-all toggle, TMDbHelper scrobbling restored, EBML-aware MKV/WebM gap concealment, search cache in minutes shared with TMDBHelper plays |
| **[2.0.0-beta.2](#200-beta2--2026-07-18)** | 2026-07-18 | Exact season-pack episode reuse, SMB readability gate before playback, results-dialog label scrolling, unified XML-safety parsing |
| **[2.0.0-beta.1](#200-beta1--2026-07-09)** | 2026-07-09 | NZBGet backend + Smart Duplicates, tiered fallback/dropout hardening, manual indexer manager, TVDB-aware TV search, versioned settings.xml with per-option help text, unified XXE protection, large complexity-reduction refactor, MkDocs documentation site |
| **[1.2.3](#123--2026-05-08)** | 2026-05-08 | Proxy fallback hardening, repo install checksum fix, RunScript path reliability |
| **[1.2.2](#122--2026-05-07)** | 2026-05-07 | Kodi add-on info freeze hotfix |
| **[1.2.1](#121--2026-05-07)** | 2026-05-07 | Synthetic indexer-size fallback manifests, prefetch indexer-size gate, NZB fetch LRU, stale-progress failure fix |
| **[1.2.0](#120--2026-05-07)** | 2026-05-07 | RunScript fallback discovery wiring, thread-safe settings plumbing through fallback path, deferred fallback prefetch, probe-thread starvation survival, NZBHydra2 result cap raised |
| **[1.1.0](#110--2026-05-07)** | 2026-05-07 | TMDBHelper RunScript playback handoff, script-safe settings reads, faster post-picker resolver handoff, direct MKV start, clearer submit errors |
| **[1.0.9](#109--2026-05-06)** | 2026-05-06 | Fallback discovery and live failover speed, longer live-service timeouts, dev-only live fallback tests |
| **[1.0.8](#108--2026-05-05)** | 2026-05-05 | Fallback manifest hardening, shared HTTP fetch path, malformed group-size fail-closed behavior |
| **[1.0.7](#107--2026-05-04)** | 2026-05-04 | Fallback streams enabled by default, 5 standby submits, pass-through playback, NZB-manifest grouping, 1000-sample validation, fallback-only recovery |
| **[1.0.6](#106--2026-05-04)** | 2026-05-04 | Pass-through-first proxy, live duplicate-release fallback streams, authenticated settings checks, fallback worker cleanup, threshold-zero remux semantics |
| **[1.0.5](#105--2026-05-04)** | 2026-05-04 | Direct Newznab indexers, manual Indexers settings, concurrent provider fan-out, Kodi repo publishing fixes, WebDAV range compatibility, cache eviction race fix |
| **[1.0.4](#104--2026-04-25)** | 2026-04-25 | Pass-through stall watchdog (closes the slow-trickle wedge where seek doesn't unstick), proxy seek perf, sha256 cache keys, credential redaction sweep, Prowlarr UI label fix, §H.2 audit closure batch |
| **[1.0.3](#103--2026-04-23)** | 2026-04-23 | Hotfix: ffmpeg safety check no longer rejects -headers values with legitimate CR/LF—unblocks every auth'd force-remux stream that regressed in v1.0.0-pre-alpha/v1.0.1/v1.0.2 |
| **[1.0.2](#102--2026-04-23)** | 2026-04-23 | Hotfix: find_video_file no longer rejects cross-origin PROPFIND hrefs—unblocks reverse-proxied nzbdav setups that regressed in v1.0.0-pre-alpha / v1.0.1 |
| **[1.0.1](#101--2026-04-23)** | 2026-04-23 | Source-data Dolby Vision probe: pure-Python RPU parser replaces the ffmpeg-stderr probe, adds P7 MEL/FEL discrimination with a hybrid routing matrix that keeps the 2026-04-15 P8 matroska fix in place |
| **[1.0.0-pre-alpha](#100-pre-alpha--2026-04-15)** | 2026-04-15 | Force-remux for 20 GB+ files (matroska default), self-healing fmp4 HLS opt-in (full random seek, DV-aware), threaded submit + queue adoption, real-ffmpeg integration tests, PROXY.md |
| **[0.6.21](#0621--2026-04-13)** | 2026-04-13 | Stale-job cleanup + real nzbdav error messages on submit failure |
| **[0.6.20](#0620--2026-04-13)** | 2026-04-13 | Resolve-loop: no UI freeze, no silent retry on bad WebDAV creds |
| **[0.6.19](#0619--2026-04-12)** | 2026-04-12 | README refresh + pylint CI fix |
| **[0.6.18](#0618--2026-04-12)** | 2026-04-12 | Big MKVs play, seek, and self-heal. **Recommended upgrade.** |
| [0.6.17](#0617--2026-04-12) | 2026-04-12 | Clean up zombie ffmpeg after a stall |
| [0.6.16](#0616--2026-04-12) | 2026-04-12 | First attempt at fixing huge MKVs (superseded by 0.6.18) |
| **[0.6.15](#0615--2026-04-12)** | 2026-04-12 | Stream survives missing Usenet articles |
| **[0.6.14](#0614--2026-04-12)** | 2026-04-12 | Route every file through the local proxy |
| [0.6.13](#0613--2026-04-12) | 2026-04-12 | Configurable NZB submit timeout |
| [0.6.12](#0612--2026-04-12) | 2026-04-12 | Fix replaying the same NZB |
| [0.6.11](#0611--2026-04-12) | 2026-04-12 | Full modal error dialogs |
| [0.6.10](#0610--2026-04-12) | 2026-04-12 | Modal dialogs on every playback failure |
| [0.6.9](#069--2026-04-12) | 2026-04-12 | Deduplicate NZBs across indexers |
| [0.6.8](#068--2026-04-12) | 2026-04-12 | Auth header fix, modal download errors |
| [0.6.7](#067--2026-04-10) | 2026-04-10 | Pylint hygiene |
| [0.6.6](#066--2026-04-10) | 2026-04-10 | Redact secrets from logs |
| [0.6.5](#065--2026-04-10) | 2026-04-10 | Surface failures to the user |
| [0.6.2](#062--2026-04-10) | 2026-04-10 | Flaky test fix |
| [0.6.1](#061--2026-04-10) | 2026-04-10 | Narrow exception handlers |
| **[0.6.0](#060--2026-04-07)** | 2026-04-07 | Native MP4 seeking via pure-Python moov proxy |
| [0.5.0](#050--2026-04-06) | 2026-04-06 | Release-group dialogs, settings simplification |
| **[0.4.3](#043--2026-04-06)** | 2026-04-06 | Stream proxy + MP4→MKV remux (first cut) |
| [0.4.1](#041--2026-04-06) | 2026-04-06 | Security review fixes |
| [0.4.0](#040--2026-04-06) | 2026-04-06 | Lightning-bolt "already downloaded" indicator |
| [0.3.0](#030--2026-04-05) | 2026-04-05 | CoreELEC streaming, Test Connection buttons |
| [0.2.0](#020--2026-04-05) | 2026-04-05 | Kodi localization |
| **[0.1.0](#010--2026-04-05)** | 2026-04-05 | Initial release |

> **Bolded** versions are either major features or recommended upgrades.

---

## [Unreleased][] — main

### Added

- **RustyGet and NZBGet are separate Playback backend choices.** The choice
  that was called **NZBGet** is now **RustyGet**, with the same behavior:
  every copy of a release goes to the server in one `appendfleet` call and
  the server starts the healthiest. A new **NZBGet** choice is for a stock
  NZBGet or nzbget-ng server and uses only the upstream JSON-RPC API: one
  `append` call per NZB, never `appendfleet`, with the NZB sent exactly as
  downloaded and the indexer's name only in the `Indexer` post-processing
  parameter. Backups still work through NZBGet's Smart Duplicates
  ([Connect RustyGet or NZBGet](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/backends/nzbget/)).
    - A saved **NZBGet** choice carries over as **RustyGet** with nothing to
      change, and both choices share the server address, login, category and
      completed folder.
    - The server fields are now **Server URL**, **Server username**,
      **Server password**, **Category** and **Test server connection**.
    - With RustyGet chosen, **Test server connection** says when the server
      is not RustyGet. Downloads still work on such a server, one NZB at a
      time.
    - Dialogs and notifications name the server you chose, for example
      `Sending 9 NZBs to RustyGet...`.
- **Back in the release list asks first, and can search a title again.** A
  menu offers three choices: quit, quit and drop the stored search for this
  title so the next open asks the indexers again, or cancel and stay in the
  list. Before, the only way to search again within the cache window was to
  clear every title's cache from the main menu
  ([Search one title again](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/features/search-and-indexers/#search-one-title-again)).
- **NZBGet is told which indexer each NZB came from.** A bulk copy is named
  `Release.Name [NZBgeek copy 01].nzb` in place of `[NZBDAV copy 01]`
  (`[copy 01]` when the indexer isn't known), the NZB's `<head>` gets a
  `<meta type="indexer">` line unless it already names one, and an individual
  `append` also carries an `Indexer` post-processing parameter
  ([The indexer each NZB came from](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/features/nzbget-backend/#the-indexer-each-nzb-came-from)).
- **Cancel or Back during an NZBGet download asks first.** A menu offers
  three choices: stop it and remove it and its files from NZBGet (what a press
  used to do), go back but keep it downloading in NZBGet, or keep watching
  the download
  ([Cancel and Back](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/features/nzbget-backend/#cancel-and-back)).
- **A REPACK or PROPER ranks above the release it replaces**, even when the
  first post has more NZB copies. Before, the struck-through first post
  could lead the picker because it had been listed by more indexers
  ([Sorting](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/settings/sorting/)).
- **Read a release's NFO and MediaInfo from the picker.** Left or Right on a
  release opens a viewer over the list
  ([NFO and MediaInfo viewer](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/features/nfo-viewer/)):
    - One tab per unique text. Indexers mostly carry the very same NFO, so
      identical texts share a tab that lists every indexer carrying it.
    - The text is drawn with the add-on's own terminal font, so NFO art lines
      up on any skin, and is paged for the screen: the header says how many
      pages there are, and Up and Down turn them.
    - Under the text, what it says of the release (resolution, dynamic range,
      codec, audio, source, group), each with a check when the listing's name
      already says it or a small NEW when the text is where it comes from.
    - Rows of the picker carry `NFO` and `MEDIAINFO` tags for what there is
      to open, beside `HYBRID` and `REPACK`, and the bottom bar lists the
      shortcut.
    - What the search already read is shown at once. Each other indexer that
      lists the release is asked once, when the viewer opens, and never again
      for that release.

- **Listings of one upload are one picker row, however the indexers named
  them.** A search listed the same files several times: under a name one
  indexer cut short (`...H.265` for `...H.265-FLUX`), under one with a tag
  dropped (`DV` for `DV.HDR`), under the bare title, and under names with no
  release group, which were never grouped at all. On 23 real searches a third
  of the picker was names with no group. Now:
    - Listings with no release group that carry the same name, in any
      spelling, are one release: one row with its copy count, ranked and
      size-checked as one, each a backup of the other on the NZBGet backend.
      Where one such name is listed at sizes far apart (more than 1.35x
      between neighbours), each size range is its own row, labelled
      `NOGRP-A` for the largest posts, `NOGRP-B` and so on.
      A name with no group still never joins a release that has one.
    - Listings with the same exact size in bytes are one upload when they
      name the same film or episode, or when one name is the start of the
      other and both were posted within two minutes. A listing with no
      group takes the group of the named listing it is an upload of (and
      its whole parse when its name is that one cut short); it keeps every
      tag it states otherwise. Two names from one group for one upload
      (`DV` here, `DV.HDR` there), or a group and its cut (`-GUA` beside
      `-GUACAMOLE`), become one row with every listing of both names. A
      listing that states a group is never changed, and a size an indexer
      rounded is ignored.
    - A trailing word after a language (`...AAC.7.1.Japanese.Tigole`) is the
      group when two or more other listings of the search carry it as theirs,
      and a library manager's file name
      (`Show - S01E02 - Title[WEBDL-1080p.AC3.h264.EDITH]`) is read from its
      bracketed tags.

  On those 23 searches the picker went from 8,450 rows to 6,490, and uploads
  shown as two or more rows from 611 to 28.

- **A backup that holds your pick's own files is sent first, and a pack under
  the release's name is not sent** (NZBGet backend). An NZB gives every
  segment's size, and a repost of the same files gives the same sizes in the
  same order. While it reads a fetched NZB's Message-IDs the add-on now
  gathers those sizes too. A backup whose matching files make up 90% of the
  smaller posting's bytes holds the same files and goes ahead of the other
  backups (sent first, and given the highest backup score on a server that
  fails over by score); one that holds the pick's files among other
  episodes, at 1.35 times its size or more, is a pack (a season listed as
  one episode) and is left out, counted in the dialog as
  `1 pack under this name`. A larger posting of the same single episode is a
  complete copy and is kept. A posting cut into articles of one fixed size
  says nothing and is sent as before.

- **A search progress window replaces the corner spinner between play and the
  release list.** It follows five stages live: the title with its season,
  episode and TMDb, TVDB and IMDb IDs (marking the ones the add-on looked up);
  the search and which provider it is waiting for; how many indexers answered
  and which did not; which indexers supplied the NFO or MediaInfo of the top
  releases; and the list being filtered, sorted and checked for downloads. A
  table lists every indexer with its result count and response time, or the
  reason it failed (`failed: 403 Forbidden`). NZBHydra2's per-indexer outcomes
  are read from Hydra's search history right after the search, two local
  requests that fail soft to the indexer names in the results. The window shows
  elapsed time, where `kodi.log` is on the device and a **Cancel** button, and
  each stage change is logged as a `Search progress:` line. **Show search
  progress window** (`search_progress_window`, Sorting, on by default) turns it
  off; Kodi's corner indicator, which now names the stage in hand, is used then
  and whenever the window cannot open.

- **AI upscales rank last in their resolution, and a setting hides them.**
  `Street Fighter II The Animated Movie 4k [2160]-AI-Raws` led the 2160p
  releases of a search: its name states 2160p, but the video is an upscale
  of a lower-resolution source. A release tagged as an upscale now ranks
  below every other release of its resolution under Relevance, and
  **Hide AI upscales** (`filter_hide_ai_upscales`, Keyword filters, off by
  default) removes them. The tag is an `AI` release group (`-AI-Raws`,
  `-AI`), `AI` beside an upscale word, an upscale tag after the year,
  episode or resolution (`UPSCALED`, `ESRGAN.Upscale`, `UpsUHD`), or a bare
  `AI` among the technical tags. `AI` in a title (`A.I. Artificial
  Intelligence`, `The AI Doc`, an episode named `Alien A.I.`) or inside a
  word is never one. The picker names such a release `[UPSCALE]` and tags it
  in red, and an upscale is no longer grouped with, or used as a backup of,
  the release it was made from.

- **REPACK is a colored tag in the picker, and the release it replaces is
  struck through.** A REPACK (a RERIP reads as one) or a PROPER now has an
  orange slot of its own on the row's second line and in the side panel,
  beside HYBRID. When the list also holds the same release without the tag,
  from the same group and equal in everything else the same-release rule
  compares (title, year or episode, edition, resolution, HDR, audio, channels,
  source, codec, HYBRID), that older release's name is greyed and struck
  through in both views, and in List compacted the side panel says why. A
  REPACK or PROPER written straight after a daily show's air date
  (`Show.2026.11.12.REPACK.1080p`) is now read as one; it was missed, so the
  fixed episode was grouped as a copy of the faulty one. Only a word written
  as a tag strikes anything: `Proper` in an episode title or a guest's name
  (`S03E02.A.Proper.Send.Off.720p`) does not, and a release whose own tag the
  picker is unsure of is never struck through. Another group's PROPER
  strikes nothing: it is a different encode. A release is struck through only
  while its replacement is in the view, so a filtered-out REPACK strikes
  nothing until **Show all**. Kodi's text has no strikethrough and a skin's
  font may lack the stroke character, so the line is drawn by the picker and
  its length is estimated from the name; it can run a few letters past the end
  on some skins.

- **The audio a release's NFO names is read for the top releases.** A name
  such as `Movie.2004.MULTi.1080p.BluRay.x264-GRP` tags no audio and ranked
  as "audio unknown"; its NFO says `DTS-HD MA 5.1`. When an indexer offers a
  release's NFO with its search result, the add-on reads it for the first
  three releases of a search (`nfo_audio_releases`, 0 for off) and uses the
  formats and channel count it names for the release's label and ranking.
  What was read wins over the name: `DTS.5.1` in a name whose NFO says
  `DTS-HD MA 7.1` is DTS-HD MA 7.1. A name's Atmos or DTS:X tag is kept when
  a hand-written NFO leads with the same track and leaves the word out.
  An NFO is checked against the release's name first: one about another
  film, episode or group is not used, and one that names no release only
  adds to what the name tags.
  Where the indexer also serves MediaInfo (Treasure Maps does, from
  `/api/v1/releases/<id>/mediainfo`), that is asked for first: it lists
  every audio track with its format, Atmos or DTS:X marker and channel
  count, so a WEB-DL named `DDP5.1` whose file carries Atmos is labelled
  `DD+ Atmos 5.1`. The NFO is read when the release has no MediaInfo. One or
  two API calls to that indexer per release, done once and remembered for
  every listing of that name. The picker waits two seconds at most for the
  answers. The link is followed only to the indexer the result came from
  and is never logged.
- **Each indexer is asked for what it has, and MediaInfo's video facts are
  read too.** A table of the indexers that were checked says which have an
  NFO call and which a MediaInfo call, so an indexer is no longer probed for
  a call it lacks; one that is not in the table is still asked once. A
  release that several indexers list is asked about on the one that serves
  MediaInfo, and its NFO is read from an indexer that flags only the
  releases it has one for, then from one more when that one had none (three
  requests per release at most). Drunken Slug and Digital Carnage send their NFO link with the
  key under a name their API refuses ("Missing parameter (apikey)"): the
  same key is now sent as `apikey`, and Drunken Slug's link, which comes
  without an NFO flag, is taken. With direct indexers the add-on holds the
  key, so it asks by release id: the NFO for a result flagged as having one,
  MediaInfo where the indexer serves it. Through NZBHydra2, a result with no
  link from an indexer that serves MediaInfo is asked about with the key of
  another result of that indexer. From MediaInfo, or from an NFO that is
  MediaInfo text and holds the release's own name, the add-on now also reads the HDR
  format, the Dolby Vision profile and the bit depth: the HDR format
  replaces the name's for the label, the HDR filter and the ranking, and the
  picker shows the profile (`DV P8 HDR10`). See
  [What each indexer tells before a download](https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/features/quality-filtering/#what-each-indexer-tells-before-a-download).
- **The dialog counts the listings it does not download.** A release shown
  as 20 copies could send 10 NZBs with nothing saying why: several indexers
  list the same upload, and one NZB per upload is fetched. While the NZBs
  download the first line now reads `Downloading NZBs 6 of 9 - not
  downloading 5 duplicates`, and the `Not sent` line counts them with the
  copies found to be the same posting after download: `Not sent: Square Eyed
  refused 2, 5 duplicate uploads`. A listing left aside is still asked for
  if its upload's first listing fails, as before.
- **The NZBGet download dialog is the add-on's own window, without the
  progress bar.** The first line already carries the percent, and the window
  has room for eight lines where Kodi's dialog had four: the copy and its
  stage, size and speed, a failed copy, missing articles, parity, the backups
  and what was not sent can all show at once. Cancel, Back and Escape stop
  the play, and a cancel is seen at once. Kodi's own dialog is used if the
  window cannot be opened.
- **The dialog says what the parity is doing.** NZBGet queues a release's
  extra par2 volumes paused and fetches only what a repair asks for. A new
  line reads `Parity: 3.7 GB on hold - not needed so far`; when a repair
  asks, `Parity: 1.2 GB of 3.7 GB taken off hold for repair`, with the block
  counts NZBGet logged under it: `Repair needs 112 parity blocks - 128
  requested`.
- **The NZBGet dialog says what was sent, what was left out, and what the
  backups are.** While the copies are handed to NZBGet it lists the indexers
  they came from and anything not sent: `Not sent: Digital Carnage refused 1,
  1 duplicate upload`. While a copy downloads, a new line reads `Backups: 2
  twins, 3 alts` on a server that reports it (RustyGet): a twin is a
  byte-identical copy the server can borrow missing articles from, an alt is
  a different upload kept as a fallback. The notification reads `6 of 8 copies
  ready - health 100%` when some of the copies found could not be used.
- **Stages after the download show their progress and running time.** The
  dialog rested at 100% with one label through unpacking, moving and
  NZBGet's scripts. It now reads `repairing 43%` with `25s so far - about 33s
  left` under it, or `moving into place` with `51s so far`, and the bar
  follows the stage when NZBGet reports its progress.
- **The dialog shows what is arriving while it downloads the NZBs.** Under
  `Downloading NZBs 5 of 8` it lists the indexers that have delivered so far
  and anything refused or found to be a duplicate.
- **The dialog names the copy being downloaded and what was missing.** The
  first line adds the indexer that supplied the copy and its age: `Copy 1 of 6
  (abNZB, 4 days) - downloading 43%`. A new line reports articles no server
  had and what the server got back for them: `155 articles missing - 155
  recovered from backups`, or the megabytes rebuilt by stream repair
  (RustyGet). The dialog keeps to four lines; a failed copy and missing
  articles come before the backups and not-sent lines.
- **Normalized release names in the picker.** Every row is shown in one
  format, built from what the release name says:
  `Dune Part Two (2024) [Remux-2160p][HYBRID][DV HDR10+][TrueHD Atmos 7.1][HEVC]-CiNEPHiLES`,
  or `Six Feet Under (2001) - S02E01 [AMZN][WEB-DL-1080p][DD+ 5.1][H264]-FLUX` for
  an episode. Raw Usenet subjects (`[1/3] - "Name.mkv" yEnc 4400443301`) no
  longer appear as listed. Cuts, variants, parts and second audio tracks keep
  their place in the name: `{Unrated}`, `[3D]`, `[DUBBED]`, `[HC]`,
  `S01 Part 2`, `[TrueHD Atmos 7.1 + DD 5.1]`. In List compacted, the side panel
  shows the name as the indexer listed it in grey under the normalized one.
- **HYBRID is a parsed attribute** with its own cyan slot on each picker row.
  It is part of the same-release rule, so a hybrid and its plain twin are
  never grouped or used as each other's backup. A `Hybrid` in the title
  (*Hybrid (2007)*) is not the tag.
- **CiNEPHiLES and FraMeSToR are pinned.** Under Relevance, a CiNEPHiLES
  release ranks first in its resolution and a FraMeSToR release second,
  ahead of HDR, REMUX and the preferred group tiers.
- **The NZBGet download dialog says which copy it is on and what failed.**
  Line one is the copy and its stage, for example `Copy 2 of 12 - downloading
  43%`, with `checking the files`, `repairing`, `unpacking` and `moving into
  place` in place of one `Post-processing...` label. Line two is the size, the
  speed over the last half minute and the time left: `4.5 of 10.4 GB - 62 MB/s
  - about 1m 35s left`. Once a copy fails, a third line keeps the reason on
  screen, such as `Copy 1 failed: too many missing articles`.

### Changed

- **A repeat open of a cached search skips the whole parsing pass.** The
  cache entry records that its details came from one whole pass and what was
  known then of its releases' NFOs and MediaInfo; while that still holds, the
  rows read back are used as they are. The picker also shows the copy count
  the ranking used, counted once per release.
- **A copy whose NZB could not be downloaded is named in the download
  dialog.** The `Not sent` line says which indexer failed and how, for
  example `NZBgeek failed 1 (HTTP 502)`, `(timed out)`, `(no connection)` or
  `(not an NZB)`, where it used to say `1 could not be downloaded`. The log
  line for a dropped copy names the indexer and the error too.
- **A backup that is another post under the release's name is not sent.**
  Its files are not the pick's, it is 1.35 times off the pick's size, and its
  listed size is off the release's usual size while the pick's is not: a
  broken post, a mislabelled episode, or one payload posted under several
  names. The dialog counts it as `1 post that is not this release`.
- **A first search of names seen before opens much faster.** Parsed release
  names are kept in `parsed_names.json` in the add-on's profile folder, up to
  8,000 names (about 5 MB), the least recently used dropped first, and thrown
  away when the add-on is updated. A search after its cache entry expired, or
  a search of the next episode, parses only names it has not seen: on 23 real
  searches, first opens went from 23.3 s to 9.5 s in total on the development
  machine.
- **A cached open lists exactly what the first open listed.** A group read
  from the list's other names now reaches every spelling of the name in the
  same pass, so reading a search back from the cache no longer finds a
  group or two the first open missed.
- **A list is grouped once per open.** Grouping the same rows again (for the
  picker rows and the NZBGet backups) reuses the grouping made for the
  ranking: cached opens about 10% faster.

- **A row's tags share one label.** `HYBRID` (or `UPSCALE`), `REPACK` and the
  new `NFO` and `MEDIAINFO` tags follow each other under the name, two spaces
  apart, in both picker views. Each had a column of its own before, and the
  row has no room for two more.

- **A cached picker open takes about half the time.** Which listings are the
  same release was worked out by three pieces of code, each with its own
  shortcut, and the metadata pass ran up to four times per open. A result
  list is now grouped once, and the copy counts, the odd-size check, the
  picker rows and the NZBGet backups all read that grouping; the metadata
  pass runs once per list and again only when a row is new or an NFO told
  something since. One name reposted hundreds of times at one size no longer
  slows a search: its uploads are counted without comparing every pair. On
  23 real searches, cached opens went from 2,964 ms to 1,471 ms in total on
  the development machine, and the slowest from 454 ms to 90 ms.
- **Every listing of a release is ranked by one copy count**, the count its
  picker row shows. Two spellings of one name could be ranked with 25 and 26
  copies, and a name with no year could count the copies of two shows. A
  name that fits two releases now goes with the one more indexers list, and
  the picker rows no longer depend on the order the results arrived in.
- **An oddly sized copy is measured against the rows the picker lists with
  it**, where the size check kept a looser grouping of its own.

- **The download dialog says how far an unpack is and how long is left.**
  NZBGet reports no percent for an unpack, so the dialog showed only
  `unpacking` and the time so far, for ten minutes on a 77 GB remux. It now
  names the archive volume being extracted and how many there are
  (`unpacking - part 13 of 45`) and estimates the time left from the pace
  of the last volumes (`8m 19s so far - about 9m left`).

- **The picker counts separate uploads, not listings.** A release listed 11
  times by 9 indexers showed `11 copies` and then sent 6 NZBs, because
  several indexers list the same upload. The row now shows the uploads the
  listings come down to before download (`8 copies`), relevance ranks tied
  releases by that count, and the side panel gives both: `8 copies (11
  listings on 9 indexers)`. A release that is one upload on several
  indexers reads `1 copy`.

- **The download dialog names every indexer.** The line of indexers stopped
  at 64 characters with `+2 more`, a limit made for Kodi's narrow progress
  dialog. The add-on's own dialog wraps its text, so it lists them all.
- **"Same upload" is decided from the real post time, the poster and the
  password flag.** Indexers send more than a title and a size with each
  result, and NZBHydra2 passes all of it through; the add-on kept six fields
  and dropped the rest. It now keeps when the release was posted
  (`usenetdate`), who posted it, its newsgroup, its password flag, and its
  file and grab counts. Two listings are one upload when their sizes are
  equal and their real post times are within two minutes, so one upload that
  two indexers added hours apart is fetched once, and two uploads added in
  the same minute are no longer taken for one. Listings with different
  posters, or one passworded and one not, are different uploads. An indexer
  that sends no post time is compared by its result date, as before.
- **A WEB-DL whose name leaves Atmos out takes it from a labelled copy of
  the same stream.** Groups name one stream differently: `DD+5.1.Atmos` from
  one, `DDP5.1` from another, for the same Amazon download, and the second
  ranked a whole audio tier lower. A WEB-DL tagged Dolby Digital Plus without
  Atmos now shows and ranks as Atmos when another result of the search is the
  same movie or episode from the same service, at the same resolution, video
  codec and channel count, in the same audio language, and is tagged with
  Atmos. WEBRips and disc releases are left alone, and a HYBRID release
  neither gives nor takes.
- **The download's size and percent leave out the parity on hold.** A clean
  89 GB download ended at `85.3 of 89 GB`, 95%, because the 3.7 GB of par2
  volumes NZBGet never needed were counted in. It now ends at `85.3 of 85.3
  GB`, 100%, as on NZBGet's own page.
- **Reopening a cached search is two to three times faster.** A repeat open
  read the search from the cache and then parsed every release name again,
  which was most of the wait on a CoreELEC box: about 1.2 seconds of a
  2-second open for 475 results. The cache now keeps each name's parsed
  details beside the results, once per name, and a repeat open reads them
  back. The list is also sorted once instead of twice when no result is
  filtered out. With the box's own Python, the parse and sort work of that
  open fell from 1.1 seconds to 0.5; in Kodi on a test machine a cached
  588-result open went from 0.35 seconds to 0.11. 132 real cached searches
  (82,933 results) give the identical list either way. Stored details are
  reused only by the build that wrote them: after an add-on update each
  cached search is parsed once more and stored again. An entry is about 40%
  larger, so the cache limit is 70 MB instead of 50.
- **Audio is ranked before the preferred-group tier** under Relevance. A
  release with Dolby Digital Plus and Atmos from a group in no tier now ranks
  above plain Dolby Digital Plus from a preferred group; before, the group
  was compared first, so `DDP5.1` from NTb led `DD+5.1.Atmos` from playWEB.
  The preferred tiers still order releases whose audio is in the same tier.
  Resolution, CiNEPHiLES and FraMeSToR, HDR and REMUX are still compared
  before audio.
- **Collecting a large release's NZBs is about four times faster.** To tell
  whether two copies are the same upload, the add-on reads every article ID in
  each NZB: 130,000 of them in a 12 MB NZB for a remux. On a CoreELEC box that
  took 1.5 seconds per NZB, and 4.2 seconds each with four being read at once,
  since that work cannot run in parallel; one play's seven copies took 37
  seconds. A plainly written NZB is now read in one pass over its bytes, in
  about half a second, with the same result, and NZBs are read one at a time
  while their downloads still overlap. Anything unusual in an NZB is still
  read by the XML parser.
- **The picker's side panel lists every indexer once.** In List compacted,
  the panel showed one line per copy, so an indexer that listed a release
  three times took three lines and the rest were cut off as `+5 more`. It now
  shows one line per indexer with a count, such as `NZB Finder x3`, so every
  indexer carrying the release is visible. Each line shows the size and age of
  that indexer's best copy, or a range when its copies differ (`39-42 GB`,
  `20d-2mo`), and the indexer holding the copy Enter plays is highlighted. A
  long indexer name is shortened so the rows stay aligned.
- **NZBGet downloads start sooner and use half the indexer grabs.** After
  collecting the backup NZBs, the add-on ran a second "same-content" search
  that downloaded every candidate NZB again, and NZBGet was only sent the
  copies once that finished: a median 20 seconds on a real box, on nearly
  every play. That search no longer runs on the NZBGet backend. Everything it
  found had to pass the same-release rule, and every result that passes is
  already a backup, so across 652 picks from 132 real searches the only rows
  it could have added were the oddly sized copies that rule leaves out on
  purpose. NZBHydra2's retained duplicate uploads are still used. The nzbdav
  and InfiniDysk backends are unchanged.
- **An indexer that refuses an NZB is skipped for the rest of that play.**
  When the add-on collects backup NZBs for NZBGet and an indexer answers 401,
  403 or 429 (a bad key, a used-up download allowance, a rate limit), its other
  listings in that play are no longer requested. Each one cost a request that
  was refused too. The release you picked is always tried. Other failures (a
  missing NZB, a server error, a timeout) do not skip the indexer.
- **The debug log names the indexer for every backup NZB fetch**: `ok`,
  `failed` with the reason, `no usable NZB in the reply`, or `skipped`. Before,
  a failed fetch was logged without saying which indexer it came from.
- **A release listed only once ranks last in its resolution** under
  Relevance, below every release with two or more NZBs and above releases with
  no group. A single NZB from one indexer is often a stray or mislabelled
  post, and it led its resolution whenever its name carried a better HDR,
  REMUX or audio tag than the well-listed releases. CiNEPHiLES and FraMeSToR
  stay pinned first whatever their count.
- **Audio ranks in three tiers** under Relevance: lossless (TrueHD with or
  without Atmos, DTS-HD MA with or without DTS:X, FLAC, PCM, ALAC), then
  Dolby Digital Plus with Atmos and lossy DTS:X, then everything else:
  Dolby Digital Plus, Dolby Digital, DTS, DTS-HD HR, AAC, Opus, MP3, and a
  name that tags no audio. FLAC ranks beside TrueHD Atmos. A name that
  leaves the audio out usually carries the same Dolby Digital or DTS track a
  neighbour names, so naming that track no longer wins a rank: those
  releases tie on audio, and the preferred-group tier, NZB copies and size
  decide.
- **The picker's audio column shows the main track**, such as
  `TrueHD Atmos 7.1` or `DD+ 5.1`. Its HDR column reads `DV HDR10+`, and its
  codec column `HEVC`, `x265` or `H265` as the name spells it. The List
  compacted columns were resized so these fit without being cut off.

### Fixed

- **The picker's list always takes the keyboard focus.** Kodi shows the list
  of the active view one frame after the picker opens. A short result list
  was ready before that frame, the list refused the focus while still hidden,
  and no key reached it: neither the arrows nor Enter. The picker now asks
  for the focus until the list has it.

- **A release tagged `HDR10x265` no longer disappears from a film search.**
  A tag run into the codec (`HDR10x265`, `HDR10H.265`, `DV.HDRH.265`,
  `AtmosH.264`) lost its separator on the way from the indexer. The tag and
  the codec were not read, and `HDR10x265` parsed as season 10, episode 265,
  so a film search dropped the row as a TV episode. The separator is put back
  before the name is parsed; a glued `HDR10` is HDR10+, as is `HDR10..x265`.
- **`ATV` is Apple TV+.** A release named with `ATV` and one named with
  `ATVP` are the same service, and now the same release.
- **A one-word episode title is not a release group** in a library manager's
  file name (`Show - S08E08 - Grizzly[WEBDL-1080p.AAC.h264.FLUX]` is FLUX).

- **An episode opened from a skin's own TMDBHelper gets the right season and
  episode.** The Bingie skin opens titles through its own copy of TMDBHelper,
  TMDb Bingie Helper, which keeps its own players folder and its own default
  player. **Install TMDBHelper Player** wrote the player file into TMDBHelper
  only, and **Install Player Other** did not list the copy because its
  players folder did not exist yet. The copy then had no player for this
  add-on, and a player generated there from a template sends only the title
  as a movie search, so the picker listed every season and episode of the
  show. **Install TMDBHelper Player** now also installs into TMDb Bingie
  Helper when it is installed, creating the folder, and turns on its
  `only_resolve_strm` setting as it does for TMDBHelper. In each of the two it
  makes this add-on the default player for movies and for episodes where no
  default is chosen or the default is that generated player; any other
  default you chose stays. Once the player is installed in one of the two,
  the add-on copies the file to the other the next time Kodi starts or the
  add-on is opened (the file only, no setting; never from a helper that is
  no longer installed), and it keeps both copies on the current player
  schema. The older player format that copy is built on sends the text
  `None` for an id, year, air date or episode title it has no value for;
  that is now read as empty, like TMDBHelper's `_`.

- **A TMDBHelper update no longer stops plays before the picker opens.**
  Picking a daily show's newest episode ended in a TMDBHelper error and the
  picker never appeared; `kodi.log` had `no such table: external_ids`.
  TMDBHelper looks an item's IMDb and TVDB ids up in that table of its own
  `ItemQueries.db` before it calls any player. Its database upgrade creates
  the table on a connection it never commits, and a `DELETE` among the
  upgrade's changes opens a transaction, so the new table is rolled back on
  every start. Items whose ids TMDBHelper had already cached still played.
  The add-on's service now checks TMDBHelper's query database when Kodi
  starts and every ten minutes after (an update installed while Kodi runs
  breaks it without a restart), and creates the table when it is missing. It
  reads the columns from the installed TMDBHelper's own source, so the table
  is the one that version would have made, with its index, and it changes
  nothing else: no rows, no other table, not the stored version. A TMDBHelper from before the
  table existed, a database TMDBHelper has not initialised yet, and a
  declaration the add-on does not understand are all left alone.
- **A download whose files were deleted is no longer marked DL, and can be
  downloaded again.** The picker's **DL** tag came from NZBGet's history
  alone, and history outlives the files: after a cleanup job or a manual
  tidy-up removed a finished download, its release still showed **DL**, and
  picking it ended in "This isn't in the completed folder". The picker now
  looks in the completed folder before it tags a release, and leaves the tag
  off when the download's folder is gone or holds no video. The look is one
  short NZBGet call plus a few file checks, made only when a result matches
  history, and it gives up after two seconds, so a share that stops answering
  cannot hold the picker. When a release tagged **DL** turns out to have lost
  its files by the time you play it, a dialog says so and offers
  **Download again** or **Cancel** (the folder is named in `kodi.log`);
  nothing is downloaded without a yes. A
  release that was never tagged simply downloads. Only proof counts: an
  unmounted share, an empty mount point or an unreadable folder keeps the tag
  and the remount dialog, as before.
- **The picker no longer stays blank for a search with hundreds of
  releases.** Each row of the list sets about two dozen display values, and
  every one waited for Kodi's graphics lock, so the list took 25 to 60
  seconds to appear for a film with 474 releases (2,182 results) on a
  CoreELEC box. The rows are now built off-screen; the same list takes 0.2
  seconds there.
- **The "copies ready" notification is no longer cut off.** After NZBGet
  accepted the copies, the notification read `...the primary copy (10` with an
  odd character in place of the bracket when the health was 100%: the sentence
  was too long for the notification, and its brackets are replaced with
  look-alike characters most skin fonts cannot draw. It now reads
  `12 copies ready - health 100%`.
- **One release is one picker row, however its name is spelled.** Names that
  are equal once case and punctuation are removed now share one parse, taken
  from the spelling that reads with the most detail. Before, `English-HONE`
  and `English.HONE`, `DD+7.1` and `DD_7.1`, `HDR10+` and `HDR10_`,
  `Dune.Part.Two` and `Dune_Part_Two`, `br.remux` and `br remux`, and an anime
  name with and without dots were each listed as two releases, and one of the
  pair often ranked lower for a missing group or audio tag.
- **A listing that ends in `;` keeps its group** (`-FraMeSToR;` read as a group
  of its own), and `HDR10_` before another separator is read as HDR10+.
- **Different titles from one group are never one release.** The same-release
  rule compared titles loosely, so `The.Sopranos.S02E01` and
  `The.Office.US.S02E01` from one group (or `House` and
  `House.of.the.Dragon`) were grouped, and one could be sent to NZBGet as a
  backup of the other. Parsed titles must now be equal; a dropped apostrophe
  still matches.
- **An oddly sized copy no longer leads its release.** Among three or more
  copies of a release, one more than 1.35 times larger or smaller than the
  median size (a 91 GB listing of a 10 GB episode, a 60 MB broken post) is
  listed below the normally sized copies under Relevance. It was the largest
  copy, so it sorted first and was the one the picker played. It is also never
  sent as a NZBGet backup of a normal copy.
- **A re-release marked `v2` is not a copy of the first file** (`S01E05 v2`,
  `- 05v2`), the same as PROPER and REPACK. The normalized name shows `[v2]`.
- **One group's releases from different streaming services stay apart.** The
  service named before the WEB tag (`AMZN`, `NF`, `MAX`, `ATVP`, `DSNP`,
  `PMTP` and others) is part of the same-release rule and shows in the
  normalized name as `[AMZN]`. Before, a group's AMZN and MAX copies of one
  episode were one release and could back each other up.
- **An `iNTERNAL` release and a smaller `m1080p` encode are their own
  releases**, shown as `[INTERNAL]` and `[MINI]`.
- **`Remux` and `BluRay.Remux` from one group are one release.**
- **A complete-series pack says so in its normalized name** (`Show - Complete`).
- **An episode search drops another show matched outside its title.** An
  indexer that matches text returned any post with the searched words in it:
  `Sweet.Magnolias.S03E05.On.This.Foundation` for *Foundation*, or a release
  group named like the show. Such rows are removed; a foreign-language title
  of the right show is kept, and nothing is removed if that would take more
  than half of the results.
- **A longer title, or another country's remake, ranks below the requested
  show.** `The.Office.PL` and `The.Office.Movers` no longer count as *The
  Office*, and `Narcos.Mexico` no longer counts as *Narcos*.
- **A movie search drops a show's episodes** (`The.Simpsons.S34E12` for a
  documentary), except specials.
- **A second audio track's channels are part of the release**, so
  `TrueHD.7.1.Atmos.DD5.1` and `...DD2.0` are two releases, and copies listed
  as `Remux` and `BluRay.Remux` count as one release's copies.
- **More release groups are read**, checked against the names of 48,000
  downloaded NZBs: a group before a poster tag written after the extension
  (`-CiNEPHiLES.mkv-WtF`), a group of several words (`[Ben The Men]`,
  `-BEN.THE.MEN`), a group ending a bracketed tag block
  (`[2160p.WEB-DL...English-HONE]`), and a group that follows a tag with no
  hyphen (`... EAC3 TSRG`, `...h264.NTb`). A group compares equal however its
  words are joined.
- **An anime episode number is read in a dotted name**
  (`[Group].Show.Name-07.[1080p]`).
- **A movie search drops films dated for another year.** *Avatar* (2009)
  listed *Avatar: Fire and Ash* (2025) first. A result dated more than a year
  from the requested year is removed, unless that year also appears in its
  name; a result with no year stays.
- **An episode search lists the requested episode only.** The add-on trusted
  each indexer to honour the season and episode it was asked for, but an
  indexer that searches raw post subjects matches the show name alone and
  returned every episode it had. Results whose name clearly gives a different
  season or episode are now removed before filtering, so they appear in
  neither picker view. So are results that are not an episode at all, such as
  a soundtrack or disc image that only shares the show's name. What stays is
  the episode itself, a multi-episode file that includes it, a pack for the
  season or the whole series, a daily show named by its air date, and a video
  release whose name carries no readable episode number.
- **A daily-show search lists the requested night only.** Releases named by
  air date have no season or episode, so every night the indexer returned was
  listed. The TMDBHelper player now passes the episode's air date
  (`premiered={premiered}`, player schema 11) and releases dated another day
  are removed. With no exact match, releases one day either side stay; with
  none of those, every dated release stays. An installed player file is
  upgraded automatically.
- **Dolby Digital Plus is recognized in more spellings.** `DD_5.1`, and
  `DD 5.1` in a dotted name, are read as `DD+5.1` (the plus sign was replaced
  on the way from the indexer). `DDPA5.1` and `DD+A` are Dolby Digital Plus
  with Atmos, and `DD` beside `Atmos` with no TrueHD is Dolby Digital Plus,
  because Atmos is never carried on plain Dolby Digital.
- **Channel counts are read after any audio tag**, so `FLAC.1.0` and
  `Opus.5.1` keep their channels, and a release naming several tracks
  (`TrueHD.7.1.Atmos.DD5.1`) gets the main track's count, not the first one
  in the name.
- **A WtFnZb subject with a poster prefix is read as the release inside
  it** (`[N3wZ] \id\::[PRiVATE]-[WtFnZb]-[Name]-[1/2]`); the prefix used to
  end up in the title and split the release from its other copies.
- **Two nights of a daily show are no longer one release.** A name dated
  instead of numbered (`The.Daily.Show.2026.11.12`) has no season or episode,
  so the same-release rule now compares the air date. Before, another
  night's episode from the same group could be grouped as a copy and sent to
  NZBGet as a duplicate backup. The picker shows the date as the episode.
- **A group at the end of a parenthesized tag block is read**, as in
  `Movie (2023) (2160p BluRay x265 HEVC 10bit HDR AAC 7.1 Tigole)`.

## [2.0.0-rc.1][] — 2026-11-09

> First release candidate for 2.0.0. The picker now shows each release once,
> with a panel listing the indexers that carry it, and one "same release" rule
> drives the picker, the new NZB-copies tiebreak and NZBGet duplicate backups.
> NZBGet playback failures explain themselves in a dialog that can remount a
> dropped share, and Next-Up plays the right next episode across seasons.
>
> **Before you upgrade,** read the upgrade notes: the picker layout and some
> settings moved.

### Upgrade notes

- The picker opens in **List compacted**. To keep one row per indexer copy,
  set **Sorting › Results view** to **List**.
- Fallback Streams, Proxy, Pass-through validation, Submit timeout, Clear
  queue on submit and Stream Resilience moved from **Advanced** to
  **Playback backend**. Saved values carry over.
- NZBGet users who had **Enable fallback streams** off get **Maximum
  duplicate backups** set to `0` once, so their behavior doesn't change.
- **Other / Unknown HDR** no longer has an effect; untagged releases are SDR
  and follow the **SDR** option.

### Added

- **List compacted picker view (new default).** The release picker now shows
  each release once, however many indexers carry it. A panel on the right
  lists the focused release's copies with indexer, size and age; a green
  **DL** on the row means any copy is already downloaded. Copies are grouped
  with the same rule the NZB-copies tiebreak and NZBGet backups use. Enter
  plays the copy that's already downloaded if there is one, otherwise the
  top-ranked copy. Switch back to one row per copy with
  **Sorting › Results view › List**.
- **Playback failure dialog (NZBGet backend).** When NZBGet finishes a
  download but Kodi can't find or read the file, a dialog now says why,
  instead of a short toast. The add-on checks the completed folder directly
  on the file system: whether its network share is mounted, whether the
  folder or release folder exists, whether it holds a video, and whether that
  video can be read. The diagnosis is also written to `kodi.log`.
- **Remount share.** When the completed folder sits on a mount point backed
  by a systemd unit (CoreELEC/LibreELEC) or an `/etc/fstab` entry and that
  share isn't mounted, the dialog offers **Remount share**. A successful
  remount looks for the video again and starts playback. A progress dialog
  shows while it runs, and you can cancel it.
- **Kodi's own errors on player failures.** When a stream never starts or
  runs out of retries, the dialog lists the player and file errors Kodi
  logged for that play, plus the same file and mount check for local files.
  It runs off the service loop so playback monitoring never waits on it.

### Changed

- **One rule for "same release", in the picker and for NZBGet backups.** Two
  NZBs are the same release when they are the same content and every parsed
  field is equal: resolution, HDR, audio, channels, codec, quality, edition,
  PROPER/REPACK, the 3D, dubbed, hardcoded-subtitle and cut tags, and the
  release group. Language and soft-subtitle tags no longer split a release,
  while a different codec or source now does. A result with no release group
  is never grouped (a literal `NOGRP` or `P2P` counts as a group), and the
  WEB-DL same-size exception for different groups is gone. Fallback-loader
  backups use the same rule.
- **SDR is the absence of HDR.** The HDR types are Dolby Vision, HDR10,
  HDR10+ (`HDR+`, `HDRP`, `HDRPlus`, `HDR10P`) and HLG; every other release is
  SDR, so an explicit `SDR` tag no longer ranks above an untagged release.
  **Other / Unknown HDR** no longer has an effect; the **SDR** option decides.
- **Releases with no group rank last in their resolution** under Relevance.
- A completed NZBGet match whose share is down no longer gets re-submitted
  (NZBGet would only reject the duplicate). It fails with the dialog above.
- **Backend-specific playback options moved to Playback backend.** Only
  nzbdav / InfiniDysk playback goes through the add-on's stream proxy, so the
  Fallback Streams, Proxy, and Pass-through validation options, plus Submit
  timeout and Clear queue on submit, now appear under **Playback backend**
  when nzbdav is selected. Stream Resilience moved there too and shows for
  nzbdav and NZBGet, the two backends the reconnect monitor watches.
  **Advanced** keeps polling and the search cache. Saved values carry over.
- **Enable fallback streams no longer turns off NZBGet duplicate backups.**
  It's the nzbdav standby-stream switch only. NZBGet backups follow
  **Maximum duplicate backups** alone (`0` sends none). If you used NZBGet
  with Enable fallback streams off, a one-time migration sets Maximum
  duplicate backups to `0`, so nothing changes for you.
- The force-remux size setting (`force_remux_threshold_mb`) is now labeled
  **Remux size threshold (MB, 0=off)**. Your saved value is unchanged.
- **Relevance ranks releases with more NZB copies first.** Among results that
  tie on resolution, HDR, REMUX, group tier, and audio, the group's release
  with more NZBs in the results now sorts first, so a pick has more backups if
  one NZB fails. Size breaks the ties that remain. Copies are counted among
  those tied results with the same rule NZBGet duplicate backups use, so a
  release with no group counts only itself.

### Fixed

- **Release groups are read correctly in more names.** The group is now found
  when a tag follows it (`-HONE.REMASTERED`, `-GRP.PROPER`, `-GRP[rarbg]`), in
  the parenthesized style (`(... English - HONE) [REMASTERED]`), behind an
  indexer suffix (`-GRP-Obfuscated`, `-GRP-postbot`), and inside a yEnc
  subject (`[1/3] - "Name-GRP.mkv" yEnc`, which used to read as group `1/3`).
  A raw Usenet subject from a raw-search indexer (`[1/3] - "Name.mkv" yEnc`,
  `[PRiVATE]-[WtFnZb]-[Name]-[1/7] - "" yEnc`, split-archive and par2 file
  names) is now parsed as the release name inside it, so its title, episode,
  resolution, HDR, audio and group match the named listings. NZBs of one
  release under these names now group together as NZBGet duplicate backups,
  and the release-group filter and preferred-group ranking see the right
  group.

- **Kodi crash on repeated plays.** The add-on's crash logger was switched on
  again every time it ran, which could segfault Kodi after a few plays. It's now
  switched on once per Kodi session.

- **Next episode after one ends.** The add-on remembers the last episode you
  picked for each show during a Kodi session. When TMDBHelper fires a Next-Up
  play without a season or episode, or wrongly fires the season premiere right
  after you watched a later episode to the end, the add-on searches for the
  next episode instead and shows a notification naming it.
- **Season rollover.** After a season finale the next episode is episode 1 of
  the following season (S02E10 becomes S03E01 when season 2 has 10 episodes).
  Episode counts come from TMDB when a TMDB API key is set, otherwise from
  TVmaze, which needs no key. If neither answers, the add-on falls back to the
  next episode number in the same season.
- New setting: **Correct season-premiere misfires after an episode ends**
  (on by default).
- **Kodi crash about two minutes into playback.** Background threads read
  settings through Kodi's add-on API at the same time, which could crash Kodi.
  They now read `settings.xml` from disk.
- **NZB submission to newer nzbdav builds.** These builds refuse to fetch an NZB
  from a private address, which includes a local NZBHydra2. The add-on now
  downloads the NZB and uploads it, and asks nzbdav to fetch it only if that
  download or upload isn't possible.
- **Wrong show on episode searches.** Releases of another show whose episode
  title matches your search no longer rank first, so auto-select no longer plays
  them.
- **Same-file fallbacks.** Fallback matching now reads dotted lowercase codec
  names and accepts WEB-DL copies of one file posted by different groups. It also
  reuses a backup that nzbdav already imported when it refuses a new submit.
- **Stuck on Queued during a backend outage.** If job status, history, and WebDAV
  all stay unavailable for 60 seconds, the add-on stops waiting and shows a
  connection error. The job on the server keeps running.
- **Credentials in logs.** Newznab keys embedded in non-standard `getnzb` URL
  paths are now redacted.
- **Cluster-first MKV probing.** Dolby Vision probing again handles MKV files
  that store Cluster before Tracks.

### Documentation

- The NZBGet backend page now shows how to keep an NFS share working after a
  slow network at boot, using a systemd automount unit.
- The CoreELEC tuning page now covers moving Kodi's database to an SSD, TRIM over
  USB, and testing a drive first. The suggested ephemeral port range starts at
  10240 to stay clear of service ports.

## [2.0.0-beta.3][] — 2026-10-11

> Third beta on the road to 2.0.0. The add-on is now **NeNeTeePee-Stream-Kodi**,
> with a new **StreamNZB** backend and one **Playback backend** settings section.
> NZBGet gets duplicate backups for every same-release NZB, sent in one request.
> Media filters and release ranking are much broader, and TMDbHelper scrobbling
> works again on every backend.
>
> **Before you upgrade,** read the upgrade notes: the display name, several
> settings, and the TMDBHelper player file changed.

### Upgrade notes

- **New name.** Kodi shows **NeNeTeePee-Stream-Kodi**. The add-on ID is still
  `plugin.video.nzbdav`, so updates, settings, and history carry over. Log lines
  now start with `NeNeTeePee-Stream-Kodi:` instead of `NZB-DAV:`. (#510)
- **Settings moved.** Backend choice and every backend's connection fields live
  in one **Playback backend** section; the separate Connection and NZBGet tabs
  are gone. NZBHydra2, Prowlarr, and TMDB are now under **Indexers**, and
  languages have their own **Languages** category. Values are kept, and an
  earlier "use NZBGet" choice is migrated once to the new backend selector.
  (#507)
- **TMDBHelper player file** updates itself to schema 10 on the next service
  start or add-on run. The old file is backed up first, and a custom name,
  priority, and other fields are preserved. Running **Install TMDBHelper
  Player** again isn't needed. (#515)
- **Search cache duration is now in minutes.** The setting is **Cache duration
  (minutes, 0=off)** (`cache_ttl_minutes`, default 30, maximum 1440). The old
  seconds-based `cache_ttl` value isn't carried over. (#520)
- **Preferred groups** become three editable tiers. The old single list and its
  **Configure Preferred Groups** button are removed, and a list you set there
  isn't carried over. (#502)
- **NZBGet duplicate backups** go to NZBGet in one `appendfleet` request. An
  NZBGet server without that method falls back automatically to one-by-one
  submissions. (#518, #519)

### Added

- **StreamNZB playback backend.** Choose StreamNZB under **Playback backend**,
  set its server URL and stream token, and pick a release from the full NZB
  picker with your local filters and sorting. StreamNZB handles indexer search,
  NZB handling, and server-side failover, and hands Kodi its playback URL.
  Kodi reconnect recovery for StreamNZB isn't verified yet. (#507, #508)
- **Duplicate backups for every same-release NZB on NZBGet.** The new **Maximum
  duplicate backups** setting (`nzbget_max_backups`, default `-1` for all, `0`
  for none) sends each same-release NZB as a Smart Duplicates backup. Listings
  of the same Usenet posting (same size within 120 seconds, or more than 1%
  shared articles) are sent once. NZBGet checks the copies, starts the
  healthiest, and keeps the rest for failover. A replay within 24 hours reuses
  the backups NZBGet still holds, and **Maximum standby fallback streams** no
  longer applies to NZBGet. (#514, #518, #519)
- **Complete media filters.** Each filter group covers far more options:
  resolutions from 240p to 4320p, HDR, HDR10+, Dolby Vision, HLG, and SDR, 18
  audio formats, 14 video codecs, and 48 languages. Every group has an **Other /
  Unknown** switch, on by default, so releases the parser can't classify aren't
  silently dropped. (#502)
- **Release ranking and preferred-group tiers.** Relevance ranks by resolution,
  then HDR, then Hybrid REMUX or REMUX, then three editable **Preferred groups:
  Tier 1/2/3** lists seeded from the TRaSH remux tiers. (#502)
- **Show filtered-out results in the picker.** Press **C** (the context-menu
  key) to switch between filtered and all results. Hidden rows carry a
  **FILTERED:** chip naming the first filter that rejected them, and a search
  where nothing passes now opens the picker on the full list. (#449, #502)
- **Movie IMDb lookup.** With a TMDB API key set, movie searches resolve the
  IMDb ID from the TMDB ID for more accurate indexer results. (#502)
- **EBML-aware gap concealment for MKV and WebM.** When Usenet data is missing
  and the proxy can confirm safe element boundaries, it fills the gap with
  correctly sized EBML `Void` elements instead of zeros, so the demuxer skips
  the gap and keeps playing. Otherwise it falls back to zero fill. Byte offsets
  and response length are unchanged. (#506)
- **`/resolve-v2` source manifests.** External callers can pass a JSON manifest
  listing a release's primary and alternate sources. The primary plays through
  the normal resolver; on NZBGet the others become duplicate backups. (#504)

### Changed

- **The search cache now covers TMDBHelper plays.** Replaying a title within
  the cache window reuses the earlier search instead of querying the indexers
  again. Entries are keyed by the providers, indexers, and result limit that
  produced them, and only complete searches are cached. (#520)
- **NZBGet completed folder can be a local or mounted path.** **SMB Completed
  Folder** is now **Completed Folder (SMB or Local Path)**, and season-pack
  reuse accepts local paths too. (#463)
- **Selecting an NZB no longer runs a second NZBHydra2 search.** Backup
  discovery reuses the initial search response, so backups are limited to
  uploads that response returned. (#517)

### Fixed

- **TMDbHelper scrobbling and monitoring.** TMDbHelper's RunScript path skipped
  its usual player-info update, so final playback items lacked canonical IDs
  and Trakt scrobbling could be skipped. The add-on now sets the video info and
  TMDbHelper player info right before playback on every backend, including
  completed-download reuse, direct play, resume, and reconnect. (#515)
- **NZBHydra2 duplicate-uploads lookup.** Hydra refused internal API requests
  without its XSRF token (HTTP 403), so backup searches never saw Hydra's
  hidden duplicate uploads. The add-on now retries once with the token Hydra
  returns. (#516)
- **Zero fill gets past dead spans of 4 to 16 MB.** Missing data moves straight
  to the next probe size instead of spending the recovery budget on retries.
  Recovery from an 8 MB dead span dropped from a closed stream after about 45
  seconds to under 1 second in live testing. (#506)
- **The read-ahead buffer prefetches on real Kodi.** It had stopped on its
  first pass. (#506)
- **Blu-ray `.m2ts` files play.** Raw BD-rip titles such as `00000.m2ts` are
  recognized in NZBGet reuse and WebDAV discovery instead of being downloaded
  again. (#440)

### Documentation

- Settings guides for every tab, with real Kodi screenshots, and refreshed
  backend guides. (#510, #512)
- Documentation re-verified against the code, with a new **Beta channel**
  page, a backend comparison, and an NFS recommendation for the NZBGet
  completed folder. (#505)

## [2.0.0-beta.2][] — 2026-07-18

> Second beta on the road to 2.0.0. The headline is **exact season-pack
> episode reuse**: a completed multi-episode download now plays the episode
> you actually asked for, and later episodes from that same pack reuse the
> finished job instead of downloading again. Also gates SMB playback behind a
> real readability probe (no more silent failures from stale Kodi SMB
> sessions), finishes the XML-safety unification, and polishes the results
> dialog.

### Added

- **Exact season-pack episode reuse.** Completed multi-episode (season-pack)
  downloads now build an exact per-episode inventory of the finished job:
  playing an episode selects the file that actually matches the requested
  season/episode—on both the NZBGet SMB path and the nzbdav WebDAV path—instead
  of falling back to the largest video in the folder. Auxiliary files
  (samples, trailers, featurettes, descriptive extras) are classified and
  excluded so they can never be picked over the real episode. Validated packs
  are recorded by exact backend job id after stream validation, and later
  episode picks from the same pack surface in the picker as a reusable
  already-downloaded pack that plays without re-submitting anything. Episode
  context threads through the resolvers and standby fallback streams, stale
  or failed pack records are pruned, and cached SMB path mappings are
  validated before reuse. (#415)

### Fixed

- **SMB playback is now gated on a readability probe.** A file that lists
  over SMB can still fail to open—it may still be settling after NZBGet's
  move, or Kodi's cached SMB session may return "Permission denied" while
  fresh sessions read it fine. The resolver now probes the selected file
  through `xbmcvfs` (the exact cached libsmbclient session VideoPlayer
  uses) and keeps retrying within the resolve budget until it actually reads.
  A never-readable file propagates a distinct unreadable state that fails
  closed: it is never recorded into the season-pack catalog, the
  picker-reuse path won't pointlessly re-submit the already-completed NZB,
  and the failure logs the stuck-session signature and toasts a
  restart-Kodi hint instead of handing the player a doomed URL. Probe log
  lines redact SMB credentials. (#427)
- **XML parsing fully unified through `xml_safety`.** `router.py` and
  `fallback_streams_probe.py` still carried ad-hoc `ElementTree` fallback
  paths with an incomplete XXE patch for when `defusedxml` is absent; both
  now route through the centralized `safe_fromstring` helper. (#416)

### Changed

- **Results dialog: long labels scroll on the focused row.** Filenames and
  the variable-length metadata labels (size, age, indexer, group,
  resolution, HDR, codec, audio, quality, container) auto-scroll into view
  on the focused row instead of truncating; unfocused rows stay static.
  (#416, #432)
- Pre-compiled the episode-inventory path/word-separator regexes so the
  classification loops avoid repeated `re.split()` cache lookups. (#432)
- Code-hygiene sweep from the retired Codacy scanner's actionable findings:
  92 missing docstrings added across runtime modules, plus assorted small
  cleanups (redundant exception tuple, import-alias naming, static-method
  conversions, install-script shellcheck fixes). (#433, #434)

## [2.0.0-beta.1][] — 2026-07-09

> **The big one.** Two months of accumulated work since 1.2.3, released together
> as a beta: a new NZBGet backend with automatic duplicate-fleet failover, a
> ground-up overhaul of stream-proxy/fallback resilience (tiered same-release
> matching, read-ahead prefetch, graceful-starvation recovery), a manual
> Newznab indexer manager, TVDB-aware TV search, `settings.xml` rewritten on
> Kodi's versioned schema so every option and category shows real help text,
> unified XXE protection across every XML parser, a large complexity-reduction
> refactor that split every god-file into cohesive modules, and a full MkDocs
> documentation site. Marked **beta**—this is a lot of surface area at once;
> please report anything that looks off before it promotes to stable.
>
> The addon version was bumped internally to 1.2.4 and 1.2.5 while this work
> was in flight, but neither was tagged or released—this changelog folds
> that unreleased 1.2.4 content in below rather than losing it.

### Added

- **NZBGet backend (submit → wait → play from SMB).** A new global toggle:
  when enabled, the addon submits the selected NZB to an NZBGet instance,
  shows a progress dialog while NZBGet downloads and post-processes, then
  plays the finished file from a configured SMB share. The existing
  nzbdav streaming/fallback/WebDAV path is untouched and used unchanged when
  the toggle is off. Includes a JSON-RPC client (submit/poll/cancel/test), a
  resume-or-restart prompt when replaying a previously downloaded NZB, and a
  pre-cached green `DL` picker tag (reusing the same identity gates—exact
  name, ±15% size, recorded Usenet post-date—as the nzbdav cached-stream
  tag) so already-completed releases are visible before you pick.
- **NZBGet mode: Smart Duplicates for broken downloads.** Picking a release
  now also submits every other same-name result on the picker to NZBGet as a
  duplicate-backup fleet (one shared duplicate key derived from the
  IMDb/TVDB id or a title fallback, your pick scored highest, duplicate mode
  `SCORE`). If the pick turns out unrepairable, NZBGet automatically fails
  over to a backup and the resolver follows that failover live instead of
  reporting a failed playback—including recovering from NZBGet's own
  "already downloaded this" content-fingerprint veto by re-submitting with
  `FORCE` once nothing else in the release can play. Canceling removes the
  whole duplicate set. Backups are submitted in the background (never delay
  playback), bounded by **Maximum standby fallback streams**, and gated by
  **Enable fallback streams**. A one-time notice suggests fixing NZBGet's
  `HealthCheck=Pause` setting if it would block automatic failover. Six
  rounds of hardening closed real races: stale successes ending a failover
  early, single-Hydra-row picks not getting a backup fleet, a just-failed
  download being mistaken for its own replacement, cancel racing an in-flight
  backup submission, and duplicate scores not accounting for wall-clock time
  (so a re-submit of a cleaned-up release now correctly re-downloads instead
  of being dupe-deleted against stale history). (Issue #372, all rounds.)
- **Manual/direct Newznab indexer manager.** A new Indexers settings tab for
  when you don't run Prowlarr or NZBHydra2: add/edit/remove flows, JSON-backed
  persistence, an NZBHydra2-style preset catalog of ~23 known indexers, and a
  caps-aware Newznab search planner that respects each provider's advertised
  capabilities (falling back gracefully when caps aren't cached yet).
- **TVDB-aware TV search.** An optional TMDB API key lets the addon resolve a
  show's TVDB id and search indexers by id instead of title text, for more
  accurate episode results.
- **Read-ahead prefetch.** nzbdav only fetches Usenet articles for byte ranges
  Kodi actively reads, so pausing never used to build a real buffer—a
  momentary bitrate spike after resume could starve the decoder. A background
  per-session read-ahead daemon now pulls ahead of the play head independent
  of Kodi, so pausing actually builds a lead (configurable buffer size,
  default 256 MB, 0 disables it).
- **Graceful-starvation guard and patient forward-stall wait.** A stalled
  backend now explains itself with a toast instead of black-screening
  silently, and an established stream that hits a recoverable backend
  condition holds the connection open (configurable budget, default 120 s,
  0 closes immediately) instead of dropping.
- **Optional nzbdav queue-clear prompt** when starting a new download:
  it probes the queue without ever cancelling the title's own in-flight job.
- **Per-option and per-category help text in the Configure dialog.**
  `settings.xml` migrated from Kodi's legacy flat add-on-settings schema to
  the versioned schema, adding 124 individual per-setting help strings and 8
  per-category help strings—Kodi's legacy schema silently ignores the
  `help=` attribute entirely, so this required rewriting all ~130 settings
  across all 8 categories, not just adding an attribute.
- **Full MkDocs documentation site**, published to GitHub Pages: 22 pages
  covering getting started, features, a complete settings reference (every
  setting, default, and behavior), a technical "how it works" section with
  15 diagrams, and operations/troubleshooting.
- **Extreme functional test harness**—a 3-container Docker Compose rig
  (fault-injecting proxy, seeded NNTP, real Kodi + TMDBHelper) that drives
  actual playback through the add-on end-to-end and correlates injected
  faults against observed player behavior, for validating fallback/recovery
  changes beyond what unit tests can cover.
- `/direct_play` diagnostic plugin route for explicit-URL playback testing:
  it HEAD-validates each upstream, peels embedded `user:pass@` auth into
  headers, and hands Kodi the proxy URL directly. Unblocks repeatable
  byte-precise cutover tests without a live nzbdav backing store.

### Changed

- **Tiered same-release fallback matching and bounded recovery**—a 27-commit
  hardening pass across dropout, black-screen, and cutover handling. Includes
  same-release/different-upload fallback expansion through Hydra's internal
  API (finds real same-content peers instead of giving up on a deduped single
  row), a graceful-starvation guard, and the read-ahead prefetch described earlier.
  Fingerprint sample count raised 20 → 100 (still byte-precise, single-digit
  ms detect-to-swap latency).
- **Job-start stub guard redesigned to be pack-agnostic.** Replaces the old
  title-keyword pack classifier with a recursive folder-total byte comparison
  across the whole completed folder tree, so both single movies and packs get
  real protection against nzbdav serving a placeholder stub before the real
  file lands.
- **Fallback candidates deduped by Usenet post-date** (1-hour window,
  anchor-based) so same-hour reposts collapse to the single highest-ranked
  tier instead of competing as separate candidates.
- **Large god-files decomposed into cohesive sibling modules**:
  `resolver`, `router`, `fallback_streams`, `filter`, `nzbdav_api`, `service`,
  `webdav`, and `stream_proxy` split apart with the same public surface and
  test `@patch` targets still resolving, cutting shipped-library Lizard
  complexity findings from 268 to 0.
- **Ampersand handling unified.** `"&"`, `"and"`, and an omitted conjunction
  are now treated as one content identity across search and fallback
  matching, and `&` is stripped from indexer keyword queries at the query
  builders so it can no longer break the query string.
- **Prowlarr search now parses the native `/api/v1/search` JSON response**
  directly instead of assuming a Newznab-XML shape.
- **Regular expression hot paths pre-compiled** throughout `stream_proxy`, fallback
  parsing, `router_play`, and `http_util`, and several caches added
  (parsed metadata, WebDAV content-length hints, fallback manifests) with
  provider search now fanning out concurrently—cut `just test`'s wall time
  from 7:42 to well under a minute.
- **Results dialog: explicit keyboard/remote navigation (focus traps),
  zebra-striped rows, and improved text contrast** so D-pad/keyboard focus
  can't wander off the list or scrollbar at a boundary.
- **Add-on distribution moved fully to the external
  [Appz4Fun/Appz4Fun-Kodi-Repo](https://github.com/Appz4Fun/Appz4Fun-Kodi-Repo).**
  This repo no longer self-hosts a Kodi add-on repository; its GitHub Pages
  now serves the MkDocs documentation site instead, and the Release workflow
  pings the external repo so it rebuilds within seconds of a new tag instead
  of waiting for its daily schedule.
- Dev/test tooling pinned and run via `uv` for reproducible, hermetic
  installs across contributors and CI.

### Fixed

- **Direct-indexer settings now update live instead of requiring Apply.**
  Toggling "Enable direct Newznab indexers" (or NZBGet's backend toggle)
  previously left its dependent settings stuck hidden until you left the
  category tab and came back, or hit Apply and reopened the dialog. Root
  cause: Kodi's settings dialog only builds GUI controls for a group that has
  at least one visible setting when the category is first opened—if every
  setting in a group is hidden, the whole group gets zero controls built, and
  there's nothing left for the live update to reveal later. Switching those
  dependents from a `visible` to an `enable` dependency fixes it: the row
  always renders (greyed out until enabled) and its enabled state does
  update live regardless of group layout.
- **Startup black-screen on large MKVs.** The proxy now prewarms the nzbdav
  file tail (where Matroska cues live) before handing Kodi the stream, and
  the fallback prewarm burst is deferred so it can no longer starve the
  initial playback read.
- **Live fallback cutover correctness.** Every fallback candidate's outcome is
  now resolved exactly once; the proxy re-enters the retry ladder instead of
  hard-closing on `fallback_exhausted`; a pending candidate is no longer
  toasted as failed when the client disconnects; and the failure toast is
  deferred so it can never stall the cutover.
- **WebDAV sibling selection** now skips hidden subfolders and picks the
  largest video across sibling folders, so playback targets the real feature
  file instead of a sample or extra.
- **SIGSEGV when `addon.getSetting()` runs in a script-mode interpreter.**
  Reading Kodi addon settings from the C++ binding inside a `RunScript` /
  `Player.Open(plugin://...)` invocation (as TMDBHelper's `tmdb_play` flow
  does) could crash Kodi without a Python traceback. The affected settings
  reads across `webdav.py`, `resolver.py`, `stream_proxy.py`, and
  `fallback_streams.py` now parse `settings.xml` from disk instead of
  touching the C++ binding from a background thread.
- **Resolver could hang indefinitely after nzbdav-rs failed an NZB**—it
  remaps the `nzo_id` when moving a job from queue to history, so the old
  history lookup never matched. The poll loop now also looks a job up by
  name, so the resolve closes promptly whether nzbdav-rs finishes the job or
  fails it.
- **A modal failure dialog could block the resolve thread** under
  TMDBHelper's script-mode call (no operator at the keyboard); switched to a
  non-blocking notification.
- Query-timeout overshoot in direct-indexer fan-out; provider search settings
  snapshot failures now handled instead of raised.
- `just make-dev` now works on macOS Bash 3.2; the test harness isolates
  Windows-specific stream-proxy/HLS assumptions.
- **NZBGet mode: script auto-select no longer queries nzbdav.** The RunScript
  auto-select path skipped the new suppression and could stall on a stale
  nzbdav config before handing off to NZBGet.
- **Fingerprint pre-validation skipped 127.0.0.1-class fallback URLs.** The
  origin allow-list is keyed off the configured `nzbdav_url`/`webdav_url`, so
  a test or operator-supplied fallback URL on a different host never ran the
  SHA256 fingerprint sweep; the active session's own primary/fallback origins
  are now accepted too.

### Security

- **Unified XXE (billion-laughs / external-entity) protection.** Every XML
  parser that touches network-supplied data (Hydra, Prowlarr, WebDAV
  PROPFIND, NZB manifests) now routes through one shared
  `xml_safety.safe_fromstring()` helper, replacing several inconsistent
  (and in one case silently ineffective) inline guards that had accumulated
  across the codebase.
- **Secured `subprocess.Popen` execution** around ffmpeg invocations.
- **Cleared 44 outstanding code-scanning alerts**, and scoped CodeQL/Bandit/
  Codacy scanners to shipped library code only (excluding tests and the
  vendored PTT parser), so defended-but-flagged patterns and test-only code
  stop generating false-positive CI noise.

## [1.2.3][] — 2026-05-08

> **Proxy fallback and repository-install hardening.** This release keeps
> fallback rescue paths active for MKV playback, avoids unsafe service-thread
> Kodi settings reads during proxy prepare, and fixes Kodi repository refresh
> after installing the repo zip from GitHub Pages.

**Changed**
- Route plain MKV and already-faststart MP4 playback through the local
  pass-through proxy by default instead of bypassing proxy prepare when no
  fallback sources are attached. This keeps fallback/rescue session handling
  available consistently across playback paths.
- Pass a sanitized settings snapshot through resolver `/prepare` calls so the
  proxy can decide remux/pass-through and recovery settings without reading
  Kodi settings from the service thread.
- Allow MKV streams to carry fallback handoff sources into the proxy, enabling
  repeated live fallback switches when upstream WebDAV streams fail.
- Script playback now reads settings from Kodi-translated profile paths and
  writes stage logs via Kodi's temp path before falling back to the CoreELEC
  temp path.

**Fixed**
- Generate `addons.xml.md5` as a strict 32-byte digest so Kodi can refresh the
  repository after installing `repository.nzbdav` from the GitHub Pages file
  source.
- Encode WebDAV stream paths before playback so spaces and plus signs in
  PROPFIND paths produce valid URLs.

**Tests**
- Added regression coverage for settings snapshot prepare calls, five fallback
  switches in one proxy session, repository md5 payload shape, translated
  RunScript settings paths, WebDAV path encoding, and Docker/VNC functional
  playback scaffolding.

## [1.2.2][] — 2026-05-07

> **Hotfix for Kodi/CoreELEC freezes when opening the NeNeTeePee-Stream-Kodi add-on info
> dialog.** The published `v1.2.1` release asset still carried the full
> historical changelog inside Kodi's `<news>` metadata, so clicking the add-on
> could force Kodi/skin code to load a very large add-on-info payload.

**Fixed**
- Keep Kodi-visible `<news>` metadata to a short current-release summary in the
  shipped package, matching the repository-side metadata guard and preventing
  the oversized add-on info dialog path from being republished.

## [1.2.1][] — 2026-05-07

> **Fallback selection handles more real-world NZBs and avoids more wasted
> manifest fetches.** Parser-unsupported candidates can now use conservative
> indexer-size evidence when the indexer has a plausible video-sized result,
> while the selection prefetch path rejects obvious size mismatches before
> downloading large NZB payloads.

**Changed**
- **Unsupported NZB manifests can synthesize fallback evidence from indexer
  size.** When parsing returns `invalid_xml` or `no_video_file`, Hydra/Prowlarr
  `<size>` can produce a video-kind manifest if the candidate is at least
  100 MB. The synthetic digest is derived from `sha256(link)`, so same-link
  duplicates stay rejectable without conflating separate fallback uploads.
- **Selection-time fallback prefetch now gates on indexer size before fetching
  the candidate NZB.** Candidates more than +/-25% away from the selected
  result's indexer size are skipped before downloading the candidate NZB
  payload. The band is wider than the manifest match gate to allow RAR/PAR2
  overhead.
- **Raw NZB bytes are cached with a small LRU.** Re-fetching the same URL with
  the same fetch parameters reuses cached bytes, but parsing still runs fresh
  on each call so per-call health checks continue to select the right file.
- **Terminal nzbdav history failures beat stale active queue progress.** A
  failed history row can now win over a fast stale queue row such as
  `Downloading 50%`, avoiding a stuck progress dialog after article-not-found
  failures.
- **The prevalidated fallback first-byte timing assertion is less scheduler
  fragile.** The test still proves the cached probe is reused before writing
  fallback bytes, but no longer fails on tiny absolute timing jitter after a
  full-suite run.

**Tests**
- Added regression coverage for synthetic indexer-size manifests, the 100 MB
  floor, +/-25% prefetch size rejection, prefilled unsupported manifest
  synthesis, cached prefetch proof size-gate enforcement, raw NZB fetch caching
  with fresh health-check parsing, and failed-history polling precedence.

## [1.2.0][] — 2026-05-07

> **RunScript playback now gets the same fallback discovery as plugin-handle
> playback.** TMDBHelper script-mode picks were previously skipping standby
> submissions; this release wires the deferred fallback loader and threads a
> safe settings getter through every fallback path so the work runs cleanly off
> the main thread. Also raises the NZBHydra2 result cap and hardens the submit
> thread-start path.

**Changed**
- **RunScript/TMDBHelper playback now submits fallback standby streams.** The
  `_handle_search` and `_handle_script_play` routes now build the deferred
  fallback candidate loader (previously hardcoded to `None`), so script-mode
  picks get the same duplicate-release fallback chain as the plugin-handle
  picker path.
- **A thread-safe settings getter is plumbed through fallback prefetch,
  submit, adoption, and candidate submission.** Fallback workers no longer
  rely on `xbmcaddon.Addon()` from non-main threads when running under
  RunScript, fixing the same `getSetting` RuntimeError class that v1.1.0
  addressed for the picker path.
- **Fallback candidate prefetch is deferred until after the primary submit is
  accepted.** `resolve_and_play` no longer kicks off fallback discovery as
  part of the post-picker handoff, removing a pre-playback delay on the
  RunScript path.
- **Submit survives thread-start failures.** When `threading.Thread.start()`
  raises (Kodi process under thread pressure), the optional queue/history
  probe threads are skipped and the submit falls back to a synchronous path
  instead of aborting the whole submit.
- **NZBHydra2 search result cap raised from 100 to 10000.** Configured
  `max_results` values greater than 100 are now passed through unchanged so wide
  pre-filter searches honor the user setting.

**Tests**
- Added regression coverage for the deferred RunScript fallback loader,
  `settings_getter` plumbing through fallback discovery and submission, and
  probe-thread starvation during submit.

## [1.1.0][] — 2026-05-07

> **Playback starts sooner and avoids the post-picker freeze.** TMDBHelper now
> enters the addon through a script-mode player path, and already-ready MKV
> streams can go straight to Kodi without the proxy-prepare step that froze the
> live CoreELEC box.

**Changed**
- **TMDBHelper playback now uses `RunScript(...)` instead of a resolvable
  `plugin://` player URL.** This avoids Kodi waiting on a plugin handle while
  the addon opens its own picker and hands playback to `xbmc.Player()`.
- **Script-mode playback reads addon settings from
  `addon_data/plugin.video.nzbdav/settings.xml` when Kodi's settings API is not
  safe to call.** This fixes `RuntimeError: Unknown exception thrown from the
  call "getSetting"` before the NZB picker appears.
- **The post-picker resolver path does less blocking work before playback.**
  Bookmark cleanup overlaps submit/poll work, noncritical cleanup waits are
  bounded, progress dialog updates are best-effort, and resolver poll sleeps use
  nonblocking shutdown checks.
- **Already-ready plain MKV streams without fallback sources skip proxy
  prepare** and are handed directly to Kodi as WebDAV URLs. This was live
  validated on CoreELEC with Apex and Shelter after the previous freeze point.
- **Completed nzbdav history is caught sooner near the end of downloads,**
  including late active queue rows and 99%/100% handoff races, so the dialog
  stops waiting after nzbdav has already marked the item complete.
- **Submit failures that contain TooManyRequests now surface as a nonblocking
  rate-limit notification** and include the selected indexer name when the
  picker result provides one.
- **Search and resolver diagnostics are written to Kodi logs and a temporary
  stage log** to make live CoreELEC failures easier to localize before restart.
- **The agent guide now permits Kodi restarts on `root@coreelec.local`** when
  Kodi is crashed, wedged, or needs a fresh process for live debugging.

**Tests**
- Added regression coverage for TMDBHelper RunScript argument parsing,
  script-mode addon context, settings reads without Kodi Addon construction,
  faster provider/search handoff, nonblocking submit and poll loops, direct MKV
  playback handoff, 99% completed-history races, and rate-limit submit errors.

## [1.0.9][] — 2026-05-06

> **Fallback discovery and failover are faster.** This batch keeps the same
> conservative fallback safety chain while moving expensive work out of the
> search/picker path and avoiding repeated URL, auth, length, and range-probe
> work during live switch validation.

**Changed**
- **Fallback NZB manifest downloads now allow large NZBs up to 100 MiB.** The
  previous 2 MiB guard rejected valid large NZBs before they could be parsed for
  fallback grouping; the `too_large` reason remains for pathological responses.
- **Fallback candidate discovery now runs lazily for the selected release** and
  prefilters candidates with the same title/profile gates used by the final
  fallback matcher before fetching NZB manifests.
- **NZB manifest parsing skips more non-candidates early** by checking video and
  archive filename hints before segment parsing, deferring archive work until
  direct video candidates fail, and keeping article digest evidence intact.
- **Runtime fallback switching rejects bad candidates earlier**: current-stream
  matches, wrong content lengths, failed sources, and terminal failed standby
  jobs are skipped before full fingerprint validation.
- **Live fallback validation reuses per-switch state** including configured
  probe bases, fingerprint ranges, successful primary digests, parsed content
  lengths, stream URLs, and Authorization headers.
- **Provider and backend waits have more headroom for large NZBs**: Hydra,
  Prowlarr, and direct indexer fetches use a 300 s request timeout; direct
  indexer fan-out waits up to 60 s; nzbdav submit defaults to 300 s; nzbdav
  queue/history/status probes and WebDAV HEAD checks use 30 s.
- **Resolver polling defaults to 1 s** and fallback shutdown waits longer for
  background cleanup on loaded boxes.
- **Fallback user messaging was tightened** with a switch notification and a
  clearer "No known fallback matches found" fallback-empty message.
- **Prevalidated fallback sample bytes are reused as the first live fallback
  bytes** after an upstream error, avoiding a redundant post-error probe before
  playback can resume on a validated standby stream.
- **The WebDAV settings test route is wired back into the router** and fallback
  localization now covers WebDAV test results, fallback-empty, and fallback
  switch notifications outside a fully initialized Kodi localization context.
- **Developer live-service validation is split from the default suite** with
  `just functional-test`, `just functional-test-top-imdb`, and a pytest
  `functional` marker; default `just test` excludes those dev-box tests.
- **TODO.md now contains only the active backlog**; completed/rejected detail
  stays in git history.
- **CI lint is clean again** after removing a duplicate direct-indexer test
  handler definition.

**Tests**
- Added focused regression and timing coverage across fallback stream grouping,
  NZB manifest parsing, router deferred loaders, resolver fallback submission,
  stream-proxy failover, provider timeout defaults, and dev-only live fallback
  workflows.

---

## [1.0.8][] — 2026-05-05

> **Fallback manifest hardening.** This release tightens the v1.0.7 manifest
> grouping path so malformed metadata fails closed and NZB downloads use the
> shared HTTP utility layer.

**Changed**
- **NZB manifest downloads now use `http_util.http_get()`** while preserving the
  existing timeout, 2 MiB manifest cap, invalid-URL guard, and `too_large` /
  `fetch_error` manifest reasons.

**Fixed**
- **Malformed fallback `group_bytes` now fails closed.** A malformed
  pre-attached manifest can no longer stop duplicate grouping for every result;
  that candidate is skipped instead.

**Tests**
- Added regression coverage for malformed fallback manifest group sizes and
  shared HTTP response size limits.

---

## [1.0.7][] — 2026-05-04

> **Fallback streams are on by default.** Standby fallback submits now default
> to 5 per primary result, stay on the pass-through proxy path, and replace
> retry, zero-fill, and skip rescue paths for fallback-enabled sessions.

**Changed**
- **Fallback streams are enabled by default** with **Maximum fallback releases**
  defaulting to 5 standby submissions per primary result.
- **Fallback playback uses the pass-through proxy** so standby streams can be
  switched in without forcing ffmpeg remux.
- **Fallback grouping now uses NZB manifest payload metadata** instead of
  release title/quality or indexer-reported size. Visible video entries group
  by normalized filename plus file-level segment bytes; RAR-only NZBs stay
  eligible under a provisional archive grouping key.
- **Mirrored NZB listings are rejected by Article Message-ID digest** so a
  fallback prefers a separate upload instead of the same NZB on another indexer.
- **Unhealthy file candidates inside one NZB are skipped individually.** If the
  first selected file fails a Message-ID health check, the addon tries the next
  eligible file in that NZB bundle instead of failing the whole result.
- **Runtime validation now samples 1000 pseudo-random 4096-byte ranges** after
  exact WebDAV content-length equality before switching to a fallback source.
- **Fallback recovery is the only rescue path for fallback sessions.** If no
  validated fallback source can resume the failed range, the proxy closes the
  stream instead of retrying the original source, zero-filling, or probing
  forward to skip bytes.

---

## [1.0.6][] — 2026-05-04

> **Live fallback streams on a pass-through-first proxy.** Duplicate releases
> can now be attached as standby sources for the same playback session, while
> non-MP4 streams default back to byte pass-through instead of force-remux.
> MP4 rewriting remains in place for moov-at-tail files.

**Added**
- **Live duplicate-release fallback streams.** The router attaches conservative
  duplicate candidates, the resolver submits them after the primary NZB is
  accepted, and the proxy keeps the fallback metadata with the playback session
  so it can switch streams if the active source becomes unrecoverable.
- **Fallback stream settings** for enabling standby submits and capping the
  maximum fallback releases per primary result.
- **Test WebDAV Connection settings action** so users can verify WebDAV
  reachability and credentials directly from Kodi settings, with localized
  success and failure notifications.

**Changed**
- **Pass-through is the default non-MP4 path.** Force-remux remains available
  as an opt-in compatibility tier for matroska or experimental fMP4 HLS.
- **`force_remux_threshold_mb=0` now fully disables non-MP4 force-remux,**
  including unknown-length streams. That restores the documented "0=off"
  behavior and keeps unknown-size pass-through sessions from touching ffmpeg.
- **Already-faststart MP4s direct-play only when no fallback metadata is
  attached.** Sessions with fallbacks stay proxy-routed so live switching can
  find the standby sources.

**Fixed**
- **Settings connection tests now validate authenticated endpoints.** NZBHydra
  uses an API-key-gated search response, nzbdav validates the authenticated
  queue shape, Prowlarr validates the authenticated indexer-list shape through
  the shared redaction/error helper, and WebDAV distinguishes reachable,
  auth-failed, server-error, and generic failure cases.
- **Fallback submit worker shutdown** now signals, joins, and optionally
  cancels submitted standby jobs on playback stop or resolver failure. Worker
  exceptions also cancel recorded pending/running fallback jobs before exit.
- **Fallback job snapshots** wait briefly for a completing worker unless
  shutdown has been requested, then copy the final submitted-job list under
  the worker lock.

---

## [1.0.5][] — 2026-05-04

> **Direct Newznab indexers and repository update hardening.** Users who do
> not run NZBHydra2 or Prowlarr can now configure Newznab-compatible
> indexers directly in Kodi. This release also fixes the GitHub Pages
> repository publishing path so Kodi clients see the latest release zip in
> `addons.xml`, and rolls in several proxy/cache correctness fixes from the
> post-1.0.4 hardening pass.

**Added**
- **Direct Newznab indexer support** in
  `plugin.video.nzbdav/resources/lib/direct_indexers.py`. The addon can now
  search Newznab-compatible indexers directly and hand the selected NZB URL
  to the existing nzbdav submit/poll/playback flow.
- **New Settings -> Indexers section** for manual setup when NZBHydra2 or
  Prowlarr is not available. Includes curated presets for NZBGeek,
  NZBFinder, DrunkenSlug, NZBPlanet, DOGnzb, and NZB.life / NZB.su, plus
  custom Newznab-compatible slots with name, URL, and API key fields.
- **Test Direct Indexers action** in settings. It probes each configured
  provider's Newznab caps endpoint and reports partial failures while still
  counting working indexers.

**Changed**
- **Search fan-out now includes direct indexers** alongside NZBHydra2 and
  Prowlarr. Results are merged into the existing picker and deduped by NZB
  link before playback.
- **Direct indexer search and caps checks run concurrently** with a shared
  wall-clock deadline and capped worker count, so one slow indexer no longer
  blocks Kodi while every provider is checked serially.
- **Kodi repository publishing path hardened.** Pages metadata is generated
  from the latest release zip, keeps the release zip filename intact, writes
  Kodi-compatible CRLF `addons.xml.md5`, and keeps the generated repository
  index slim enough for Kodi clients to refresh reliably.
- **CI parity tightened** by adding pylint to `just lint` and keeping the
  automatic Claude review workflow advisory when external Claude auth is not
  available.

**Fixed**
- **WebDAV range compatibility:** accept standards-compliant HTTP 200
  full-object responses for full-object range probes per RFC 9110 instead of
  treating them as hard protocol mismatches.
- **Cache eviction race:** prune cache entries using one stat snapshot per
  file, closing the TOCTOU window where a file could disappear between size
  accounting and deletion.
- **Direct indexer XML parsing:** remove fragile `parser.parser` internal
  handler access and rely on Python 3.8+'s default external-entity behavior.

---

## [1.0.4][] — 2026-04-25

> **Pass-through stall watchdog closes the playback wedge.** Live triage on
> the CoreELEC test box on 2026-04-25 produced a complete repro: a 4K HDR
> HEVC MKV (6.88 GB) played fine for 14 minutes via the pass-through proxy,
> then the upstream WebDAV started delivering tiny chunks every ~25 s. Each
> chunk arrived under the 30 s per-read socket timeout, so neither
> `_UPSTREAM_OPEN_TIMEOUT` nor Kodi's own watchdog ever fired—bytes
> dripped in below playable rate, `CVideoPlayerAudio::Process - stream
> stalled` logged 33 s later, and a user-issued 1-minute seek back was logged
> in `service.py` but **no follow-up Pass-through entry** ever appeared in
> kodi.log: Kodi's CFileCache had marked the source as still "open" and
> never issued a fresh range request. The fix samples bytes-per-second
> over a 20 s rolling window and closes the response when rate drops below
> 100 KB/s—Kodi's CCurlFile sees EOF and reconnects. Gated to `video/*`
> content types so a 64 kbps audio stream (~8 KB/s) isn't false-killed
> every 20 s.
>
> Also rolls up a batch of §H.2 audit closures (high-severity credential
> leakage in error log paths, hardened SSRF guards, TMDBHelper installer
> write-result verification), the Prowlarr Test Connection label fix, the
> sha256 cache-key migration (transparent regen on next access), and an
> internal CI hardening pass (Pylint W0108/W0621, all workflow actions
> SHA-pinned to immutable digests, deprecated returntocorp/semgrep-action
> retired in favour of the digest-pinned semgrep/semgrep Docker image).

**Added**
- **`_passthrough_watchdog_applies(ctx)` helper** in `stream_proxy.py`
  encodes the policy "throughput watchdog runs only when the response is
  serving a `video/*` content type" as a tiny, separately testable
  function. Avoids the fragile invariant where the watchdog placement
  inside `_stream_upstream_range` happens to be passthrough-only by
  call-graph today; future refactors that add a remux-mode caller would
  silently start killing slow remux startup unless the gate is explicit.
- **`_PASSTHROUGH_MIN_THROUGHPUT_BPS = 102400` and
  `_PASSTHROUGH_THROUGHPUT_WINDOW_SECONDS = 20.0`** constants in
  `stream_proxy.py`. 100 KB/s is well below any video bit rate that
  needs streaming (slowest video is ~1 Mbps = 125 KB/s) and well over
  realistic audio rates (a 64 kbps MP3 is 8 KB/s).
- **Per-session ctx keys** `passthrough_window_t0`,
  `passthrough_window_bytes`, `passthrough_stall_detected`,
  `passthrough_stall_bps`, `passthrough_stall_window_seconds`:
  bookkeeping for the rolling-window throughput sampler. The flag
  `passthrough_stall_detected` is set immediately before the
  `_socket.timeout` raise so the existing `_serve_proxy` exception
  handler can distinguish stall-induced unwind from a genuine Kodi
  disconnect and emit `terminal_reason=passthrough_stall` in the
  summary log instead of the generic `client_disconnected`.
- **Four watchdog tests** at `tests/test_stream_proxy.py`:
  `_aborts_on_low_throughput` (1 KB/s trickle → stall fires, log line
  names passthrough_stall not client_disconnected),
  `_resets_after_a_fast_burst` (3 MB at the 22 s mark clears threshold
  → window resets, no stall), `_skips_audio_streams` (same trickle
  pattern under audio/mpeg → watchdog never engages), and
  `_returns_true_only_for_video` (case-insensitive video/*; excludes
  audio/, application/octet-stream, empty, None, missing key).

**Fixed**
- **Pass-through stall wedge** at
  `plugin.video.nzbdav/resources/lib/stream_proxy.py:2604-2640` (the
  read loop in `_stream_upstream_range`) and `:2337-2374` (the
  `(BrokenPipeError, ConnectionResetError, _socket.timeout)` handler in
  `_serve_proxy` that now branches on `ctx.get("passthrough_stall_detected")`).
  Repro evidence at TODO.md §D.1 ("Other live-testing surprises") plus
  the kodi.log timeline pasted into the v1.0.4 commit message.
- **Improve proxy seek performance**. The stream proxy's seek-path code
  was reworked for lower latency on backseek and chapter jumps; effect
  is most visible on multi-hundred-gigabyte files where the previous
  implementation stalled briefly while restarting the upstream
  connection.
- **Prowlarr "Test Connection" button** in the addon settings now shows
  the right label in the success/failure dialog when both NZBHydra2 and
  Prowlarr indexers are configured. Previously the dialog identified
  the wrong indexer when only Prowlarr was being tested.
- **TMDBHelper player JSON installer** now writes via `xbmcvfs.File`
  and verifies the return value of `.write()`; a disk-full or
  permission failure on `special://profile/addon_data/.../players/`
  used to leave a half-written `nzbdav.json` and silently log
  `successfully installed`. A failed write now surfaces as an install
  notification with the failure reason. Closes §H.2-L23.
- **Service watchdog window-property cleanup** at `service.py:_check_active`
  now clears all three `nzbdav.*` window properties (`active`,
  `stream_url`, `stream_title`) on tick, not just `nzbdav.active`. A
  pre-empted playback can no longer leave a stale stream URL or title
  visible to the next play. Closes §H.2-L29.
- **`Playback never started` notification** is now a non-modal toast
  (5 s, via `_notify`) instead of a blocking `Dialog().ok()` modal.
  The previous modal blocked the service tick thread while the user
  dismissed it, and a stuck modal could prevent shutdown cleanup.
  Closes §H.2-H8.

**Changed**
- **Search and proxy cache keys** are now sha256 of their canonical
  content instead of the previous lossy fingerprint. Existing cache
  entries are silently regenerated on next access—transparent to
  the user, no settings changed, no manual cache-clear needed. Removes
  a class of cache-collision false-hits that were shipping the wrong
  results when two distinct queries happened to fingerprint the same
  way.
- **Credential redaction in error logs**. API keys, bearer tokens,
  OAuth tokens, basic-auth passwords, session cookies, and any
  `*token*`/`*secret*`/`*password*`/`*key*` query parameter are now
  redacted by a shared helper before any exception message,
  format-string interpolation, or `xbmc.log` call. Closes the
  H2-tier of the §H.2 audit pass—previously a wrapped exception's
  `repr()` was leaking the apikey through error-formatting helpers
  that bypassed the existing `redact_url` path.
- **Path-traversal and SSRF guards** tightened across the addon's
  HTTP surface. Closes remaining §H.2-high audit findings and the
  trailing scanner alerts that landed under the §H.4 sweep.
- **Internal: pylint hygiene + CI hardening.** Pylint W0108
  (unnecessary-lambda) and W0621 (redefined-outer-name) cleanups in
  tests so the Python 3.8 pylint CI matrix returns 10/10 instead of
  9.99/10 with exit code 4. Every workflow action under
  `.github/workflows/` is now SHA-pinned to an immutable commit
  digest; the deprecated `returntocorp/semgrep-action` was retired
  in favor of running the `semgrep/semgrep` command-line tool from a digest-pinned
  Docker image. CI security posture is now consistent across every
  workflow file.

**Security**
- §H.2-H credential-leakage findings closed (see "Credential redaction
  in error logs" earlier and the §H.2 cluster in TODO.md Part H).
- §H.4 scanner-alert sweep closed (path-traversal / SSRF guards listed earlier).
- §H.2-L23 TMDBHelper installer disk-full path closed.
- All `.github/workflows/` actions SHA-pinned (no remaining floating
  `@v1` / `@v6` references on third-party actions).

---

## [1.0.3][] — 2026-04-23

> **Hotfix for "Refusing to start unsafe ffmpeg command" HTTP 500 on every
> auth'd force-remux stream.** `_is_safe_ffmpeg_cmd` (PR #83 security
> hardening) banned CR/LF in every argv element, but the `-headers` value
> that carries the `Authorization` header LEGITIMATELY contains `\r\n` as
> the HTTP header separator required by ffmpeg's HTTP demuxer. v1.0.0-pre-
> alpha through v1.0.2 therefore rejected every auth'd ffmpeg command with
> `Refusing to start unsafe ffmpeg command`, Kodi got an immediate HTTP 500
> from the proxy, and the "Playback never started" watchdog tripped 30 s
> later. Real users hitting force-remux (20 GB+ MKVs, every DV file) on
> nzbdav with WebDAV auth hit this on every playback.
>
> The fix narrows the CR/LF ban to argv elements OTHER than the value
> immediately following `-headers`. NUL is still rejected everywhere
> (execve-level hazard), and CR/LF in URLs, input paths, or any other
> argument is still rejected (those are real injection vectors). Only the
> one argv position where ffmpeg legitimately expects CR/LF is exempted.

**Fixed**
- **`Refusing to start unsafe ffmpeg command` on every Authorization-
  carrying force-remux stream** at `stream_proxy.py:1097-1125`. Added
  regression tests at `tests/test_stream_proxy.py`
  (`test_is_safe_ffmpeg_cmd_accepts_crlf_in_headers_value` and four
  adjacent negative tests).

---

## [1.0.2][] — 2026-04-23

> **Hotfix for `Completed but no video found` on reverse-proxied nzbdav
> setups.** `v1.0.0-pre-alpha` added a cross-origin host check on every
> PROPFIND href inside `find_video_file`. nzbdav legitimately returns its
> INTERNAL hostname (for example, `http://localhost:8080/…`) in href values even
> when the client addresses it at a different public endpoint (for
> example, `http://192.168.1.93:3000`), so the check rejected every href on host
> mismatch and the video-find loop exhausted its 5 retries with no
> candidate file. Real users with `nzbdav_url=http://192.168.1.93:3000`
> and nzbdav's internal `localhost:8080` hit this on every playback.
>
> The fix: when the href host doesn't match the client-configured host,
> trust the PATH portion but ignore the host. All follow-up requests
> still go to the configured WebDAV host, so the original security goal
> (preventing an attacker-controlled server from redirecting the add-on to a
> different host) is preserved without breaking real-world setups.

**Fixed**
- **Cross-origin PROPFIND href regression** at `webdav.py:239-267` from
  PR #83's security hardening. The host check for fully qualified hrefs now
  logs a `LOGDEBUG` note and uses the href's path portion instead of
  rejecting the entire response. Regression test added at
  `tests/test_webdav.py` (`test_find_video_file_accepts_cross_origin_href_path`).

---

## [1.0.1][] — 2026-04-23

> **Source-data Dolby Vision classifier.** The ffmpeg-stderr DV probe shipped
> with `1.0.0-pre-alpha` is retired in favour of a pure-Python RPU parser
> (`dv_rpu.py`) and remote container probe (`dv_source.py`) that reads real
> RPU data out of MP4 / MKV files via HTTP range requests. For the first
> time the addon can tell P7 MEL from P7 FEL, profile 8 from profile 5, and
> no-DV-at-all from probe-couldn't-read—information the old stderr probe
> could never produce. Routing uses a hybrid matrix that keeps the
> 2026-04-15 P8 matroska fix in place while enabling the new P7 MEL → fmp4
> capability (MEL is metadata-only EL and should not trip the CAMLCodec
> dual-layer init path that hung on P8). Falls back to matroska on any
> probe failure or unrecognized profile—no regression surface for content
> that previously played.

**Added**
- **`plugin.video.nzbdav/resources/lib/dv_rpu.py`**—pure-Python Dolby
  Vision RPU parser. Ports the minimum subset of `quietvoid/dovi_tool`
  needed to detect profile (5/7/8) and classify profile 7 MEL vs FEL from
  the NLQ fields. Includes a bit-stream reader, exp-Golomb unsigned/signed
  decoders, full RPU header + mapping + NLQ parse, HEVC start-code
  emulation-prevention byte stripping, and wrapper-format stripping
  (Annex-B, UNSPEC62 NAL header, single-byte prefix). Cross-validated
  bit-for-bit against dovi_tool run on three vendored fixtures (FEL orig,
  MEL orig, profile 8). Pinned upstream commit in the module docstring so
  drift is detectable.
- **`plugin.video.nzbdav/resources/lib/dv_source.py`**—remote container
  probe. Fetches only the bytes needed to locate the first HEVC access
  unit in an MP4 (moov walk → stbl → stsz + stco/co64 → first chunk
  offset → `_http_range`) or MKV (EBML walk → Segment → Tracks + Cluster
  → SimpleBlock / BlockGroup → first video frame). Hands the extracted
  sample to the RPU parser and returns a structured
  `DolbyVisionSourceResult(classification, reason, profile, el_type)`.
  Supports both `.mp4`/`.m4v` and `.mkv`; unsupported containers return
  `dv_unknown` so the caller can fail safe. Handles 64-bit chunk offsets
  (`co64`) for DV UHD files > 4 GiB, and refuses SimpleBlock lacing /
  BlockGroup wrappers rather than producing garbage frame data.
- **Size caps at every attacker-controlled I/O seam.** `_http_range` has a
  16 MiB default read cap; `first_sample_size` is clamped to 16 MiB before
  being used in a Range request. A malicious moov or an RFC-violating
  server that returns 200 OK for a ranged request can no longer OOM
  32-bit Kodi.
- **DV routing matrix in `stream_proxy.prepare_stream`**. P7 FEL →
  matroska, P7 MEL → fmp4, P8/P5/unknown → matroska, non-DV → fmp4.
  Probe crashes are caught and degrade to the matroska path.
- **Vendored DV RPU fixtures** at `tests/fixtures/dovi/` with a README
  documenting the upstream commit SHA and the MIT license notice.
- **Comprehensive tests** at `tests/test_dv_rpu.py` and
  `tests/test_dv_source.py`—parser tests backed by real RPU fixtures,
  container tests driving synthetic MP4/MKV through mocked urlopen.
  Routing tests at `tests/test_stream_proxy.py` cover each cell of the
  matrix.

**Changed**
- **DV routing in `stream_proxy.py`** now consumes a structured
  `DolbyVisionSourceResult` instead of an integer profile. Latency drops
  from ~5–10 s (ffmpeg subprocess spawn + analysis) to typically <1 s
  (two to three HTTP Range requests totalling a few MiB). Content-Length
  is now threaded through to the probe so moov-at-tail MP4 files are
  probed correctly—previously the probe defaulted to a 1 MiB ceiling
  that silently regressed SDR moov-at-tail MP4s off the fmp4 path.

**Removed**
- **`_parse_ffmpeg_dv_profile`** and **`_probe_dv_profile`** from
  `stream_proxy.py`. Their role is fully subsumed by the pure-Python
  source-RPU probe described earlier.

---

## [1.0.0-pre-alpha][] — 2026-04-15

> **First major rewrite milestone—tagged on the spike/hls-fmp4 branch as a pre-release before merging to main.** Big-file force-remux on by default, the fmp4 HLS spike landed and self-heals on failure, the submit pipeline stops freezing on slow nzbdav, the resolver hardens against typo'd settings, and `PROXY.md` documents the proxy subsystem end-to-end. 100 GB DV REMUXes now force-remux through ffmpeg instead of crashing 32-bit Kodi on pass-through, and the experimental fragmented-MP4 HLS branch (opt-in via Advanced settings) automatically falls back to the known-good piped-Matroska path before Kodi ever sees a broken URL when ffmpeg can't produce output. Verified on a CoreELEC ARM64 test box against multiple UHD remuxes—fmp4 HLS gives full random seek for non-DV-Profile-7 sources, matroska fallback covers the DV P7 case.

**Added**
- **`Force remux output format` setting** (`force_remux_mode`) in Advanced. Default `matroska` (piped MKV, DV-safe, seek-limited and known-good on Amlogic). Experimental `hls_fmp4` produces an HLS VOD playlist with fragmented-MP4 segments for full random seek across multi-hundred-gigabyte sources. Gated by an automatic Dolby Vision profile 7 fallback (P7 dual-layer FEL has no fmp4 representation), an early-spawn `ffmpeg` validation, and a 30 s production-output watchdog—see "Runtime fmp4→matroska fallback" under **Changed**.
- **`HlsProducer` class** in `stream_proxy.py`. Owns the long-lived ffmpeg subprocess for fmp4 HLS sessions: per-session working directory, seek-driven respawns with generation-bound segment completeness tracking, an init-file readiness gate, a session-wide stderr log reused across respawns (fixes a latent `stderr=PIPE` deadlock from the per-segment-spawn era), and a canonical-init-bytes cache that lets Kodi keep its `EXT-X-MAP` cache valid across seek respawns even though ffmpeg writes a slightly different `init.mp4` each time.
- **HLS HTTP routes** in the stream handler: `/hls/<session>/playlist.m3u8`, `/hls/<session>/init.mp4`, `/hls/<session>/seg_NNNNNN.m4s`. Playlist emits `#EXT-X-VERSION:7` and `#EXT-X-MAP:URI="init.mp4"` when `hls_segment_format=fmp4`. Segment and init URLs enforce that the extension in the request path matches the session's configured segment format. The init handler serves the canonical-bytes cache, never the on-disk file, so a respawn-time overwrite race can't poison Kodi.
- **Dolby Vision profile probe** (historical). The initial `v1.0.0-pre-alpha` tag shipped with `_probe_dv_profile` + `_parse_ffmpeg_dv_profile`, a pair of helpers that ran `ffmpeg -i ... -f null -` against the source and scanned stderr for `DOVI configuration record: ... profile: N`. This pair has since been **retired** in favour of the pure-Python source-RPU probe (`dv_rpu.py` + `dv_source.probe_dolby_vision_source`) that parses the first HEVC access unit's RPU NAL directly—see the entry below for details. Later in the same pre-release cycle the routing gate was broadened so ANY confirmed DV profile routed to matroska (commit 3dce841), and that broadening was preserved when the source-RPU probe landed.
- **`-tag:v hvc1`** on the fmp4 branch. HLS fmp4 spec mandates `hvc1` sample entry for HEVC (parameter sets in the sample description box, not inband), and Amlogic's HLS demuxer needs the right tag to locate `dvcC`/`dvvC` DV configuration records in the init segment. Metadata swap, not a re-encode.
- **`-strict -2`** on the fmp4 branch. Required to enable TrueHD and DTS-HD MA in the MP4/fMP4 muxer on ffmpeg 6.x; without it ffmpeg refuses to write the init header at all on virtually every UHD REMUX.
- **Runtime fmp4 → matroska self-healing fallback.** `HlsProducer.prepare()` now has TWO failure-detection windows in series: (1) a 500 ms argv-rejection poll catching "ffmpeg refuses my flags" failures, and (2) a 30 s production-output wait that polls the filesystem for `init.mp4` + `seg_000000.m4s` while watching ffmpeg liveness. If either window trips, prepare raises and the existing `_register_session` catch rewrites `ctx` to the matroska shape *before* the proxy URL goes back to Kodi. Every fmp4 bug found on this branch—absolute-path init bug, `-strict -2` missing, analysis hang, runaway respawn loop—now recovers automatically to the known-good matroska path with no user-visible failure. Window 1 also handles the rc=0 early-completion case so synthetic short-source integration tests don't false-trip.
- **`_submit_nzb_with_ui_pump`** in `resolver.py`. `submit_nzb` now runs in a daemon thread with the resolve-side dialog pumping at 250 ms cadence (advancing the progress bar, redrawing the message, watching for cancel). A SECOND daemon thread concurrently polls nzbdav's queue via the new `find_queued_by_name`—as soon as nzbdav has enqueued the job (typically a few seconds after the submit arrives, well before its `addurl` response is generated), the resolver adopts that `nzo_id` and returns immediately without waiting for the rest of the addurl reply. Common case: the "submitting" phase feels instant on any NZB nzbdav accepts, regardless of how slow its addurl processing is. Cancel and Kodi-shutdown are routed through structured sentinels so the resolver bails out cleanly without orphaning state.
- **`find_queued_by_name`** in `nzbdav_api.py`. Structural sibling of the existing `find_completed_by_name`—reads `/api?mode=queue` and returns `{nzo_id, status, name}` if the title is currently in nzbdav's active queue. Used by both the concurrent submit probe and a post-timeout adoption path that runs whenever `submit_nzb` returns the new `{"status": "timeout"}` sentinel.
- **Settings clamping** for `submit_timeout`. Now bound to `[5, 600]` seconds via a new `_clamp_int_setting` helper. After observing a real-world `submit_timeout=300000` (83 hours, accidentally typed extra zeros) bricking the resolver, the clamp guarantees a typo'd setting can't cascade into a multi-hour blocking call.
- **Persistent `ffmpeg.log` archive.** Every `HlsProducer.close()` now copies the session's `ffmpeg.log` to `special://temp/nzbdav-hls-logs/ffmpeg-<session_id>.log` (rolling 10 most-recent) BEFORE the session directory is wiped. Every fmp4 bug hit during this spike was harder to debug because the smoking-gun log was already gone; now post-mortem inspection survives the cleanup.
- **`just test-integration` target** + `tests/test_integration_hls_ffmpeg.py`. Runs the actual `ffmpeg` binary against a synthetic test MKV (generated on the fly via `lavfi`, served from a localhost HTTP server), exercises `HlsProducer` end-to-end with the production command, and asserts that `init.mp4` is a valid ISO BMFF file (`ftyp`/`moov`/`stsd` present) and that segments are non-empty. Skips automatically if no ffmpeg is on PATH. Catches every class of ffmpeg-related bug found on this spike at PR time—every single one was invisible to the existing unit tests because they mock `subprocess.Popen`.
- **`PROXY.md`**—detailed architecture document covering rationale, component interactions, session lifecycle, the four serving tiers, force-remux modes, `HlsProducer` internals (generation boundaries, canonical init cache, late-binding fallback), and a symptom→file debugging playbook.

**Changed**
- **`force_remux_threshold_mb` default** bumped from `0` (off) to `20000` (20 GB). 12 GB MKVs pass through cleanly on 32-bit Kodi, 58 GB REMUXes reliably crash `CFileCache::OpenInputStream`; 20 GB is the empirical breakpoint. Huge files now force-remux out of the box. Set back to `0` to restore the previous pass-through-only behavior.
- **`HLS segment duration`** shortened from 30 s to 6 s. Fixed-EXTINF playlists drift relative to ffmpeg's actual keyframe-aligned cuts; with 30 s nominal segments and 3–5 s source GOPs, the drift accumulated into visible seek miss + A/V desync over a 2-hour movie. 6 s matches typical UHD REMUX GOP lengths and the CMAF / Apple HLS author guide default.
- **ffmpeg probe limits** for the HLS producer: `-probesize` raised from 1 MB → 50 MB, `-analyzeduration` raised from 0 → 15 s. Fixes "track 1: codec frame size is not set" on E-AC-3 / DTS-HD MA / TrueHD sources where a sparsely interleaved MKV doesn't give ffmpeg enough audio packets to lock down the codec frame size at default analyze settings—that warning previously caused outright "no audio" or a constant ~0.7 s desync depending on the codec. Costs ~3–5 s extra startup latency per spawn (covered by the 30 s playback-never-started watchdog below).
- **`_DEFAULT_SUBMIT_TIMEOUT`** raised from 30 s → 120 s. nzbdav's `/api?mode=addurl` handler routinely takes 30+ s on a big NZB (fetch the .nzb from the indexer, parse XML, enumerate segments). The previous 30 s default was tripping client-side on every large submission, and the resolver was incorrectly retrying—sometimes hitting nzbdav's duplicate-rejection path and producing misleading errors while the original submit was still completing in the background. The 120 s ceiling pairs with the new timeout sentinel + queue adoption to make the worst case "concurrent probe wins, submit silently completes in the background" instead of "user sees a failure."
- **`Playback never started` watchdog** raised from 5 s to 30 s in `service.py:tick`. The previous threshold was tripping during the legitimate fmp4 startup sequence (HlsProducer spawn + ffmpeg analyzeduration + first segment write + Kodi HLS demuxer + Amlogic decoder init can land at 4–8 s on a healthy stream), killing playback before Kodi could even fire `onAVStarted`. 30 s gives every legitimate path comfortable headroom while still catching genuinely dead streams within a reasonable window.
- **fmp4 ffmpeg arguments switched to relative filenames + cwd.** `-hls_fmp4_init_filename` on ffmpeg 6.0.1 (CoreELEC build) rejects absolute paths with "Failed to open segment" / "No such file or directory" even when the parent directory exists and is writable. Fixed by passing bare relative names (`init.mp4`, `seg_%06d.m4s`, `ffmpeg_playlist.m3u8`) to ffmpeg and spawning the subprocess with `cwd=session_dir`. Reader-side code (segment_path, _init_file_complete, wait_for_init, the HTTP handlers) still uses absolute paths, so nothing on the disk-reading path changes.
- **`_segment_complete`** in `HlsProducer` now records a `_spawn_time` at every ffmpeg `Popen` and verifies that any `seg_<n+1>.m4s` used as a "seg_n is done" signal was written by the current generation (mtime ≥ spawn_time). Without this, a stale `seg_<n+1>` left on disk from the backward-seek cache could make a half-written new `seg_<n>` look complete and produce a truncated response.
- **`init.mp4` is no longer unlinked on respawn.** The canonical init bytes cache committed to serving the first generation's bytes on every Kodi request; whatever ffmpeg writes to the disk file on subsequent generations is irrelevant. Unlinking would just race the on-disk overwrite and momentarily fail `_init_file_complete` for no gain.
- **HLS producer ffmpeg duration probe** (`_probe_duration_ffmpeg`) refactored to use a bounded reader thread + wall-clock deadline (`_PROBE_DEADLINE_SECONDS = 20`). The old probe did a synchronous `for line in proc.stderr` with no time guard; a stuck ffmpeg (slow upstream, analysis hang) would block the probe forever, eventually wedging the `prepare_stream_via_service` 60 s timeout and accumulating zombie ffmpeg processes. The new helper guarantees the probe terminates within its budget and kills the ffmpeg before returning. The same pattern originally covered a DV-profile probe too; the DV probe has since been replaced with a pure-Python source-RPU parser (see below) that doesn't spawn ffmpeg at all.
- **`prepare_stream`'s HLS dispatch** now requires `duration > 0`, not just `duration is not None`. A zero-duration probe previously built an HLS ctx that would 500 on the first playlist request.
- **CI test matrix** moved from Python 3.8 to 3.9 + 3.12 after bumping `pytest` to `>=9.0.3` (CVE-2025-71176). The pylint job stays on Python 3.8 so addon source compatibility for the Kodi runtime target is still validated.
- **README stream-proxy section** rewritten to describe all four serving tiers (direct redirect / virtual faststart / pass-through / force-remux) and both force-remux modes; links to the new `PROXY.md`.

**Fixed**
- **C1: router handle-hang.** `router.py` dispatch now guarantees the Kodi plugin handle is resolved on every action route. Previously `/resolve`, `/install_player`, `/clear_cache`, `/settings`, `/configure_*`, `/test_hydra`, and `/test_nzbdav` were reached from menu items with `isFolder=False` but never called `setResolvedUrl` or `endOfDirectory`, leaving Kodi waiting indefinitely on a thrown exception. A new `_safe_resolve_handle` helper is wired into a try/except wrapping every dispatch path.
- **C5: SQLite resolver cleanup.** `resolver._clear_kodi_playback_state` narrowed from a multi-table DELETE to the `bookmark` table only, with a 2 s SQLite busy timeout, proper `LIKE` wildcard escaping on `tmdb_id` (`%`, `_`, `\` all escaped with `ESCAPE '\\'`), `sqlite3.OperationalError` caught separately from the generic exception path, and a skip path when `xbmc.Player().isPlayingVideo()` is true so the cleanup doesn't race Kodi's own internal library vacuum (which was occasionally freezing the decoder during database-heavy sessions).
- **Submit timeout misclassification.** `submit_nzb` now distinguishes `socket.timeout` (and `URLError(reason=socket.timeout(...))`) from other network errors and returns a structured `(None, {"status": "timeout"})` sentinel instead of the old `(None, None)` "retry freely" shape. The resolver runs a 12 s queue + history adoption probe on the sentinel and adopts the existing `nzo_id` if found, instead of retrying the submit and either bouncing as a duplicate or orphaning the in-progress job. Works on Python 3.8 (bare `socket.timeout`) and 3.10+ (where `socket.timeout` is an alias for `TimeoutError`).
- **Submit running on the plugin thread.** `submit_nzb` no longer blocks the Kodi plugin thread for the full 120 s timeout window. The new `_submit_nzb_with_ui_pump` runs it in a daemon worker thread and pumps the dialog at 250 ms cadence so the cancel button is live, the message updates, and the user sees progress instead of a frozen `Submitting NZB...` dialog.
- **Nondeterministic init.mp4 across seek respawns.** When ffmpeg respawns at a different `-ss` for a seek, the new `init.mp4` has a different `edts`/`elst` (edit list) box than the original—the codec config (`hvcC`/`mp4a`) is byte-identical, but Kodi caches `EXT-X-MAP` once per playlist, so segments produced after the respawn referenced an edit list the cached init doesn't know about and playback stalled or desynced. Fixed by caching the first generation's init bytes in `HlsProducer._canonical_init_bytes` and serving those bytes on every Kodi fetch regardless of what's on disk.
- **fmp4 ffmpeg probe pair could block indefinitely** on a stuck ffmpeg (slow upstream, analysis hang). Initially fixed by the shared `_probe_ffmpeg_stderr` helper (daemon reader thread + wall-clock deadline, killing the ffmpeg on match, byte budget, OR deadline expiry). Later in the same pre-release cycle the DV-profile probe was retired entirely in favour of a pure-Python source-RPU parser that does HTTP range requests instead of spawning ffmpeg, removing this class of stuck-subprocess failure from the DV path altogether.
- **`MagicMock/` directory leak** in unit test runs: `_archive_ffmpeg_log` was passing a mocked `xbmcvfs.translatePath()` return value straight to `os.makedirs`, creating a literal `"MagicMock"` directory in cwd. Now isinstance-checks the candidate before accepting it.
- **fmp4 segments could be served before fully written**—the old `_segment_complete` could mistake a stale prior-generation `seg_n+1` for a current-generation completeness signal and return True while the new `seg_n` was still being written. Fixed by the per-generation mtime check (see Changed).
- **`_clear_kodi_playback_state` no longer runs during active playback**—avoids contention with Kodi's own `MyVideos131.db` / `Textures13.db` vacuum, which was occasionally freezing the decoder during database-heavy sessions.

**Security**
- Bumped `pytest` dev dependency to `>=9.0.3,<10` for [CVE-2025-71176](https://github.com/advisories/GHSA-6w46-j5rx-g56g) (insecure permissions on `/tmp/pytest-of-<user>` allowing local DoS or privilege escalation on shared UNIX hosts). Dev-only dependency; no runtime impact on Kodi installations.

---

## [0.6.21][] — 2026-04-13

> **Two `submit_nzb` lifecycle fixes.** The addon now tells nzbdav to cancel an in-flight job when it gives up on a download, so re-submitting the same NZB doesn't get blocked by stale duplicates. And when nzbdav rejects a submit, the dialog now shows the actual server message instead of a generic "check your settings" string.

**Fixed**
- Stale jobs in nzbdav's queue after the addon gives up. When `_poll_until_ready` gave up—download timeout, user-cancelled the resolve dialog, max poll iterations, or Kodi shutdown—it left the job sitting in nzbdav's queue indefinitely. The next attempt to play the same NZB would then hit nzbdav's duplicate-rejection path with HTTP 500. The addon now calls a new `cancel_job(nzo_id)` helper on every Group A exit path that issues a SABnzbd-compatible `mode=queue&name=delete` with a 3-second timeout, so the next submit lands on a clean queue. Group B paths (nzbdav itself reporting Failed/Completed) and any race where the job moves to history between polls deliberately leave history entries alone so users can still inspect what nzbdav reported in the web UI. (Audit finding L1.)
- Generic dialog on submit failures hiding nzbdav's real error message. `submit_nzb` used to catch every error class (HTTPError, URLError, JSONDecodeError, anything else) the same way and return a bare `None`; the resolver's retry loop then attempted 3 submits before showing a generic "check nzbdav URL and API key" dialog. The function now catches `HTTPError` specifically, captures the response body via `e.read()` (HTML-stripped and whitespace-collapsed), and returns a `(None, {"status", "message"})` tuple. The retry loop classifies the error: HTTP 408/502/503/504 still retry as before (they're classically transient gateway issues—408 is RFC 9110's "request timeout, please retry"), but HTTP 4xx and HTTP 500/501 short-circuit immediately and surface nzbdav's actual response message—retrying nzbdav's "duplicate" rejection won't make it not a duplicate. Connection errors and JSON decode failures continue to retry exactly as before.

---

## [0.6.20][] — 2026-04-13

> **Two resolve-loop fixes.** Kodi's UI no longer briefly freezes during resolve polling when nzbdav is momentarily unreachable, and an invalid WebDAV password now surfaces as the "Authentication failed" dialog within a poll iteration instead of being silently masked until the download timeout fires.

**Fixed**
- Brief UI freeze during resolve polling. The WebDAV retry delay used `time.sleep()` on Kodi's main thread, locking the UI and delaying shutdown. It now uses `xbmc.Monitor().waitForAbort()`, which yields to the Kodi event loop and unwinds immediately on shutdown. (Audit finding C4.)
- Silent retry loop when WebDAV credentials are wrong. When nzbdav's queue and history APIs both returned no data, the addon probed the WebDAV server using the movie's human-readable title as a filename—which always returned 404, so an invalid-credentials failure never surfaced as the "Authentication failed" dialog and the resolve spinner would just run until the download timeout. The probe now HEADs the WebDAV content root, so a bad password produces the auth dialog within one poll iteration. Server 5xx and network-outage probes also now return accurate error codes in the logs, though those paths remain log-only in the resolver—adding dialogs for them is a separate follow-up. (Audit finding C3.)

---

## [0.6.19][] — 2026-04-12

> **Documentation refresh.** Nothing user-visible. The README finally catches up with how the stream proxy has actually worked since v0.6.14.

**Changed**
- Rewrote the README's stream-proxy section to describe the three real code paths (direct MP4, virtual faststart, MKV pass-through with zero-fill recovery). The old copy still talked about MP4-only remuxing, which stopped being the full story four releases ago.

**Fixed**
- Silenced pylint `W0201` on `self.close_connection = True` assignments in `stream_proxy.py`. `close_connection` is a real `BaseHTTPRequestHandler` attribute initialized by the parent class, but pylint's static analysis couldn't see it, so CI was failing on two false positives.

---

## [0.6.18][] — 2026-04-12

> **Big MKVs now play, seek, and recover from bad Usenet articles—without ffmpeg in the loop.** Pass-through is finally the default on 32-bit Kodi, which gives you native scrubbing through the source file's real Cues plus v0.6.15's zero-fill recovery on missing articles. If huge remuxes ever felt fragile, this is the release you want.

**Changed**
- **`force_remux_threshold_mb` default flipped from `4096` to `0`.** Live testing on 32-bit CoreELEC confirmed the pass-through path handles 12+ GB MKVs fine and gives strictly more features than force-remux: native user seeking via real MKV Cues, zero-fill recovery on missing Usenet articles, and zero ffmpeg CPU overhead. Set the threshold to a non-zero MB value to restore v0.6.16 behaviour if you need it.
- Pass-through responses now send `Connection: close` and set `close_connection = True` on the handler, so stale handler threads unwind immediately when Kodi reconnects instead of lingering with multi-megabyte TCP buffers and a live upstream HTTP response.

**Fixed**
- `MemoryError` in the pass-through proxy's upstream read loop on 32-bit Python. Kodi's `CFileCache` alone can reserve around 1.5 GB (`cachemembuffersize × readbufferfactor`), leaving very little headroom in Python's 32-bit heap; a 1 MB read chunk was tipping a fragmented heap over. Read chunk is now 64 KB and `MemoryError` is explicitly caught.
- `_clear_kodi_playback_state()` DB cleanup is skipped when a video is already playing, avoiding contention with Kodi's internal `MyVideos131.db` / `Textures13.db` vacuum which could otherwise freeze the decoder mid-playback.

---

## [0.6.17][] — 2026-04-12

> **Kill the zombie.** Fixes a nasty bug where a stalled playback would leave an ffmpeg remux process behind, so the next time you hit Play the addon hung with `Playback never started after 70 s`. Restarts just work again.

**Fixed**
- Zombie ffmpeg remux lingering after a Kodi playback stall (for example, when Kodi's automatic DB vacuum froze the decoder for 10+ seconds). Kodi would stop consuming bytes without firing `onPlayBackStopped`, so ffmpeg kept writing into a dead TCP socket forever.
- Prior stream sessions are now torn down on every new `prepare_stream` call, and the remux socket has a 60 s write timeout so stuck writes always unwind and stop ffmpeg.
- `NzbdavPlayer.onPlayBackStopped` / `onPlayBackEnded` hooks clear active proxy sessions immediately on clean stops.

---

## [0.6.16][] — 2026-04-12

> **First attempt at fixing huge MKVs on 32-bit Kodi.** Force-remuxes anything over 4 GB through ffmpeg so Kodi never sees an overflowing Content-Length. **Superseded by v0.6.18**—the real root cause turned out to be elsewhere (already fixed in v0.6.14). The setting is still available if your platform needs it.

**Added**
- New setting **"Force ffmpeg remux above (MB)"** (default `4096`, `0` turns it off) to force-remux large non-MP4 files through ffmpeg.
- Subtitles are now copied verbatim when remuxing MKV sources, so PGS/DVD/HDMV bitmap subs (which can't be re-encoded to SRT) no longer make the remux fail.

**Fixed**
- "Open - Unhandled exception" on >4 GB MKV files on 32-bit Kodi builds (Amlogic CoreELEC and similar).

---

## [0.6.15][] — 2026-04-12

> **Your stream no longer dies on a single bad Usenet article.** The proxy probes forward to find a readable offset, fills the gap with zeros, and keeps playing. Retries for up to 30 seconds in case the backend is just briefly unhappy.

**Added**
- **Stream proxy zero-fill recovery.** The pass-through proxy now survives mid-playback upstream failures (missing Usenet articles, brief nzbdav restarts) by probing forward to find a readable offset, zero-filling the gap, and resuming the stream. No more black screen or "Playback failed" dialog on a single bad article.
- Recovery uses retry-with-backoff up to 30 s so transient upstream unavailability gets a chance to come back before the region is declared unrecoverable.

---

## [0.6.14][] — 2026-04-12

> **Fixes "Playback failed to start" on MKV files** by routing every format through the local stream proxy. Kodi no longer pokes the WebDAV server directly, which was triggering a PROPFIND cascade that broke playback on some setups.

**Fixed**
- MKV playback failing with `Playback failed to start` / `Unhandled exception`. All file types now route through the local stream proxy so Kodi never talks to the WebDAV server directly, avoiding a PROPFIND parent-directory scan that cascaded into an Open failure.
- `tmdb_id` is now forwarded in the TMDBHelper `play_movie` template so the replay-bookmark cleanup actually matches movie entries.

---

## [0.6.13][] — 2026-04-12

> **NZB submit timeout is now configurable.** Large NZBs can take longer than 15 seconds for nzbdav to parse; the default is now 30 seconds and you can tune it in settings.

**Added**
- Configurable NZB submit timeout in **Advanced → Polling** (default `30 s`, was a hardcoded `15 s`).

---

## [0.6.12][] — 2026-04-12

> **Fixes "Playback failed to start" when you replay the same NZB.** Kodi was auto-resuming from stale bookmarks on plugin URLs; those are now wiped before each play.

**Fixed**
- Replay of the same NZB failing with `Playback failed to start`. Kodi's stale bookmarks, settings, and streamdetails are now cleared before each play so auto-resume doesn't misfire on plugin URLs.

---

## [0.6.11][] — 2026-04-12

> **Error messages stop getting truncated.** NZBHydra failures and invalid responses pop up in proper modal dialogs with the full text, and duplicate results across indexers stay visible instead of being merged.

**Changed**
- Preserve full modal error dialog text where Kodi's `Dialog` API allows it (no silent truncation).
- Duplicate NZB results from multiple indexers are kept visible instead of being merged.

**Fixed**
- NZBHydra outages and invalid responses are now surfaced in modal dialogs instead of being silently swallowed.

---

## [0.6.10][] — 2026-04-12

> **Every playback failure gets a real dialog now.** Toast notifications were too easy to miss, especially for late failures like missing articles or auth rejection mid-stream.

**Added**
- Modal error dialog on every playback failure (replaces toast notifications).
- Detection for post-resolve stream crashes (missing articles, auth rejection) with matching error dialog.

**Fixed**
- Video playlist is now cleared on stream failure to prevent a TMDBHelper retry loop.

---

## [0.6.9][] — 2026-04-12

> **Duplicate results from multiple indexers collapse into one row.** Also, the **Max results** setting actually limits NZBHydra2 queries now—it was previously hardcoded to 100.

**Added**
- Identical NZBs from multiple indexers (same title + size) are deduplicated and shown with **"Multiple"** as the indexer label.

**Fixed**
- The configured **Max results** limit is now sent to the NZBHydra2 API (was previously hardcoded to `100`).

---

## [0.6.8][] — 2026-04-12

> **Fixes playback failing because Kodi was mangling the auth header.** URL-encoded `=` characters in pipe-syntax auth were being eaten. Download failures also get a modal dialog instead of a toast now.

**Added**
- Download failures are shown in a modal dialog instead of a toast notification.

**Fixed**
- Playback failing due to URL-encoded `=` in the auth header (Kodi pipe syntax).
- Video playlist is cleared on resolve failure to prevent a Kodi retry loop.

---

## [0.6.7][] — 2026-04-10

> **Internal cleanup.** No user-visible changes.

**Fixed**
- Pylint `W0621`: removed a redundant `import os` in `_serve_temp_faststart`.

---

## [0.6.6][] — 2026-04-10

> **Security hardening.** API keys and auth credentials are now redacted from debug logs, and the stream proxy rejects non-HTTP URLs. Includes several internal cleanups to clear code-scanning alerts.

**Added**
- Validate URL scheme in the stream proxy to reject non-HTTP URLs.
- Localized "no video file found" notification string.

**Changed**
- Redact API keys and auth credentials from debug logs.
- Reuse the shared notification helper (removed duplicated logic).
- Reduced `_serve_remux` complexity by extracting seek and faststart helpers.
- Truncated server failure messages to 80 chars for the TV UI.

**Fixed**
- All GitHub code-scanning alerts (complexity, indentation, broad-except).

---

## [0.6.5][] — 2026-04-10

> **The addon actually tells you when something goes wrong.** Download failures, missing video files, stream errors—all surfaced to the user instead of silently eaten. Also fixes a playback freeze when ffmpeg's stderr buffer filled up.

**Added**
- Show nzbdav failure reason to the user when a download fails.
- Notify the user when the download completes but no video file is found on WebDAV.
- Show stream errors to the user instead of silently swallowing them.

**Fixed**
- Playback freeze caused by ffmpeg's stderr pipe buffer filling up.

---

## [0.6.2][] — 2026-04-10

> **Flaky test fix.** No user-visible changes.

**Fixed**
- Flaky cache eviction test due to non-deterministic file sizes.

---

## [0.6.1][] — 2026-04-10

> **Internal cleanup.** No user-visible changes.

**Changed**
- Narrowed broad `except` handlers to specific exception types in the stream proxy.
- Removed an unnecessary `pylint: disable` comment in the MP4 parser.

---

## [0.6.0][] — 2026-04-07

> **A huge one.** MP4 files now get native Kodi seeking, pause, and Dolby Vision support via a **pure-Python proxy that rewrites the MP4's internal chunk offsets on the fly**—no ffmpeg re-encode. Files over 4 GB work too. There's a three-tier fallback if the fast path fails, and a new "container" column in the results list makes MP4 vs MKV obvious at a glance.

**Added**
- **Pure-Python MP4 moov-relocation proxy** for native seeking, pause, and Dolby Vision support.
  - Parses the `moov` atom from the remote MP4 via HTTP range requests and rewrites `stco` / `co64` chunk offsets in place.
  - Serves a virtual faststart MP4 (moov-before-mdat) with `Accept-Ranges: bytes`.
  - **Three-tier fallback:** virtual faststart → temp-file faststart → MKV remux.
  - Direct redirect for MP4s that are already faststart (skips the proxy entirely).
  - LRU byte cache for WebDAV range-request coalescing.
  - `co64` support (64-bit chunk offsets) for files >4 GB.
  - `moov` location computed from `mdat` size instead of blind tail probing.
  - Single streaming connection per seek instead of per-chunk requests.
- Container column in the NZB results list (MKV green, MP4 red).

**Changed**
- Removed unused HLS segment endpoints.

**Fixed**
- Zombie ffmpeg from the duration probe eating 100% CPU.
- MKV duration via `-metadata DURATION=` for a correct progress bar.

---

## [0.5.0][] — 2026-04-06

> **Settings are simpler.** The WebDAV URL field is gone (it defaults to the nzbdav URL automatically), and release-group fields became proper multi-select dialogs with 93 known groups pre-loaded. The TMDBHelper installer no longer prompts—it just installs.

**Added**
- 93 known release groups with curated preferred / excluded defaults.
- Handler-level tests for `HEAD` and `GET` responses.

**Changed**
- Simplified the player installer to TMDBHelper-only (no multi-select dialog).
- Removed the WebDAV URL setting (now defaults to the nzbdav URL automatically).
- Replaced release-group text fields with multiselect dialogs.
- Extracted `_embed_auth_in_url` helper to DRY auth credential embedding.
- Removed duplicate server attribute initialization.
- Narrowed exception handling in the seek-kill block to `OSError`.

**Fixed**
- Continuation requests were restarting ffmpeg from byte 0 instead of resuming.
- `_validate_url` crash when the URL is `None`.

---

## [0.4.3][] — 2026-04-06

> **First cut of the stream proxy.** MP4 files get remuxed to MKV on the fly via ffmpeg to work around a 32-bit Kodi `CFileCache` bug, subtitles are converted from `mov_text` to SRT, and seeking works with a real progress bar. The proxy now lives in the background service, so it survives script exit and can auto-recover on playback failure.

**Added**
- **On-the-fly MP4 → MKV remux** via ffmpeg (works around a 32-bit Kodi `CFileCache` bug with large MP4 moov atoms).
- Subtitle conversion (`mov_text` → SRT) with a toggleable setting.
- Byte-range seeking with a duration probe and progress-bar support.
- Background service for playback auto-recovery with retry.
- Helpful error messages on playback failure.

**Changed**
- Moved the stream proxy into the background service so it survives script exit.

**Fixed**
- "Playback failed" dialog caused by `setResolvedUrl(False)`.
- All GitHub code-scanning alerts (pylint, bandit, CodeQL).

---

## [0.4.1][] — 2026-04-06

> **Security review fixes.** Addressed HIGH/MEDIUM findings from code review. No user-visible behaviour changes.

**Fixed**
- Addressed HIGH/MEDIUM findings from code review.

---

## [0.4.0][] — 2026-04-06

> **Spot instant plays at a glance.** NZBs that are already downloaded in nzbdav now get a lightning-bolt indicator in the results list. Also silences some noisy log spam when you stop playback.

**Added**
- Lightning-bolt indicator for NZBs that are already downloaded in nzbdav history.

**Fixed**
- Suppressed `BrokenPipeError` log spam when stopping playback.

---

## [0.3.0][] — 2026-04-05

> **WebDAV streaming works reliably on CoreELEC** via an MP4 faststart proxy. Adds Test Connection buttons for NZBHydra2 and nzbdav in settings, skips re-downloading NZBs that are already complete, and TV show search finally uses IMDb ID so it finds the right show every time.

**Added**
- WebDAV streaming on CoreELEC via an MP4 faststart proxy.
- **Test Connection** buttons for NZBHydra2 and nzbdav in settings.
- LRU cache eviction when the search cache exceeds the 50 MB limit.
- Detailed progress logging during search stages.
- Thread-safety lock on stream proxy context assignment.
- Max-iterations safeguard on the resolve poll loop.

**Changed**
- Route all formats through the local proxy to fix stale-handle playback.
- Skip re-downloading if the NZB is already complete in nzbdav history.
- Retry NZB submission up to 3 times on transient failure.
- TV show searches now use IMDb ID instead of title-only text search.
- URL-encode WebDAV folder paths and auth header values.
- Surface NZBHydra search errors to the user with clear messages.
- Harden PROPFIND XML parsing against malformed responses.

**Fixed**
- Filter count / "show all" prompt when everything was filtered out.

---

## [0.2.0][] — 2026-04-05

> **Kodi localization support.** The addon UI and settings labels are now driven through Kodi's standard string system, so translations are possible.

**Added**
- Kodi localization support for the addon UI and settings labels.
- GitHub community health files and repository best-practice coverage tests.

**Fixed**
- Enum settings labels so the sort-order dropdown renders localized text in Kodi.
- Hardened numeric setting parsing to avoid filter/search regressions.

---

## [0.1.0][] — 2026-04-05

> **Initial release.** Search NZBHydra2, submit to nzbdav, stream via WebDAV—all wrapped in a TMDBHelper player.

**Added**
- NZBHydra2 search integration (movie + TV).
- nzbdav submission and WebDAV streaming.
- TMDBHelper player integration.
- PTT-based quality filtering (resolution, HDR, audio, codec, language).
- Custom full-screen results dialog with color-coded labels.
- Keyword and release-group filters.
- Relevance-based sorting.
- Search result caching.
- Auto-select best match mode.
- Playback monitoring with retry.

---

[Unreleased]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v2.0.0-rc.1...main
[2.0.0-rc.1]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v2.0.0-beta.3...v2.0.0-rc.1
[2.0.0-beta.3]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v2.0.0-beta.2...v2.0.0-beta.3
[2.0.0-beta.2]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v2.0.0-beta.1...v2.0.0-beta.2
[2.0.0-beta.1]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.2.3...v2.0.0-beta.1
[1.2.3]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.2.2...v1.2.3
[1.2.2]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.2.1...v1.2.2
[1.2.1]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.0.9...v1.1.0
[1.0.9]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.0.8...v1.0.9
[1.0.8]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.0.7...v1.0.8
[1.0.7]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.0.6...v1.0.7
[1.0.6]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/compare/v1.0.5...v1.0.6
[1.0.5]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v1.0.5
[1.0.4]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v1.0.4
[1.0.3]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v1.0.3
[1.0.2]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v1.0.2
[1.0.1]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v1.0.1
[1.0.0-pre-alpha]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v1.0.0-pre-alpha
[0.6.21]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.21
[0.6.20]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.20
[0.6.19]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.19
[0.6.18]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.18
[0.6.17]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.17
[0.6.16]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.16
[0.6.15]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.15
[0.6.14]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.14
[0.6.13]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.13
[0.6.12]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.12
[0.6.11]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.11
[0.6.10]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.10
[0.6.9]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.9
[0.6.8]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.8
[0.6.7]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.7
[0.6.6]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.6
[0.6.5]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.5
[0.6.2]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.2
[0.6.1]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.1
[0.6.0]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.6.0
[0.5.0]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.5.0
[0.4.3]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.4.3
[0.4.1]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.4.1
[0.4.0]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.4.0
[0.3.0]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.3.0
[0.2.0]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.2.0
[0.1.0]: https://github.com/Appz4Fun/NeNeTeePee-Stream-Kodi/releases/tag/v0.1.0
