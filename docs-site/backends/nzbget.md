# Connect RustyGet or NZBGet

!!! note "Availability"
    The unified **Playback backend** section and StreamNZB support ship in
    Beta 2.0.0-beta.3. Stable 1.2.3 doesn't include them. It configures
    nzbdav and WebDAV under **Connection** and supports nzbdav only. The
    separate **RustyGet** and **NZBGet** choices are on `main` and ship in
    the release after 2.0.0-rc.1.

Both choices download the whole release first, then Kodi plays the finished file from a folder it can read. They differ in what the add-on asks the server to do.

| | RustyGet | NZBGet |
| --- | --- | --- |
| Server | [RustyGet](https://github.com/Appz4Fun/RustyGet) | [NZBGet](https://github.com/nzbgetcom/nzbget), nzbget-ng, or any server that speaks the same JSON-RPC API |
| How copies are sent | One `appendfleet` call with every copy of the release | One `append` call per NZB |
| Which copy downloads | The server tests the copies and starts the healthiest | Your pick; the others wait as Smart Duplicates backups |
| Indexer name | Job name, a `<meta type="indexer">` tag inside the NZB, and the `Indexer` parameter | The `Indexer` post-processing parameter only; the NZB is sent as downloaded |
| RPC methods used | Upstream methods plus `appendfleet` | `append`, `config`, `editqueue`, `history`, `listgroups`, `loadlog`, `status`, `version` |

```mermaid
flowchart TD
    A[You pick a release] --> B[Add-on fetches every copy's NZB]
    B --> C{Playback backend}
    C -->|RustyGet| D[One appendfleet call<br>with all copies]
    C -->|NZBGet| E[One append call<br>per NZB]
    D --> F{Server knows<br>appendfleet?}
    F -->|yes| G[Server tests the copies<br>and starts the healthiest]
    F -->|no| E
    E --> H[Your pick downloads,<br>backups wait as duplicates]
    G --> I[Kodi plays the finished file]
    H --> I
    classDef main fill:#1b1714,stroke:#cfa6f2,color:#f1eae2
    classDef other fill:#1b1714,stroke:#b3a79b,color:#f1eae2
    classDef done fill:#1b1714,stroke:#6cc9b4,color:#f1eae2
    class A,B,C,D,F,G main
    class E,H other
    class I done
```

The `append` call follows the [NZBGet API](https://nzbget.com/documentation/api/append/). NZBGet 21 and nzbget-ng take one argument fewer and ignore the `Indexer` parameter; the download itself is not affected.

## Upgrading from an earlier build

The choice that used to be called **NZBGet** is now **RustyGet**. Nothing needs changing after an update: a saved **NZBGet** choice shows as **RustyGet**, keeps its server address, credentials and completed folder, and behaves as before.

If your server is a stock NZBGet, set **Playback backend** to **NZBGet**. Both choices share the same server fields, so switching keeps what you entered. Leaving a stock server on **RustyGet** still works: the add-on notices the server has no `appendfleet` and sends one NZB at a time.

## Settings

The dropdown lists both:

![Playback backend choices: nzbdav / InfiniDysk, RustyGet, NZBGet, StreamNZB](../images/kodi/backend-choices.png)

With **RustyGet** selected:

![Example add-on settings with RustyGet selected](../images/kodi/backend-rustyget.png)

With **NZBGet** selected, the same server fields appear:

![Example add-on settings with NZBGet selected, view 1](../images/kodi/backend-nzbget.png)

![Example add-on settings with NZBGet selected, view 2](../images/kodi/backend-nzbget-02.png)

These are real Kodi screenshots from a test Kodi, using example values. See the [complete Playback backend settings](../settings/backend.md) for every option.

## Configure the add-on

1. Open **Playback backend** in the add-on settings.
2. Select **RustyGet** or **NZBGet**, whichever your server is.
3. Enter the **Server URL**, **Server username**, and **Server password**. These are the server's control address and control login.
4. Enter a **Category** if your server requires one.
5. Select **Test server connection**.
6. Enter the completed folder as Kodi sees it. Use a mounted local path or an SMB URL.
7. Select **Test Completed Folder**.
8. Configure a search provider on **Indexers**.
9. Save the settings and select a title through TMDBHelper.

The completed folder must expose the files that the server downloads. A path inside the server or its container might differ from the path Kodi can read.

With **RustyGet** selected, **Test server connection** also asks the server whether it knows `appendfleet`. If it doesn't, the test says so:

![Connection test: connected, but this server is not RustyGet](../images/backend-not-rustyget.png)

With **NZBGet** selected, the test only asks for the server's version.

## What you see while it downloads

With RustyGet, the add-on sends the copies in one request and the server reports how many are usable:

![Download dialog with RustyGet: nine NZBs sent in one request, then progress](../images/download-rustyget.gif)

With NZBGet, the add-on sends the same copies one call at a time and the dialog names NZBGet:

![Download dialog with NZBGet: nine NZBs sent one at a time, then progress](../images/download-nzbget.gif)

The add-on waits for downloading and processing to finish, then plays the completed video. Neither choice uses WebDAV or the local streaming proxy. See [RustyGet and NZBGet playback and download recovery](../features/nzbget-backend.md) for completed-folder mapping and Smart Duplicates behavior.

## Server projects

[RustyGet](https://github.com/Appz4Fun/RustyGet) has its own [documentation](https://appz4fun.github.io/RustyGet/). For NZBGet, use the [maintained NZBGet project](https://github.com/nzbgetcom/nzbget). Selecting a backend in Kodi doesn't install or configure either server.
