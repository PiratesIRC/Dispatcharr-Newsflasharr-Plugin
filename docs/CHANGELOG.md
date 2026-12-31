# Changelog

## 1.26.3652115 (2026-12-31)

### Removed

- The anonymous usage counts, added in 1.26.2832058 and on by default, are gone: the code that sent them, the Share anonymous usage counts setting, and the README section about them. The plugin now connects only to the notification destinations you configure. The old folder /data/plugin_stats/newsflasharr/ is no longer used and can be deleted.

### Changed

- The minimum Dispatcharr version is now 0.34.0. It was 0.20.0. If you run an older Dispatcharr, you will not be offered this version; to stop the counts there, untick Share anonymous usage counts in the settings of the version you have.

## 1.26.3461401 (2026-12-12)

### Added

- A third event kind, `clear`, for a plugin that wants to close an alert without a message. It removes the on-screen ticker banner if the alert was routed to the ticker, and is sent to no other channel. A clear for an alert that had no banner is recorded in the ledger as `cleared`. Existing `event` and `resolve` behaviour is unchanged.

## 1.26.3390116 (2026-12-05)

### Fixed

- The ticker Output Profile now keeps subtitle tracks. Channels that carry subtitles as a separate DVB subtitle or teletext track, as UK channels do, lost them on any device using the ticker, because the profile kept only the video and the first audio track. The tracks are now copied through unchanged, and a channel with no subtitle track still plays. US closed captions travel inside the video and were never affected. Paste the new parameters from the user guide into the Output Profile; the change takes effect on the next channel start.
- The ticker Output Profile no longer requires an audio track. A channel with no audio made ffmpeg refuse to start, and the player waited with no picture.

## 1.26.3241141 (2026-11-20)

### Changed

- On Dispatcharr 0.34 and later the settings page is grouped into collapsible sections, Default channels and Extra events are pick lists, and the routing rules are a table with one row per rule. Saved rules that a table cannot hold stay in the JSON text box, with a note naming the rule. Your existing settings carry over; Dispatcharr 0.33 and earlier show the settings page as before.
- plugin.json declares manifest_version 1 and the outbound_network and filesystem_write capabilities. Dispatcharr asks you to confirm the capabilities the first time the plugin is enabled.

## 1.26.2832058 (2026-10-10)

### Added

- Anonymous usage counts: a new setting, Share anonymous usage counts, on by default, sends this plugin's Newsflashes Sent total (notifications delivered) and a random install id to the plugin author's counter at plugin-stats.dpas.workers.dev, at most once an hour after a successful send, or ten minutes after the last successful send when a notification has just been delivered. Untick it to stop; this install's figures are then deleted from the server. Details: README, Anonymous usage counts.

### Changed

- The README and user guide now name this one HTTPS request and the /data/plugin_stats/newsflasharr/ folder; they previously said the plugin's only outbound connections were your notification destinations.

## 1.26.2821932 (2026-10-09)

### Added

- **The Apprise channel can send a login.** Two new optional settings,
  `apprise_username` and `apprise_password`, are sent as HTTP Basic auth to
  the Apprise API, which version 2.0 can require on `/notify/<key>`. Leave
  both blank for a server with no login; the request is then unchanged. If
  only one is set, or the username contains a colon, nothing is sent and
  Validate Settings names the two settings.

### Changed

- Authorization header values are now masked in failure text whatever their
  length, on every channel.

## 1.26.2551036 (2026-09-12)

### Fixed

- **The ticker output profile now forces a keyframe every 60 frames
  (`-g 60 -forced-idr 1`), which fixes a black picture on every channel.**
  The profile re-encodes with `h264_nvenc` and set no keyframe interval, so
  the encoder emitted almost none. Measured on one channel, same session and
  minute: the untouched passthrough carried 9 sequence parameter sets, 9
  picture parameter sets and 9 keyframes in a 12 second capture, while this
  profile carried exactly one of each, followed by 161 non-keyframe slices.
  A viewer joining after that single keyframe had left the output buffer
  never received the parameter sets a decoder needs to start, so the picture
  stayed black indefinitely while audio and bytes kept arriving. The decoder
  reported `Could not find codec parameters for stream 0 ... unspecified
  size`, then `non-existing PPS 0 referenced` 638 times, and stopped at
  `Decode error rate 0.914634 exceeds maximum 0.666667`.

  `-forced-idr 1` is required alongside `-g`: `h264_nvenc` defaults it to
  false, and a plain I-frame does not reset the decoder of a client that
  joined mid-stream. Only the profiles that re-encode were affected; the
  passthrough profiles copy the video, so the source's own keyframes ride
  through and they never showed this.

  60 frames is 1.0 second at 60 fps and 2.4 seconds at 25 fps, so the worst
  case is a short wait at tune-in rather than a black screen. The reference
  parameters block in the user guide was updated to match.

## 1.26.2481646 (September 5, 2026)

**A seventh delivery channel, and a pass over everything the plugin says to
you.** Two things in one release, because the channel has been finished and
running on one installation for a while and the corrections were found while
reviewing it.

### The Connect channel

Newsflasharr can now deliver through a **Dispatcharr Connect Integration**.
Dispatcharr has its own Connect page where you create webhook Integrations, each
holding a URL and any headers it needs. Type the exact name of one into the new
**Dispatcharr Connect Integration** setting and Newsflasharr posts its
notifications through that row, reusing the address and headers you already
configured there.

It reads that row and never changes it. It creates nothing, edits nothing, and
deletes nothing on the Connect page.

Four things about it are worth knowing before you rely on it, and each has
already been mistaken for a fault:

- **The Integration must be of type webhook.** Dispatcharr also has a script
  type, which runs a local script instead of posting to a URL. Newsflasharr
  never runs a script. If the name you typed belongs to a script Integration,
  the channel reports that it cannot be used and sends nothing.
- **The name must match exactly**, and it is looked up live against
  Dispatcharr rather than stored here. Renaming that row stops delivery.
- **These deliveries do not appear on the Connect page's own Logs tab.**
  Dispatcharr logs only deliveries belonging to its own system events, and a
  Newsflasharr notification is not one of those. Look in Show status instead.
- **An address carrying a username or password is refused**, rather than used
  with the credential stripped out, because a credential in a URL ends up in
  error messages.

### Corrections to what the plugin tells you

Fourteen statements the plugin or its guide made were wrong. The ones you are
most likely to have hit:

- **Every action output file named a location it was often not at.** Each file
  opens with a line saying where it is. That line always said
  `/config/newsflasharr/`, which is only where the file goes if your
  installation mounts a host directory there. On a stock Dispatcharr image it
  goes to `/data/newsflasharr/readouts/` instead, so the line pointed at a file
  that does not exist. It now names the file you are actually holding, and says
  which of the two places it went to and why.
- **Show status left its own problems out of its output file.** That file
  exists to carry what the small pop-up cannot, and for the one action you open
  during an outage it carried a sentence cut off in the middle. It now lists
  every problem in full.
- **Ages were printed as raw seconds.** A stalled collector reported
  `1001740s old`. It now reads `11d 14h`, and so do the queue age, the
  hostname cache age and the rest.
- **Validate settings reported a Connect Integration you had just switched on
  as still switched off**, in red, for up to five minutes. It re-reads
  Dispatcharr precisely so that fixing a row and checking works, and it was
  discarding the answer. The same fault also reported one unusable Integration
  twice in one output.
- **A typo in the Integration name made the plugin re-query Dispatcharr every
  five seconds, indefinitely.** Measured at twelve database queries a minute
  against one for a name that matches. A name that matches nothing is now
  remembered for thirty seconds.
- **A header whose name ended in a line break was accepted and then failed at
  send time**, quoting itself into the delivery record, instead of being
  refused up front like every other unusable header.

### Smaller corrections you may notice

The **Banner appearance** heading said it governed four settings and governs
five. The **Routing** heading said the same thing twice. The **Start here**
panel listed six of the seven channel names you can type into Default channels
and left out `ticker`, while the test button's own text told you to use it. The
user guide said a critical alert always bypasses quiet hours, which is the
default of a setting you can turn off, not a rule. Six settings and two buttons
were documented nowhere and now are, including **Flush held notifications** and
the whole Noise control group.

Button colour now means one thing each: blue reads and reports, cyan sends
something out, orange moves real traffic. Nothing is red, because nothing this
plugin does deletes anything of yours.

Nothing here changes how notifications are routed or delivered, and there is
nothing to reconfigure after upgrading.

## 1.26.2241159 (August 12, 2026)

**Documentation corrections for the on-screen ticker.** No code changed in this
release. The user guide printed a reference copy of the Output Profile
parameters that was two releases out of date: it still showed the fixed 5 Mbit/s
encoder and the stream examination limits that were both removed in
1.26.2221153, so anyone pasting it reproduced the picture problems that release
fixed. It also stopped short of the final line, without which the profile fails
at stream start. The block now matches what the Ticker filter button prints, and
a test keeps the two in step.

The guide also now documents the **Banner picture quality** setting, which was
added in 1.26.2221153 and explained nowhere, and records that an Output Profile
you pasted earlier keeps the banner position it was pasted with. If your banner
draws somewhere you did not choose, that is the first thing to check.

## 1.26.2231926 (August 11, 2026)

**Validate settings now names which setting turned each Dispatcharr event on.**
Newsflasharr can notify you about Dispatcharr's own system events, and you
choose them with four checkboxes plus an "Extra events (advanced)" box for
anything the checkboxes do not cover. Validate settings used to report only the
combined result, for example "4 subscribed". That is enough to tell you how many
events are active and nothing about where they came from, so if the contents of
the advanced box were lost you would not notice: the total still looked
reasonable because a checkbox was supplying events of its own.

Validate settings now prints a second line naming each control and what it
contributed, like this:

    'Notify on channel errors/failovers' -> 2 (channel_error, channel_failover); 'Extra events (advanced)' -> 0

A checkbox appears only when it is switched on, because you can already see the
checkboxes in the settings form. The advanced box is always shown, including
when it is empty, because it is the one control whose contents can disappear
without leaving anything to see. A zero next to it means it is empty.

Nothing to configure, and nothing changes about which events you receive. If you
do not use Dispatcharr system events at all, validate settings stays silent about
them exactly as before.

## 1.26.2221153 (August 10, 2026)

**The on-screen ticker was degrading the picture it draws on. This fixes it, and
adds a setting to control the trade.** If you use the banner overlay, every
channel that passed through it was re-encoded at a fixed 5 Mbit/s with no quality
target. Sources commonly arrive at about that rate already, so the overlay was
producing a second-generation encode at the first generation's bitrate. The
result was visible: blocky picture, stuttering, and in the worst cases a channel
that played correctly with the overlay switched off and badly with it on.

The encoder now aims at a picture quality target with a ceiling, rather than at
a fixed bitrate. A new setting, **Banner picture quality**, chooses the trade
between picture and bandwidth. See the user guide for what the three levels mean
and how to pick one.

A second, separate fault was fixed at the same time. The overlay told ffmpeg not
to spend any time examining the incoming stream before decoding it. A decoder
given no time to work out what it is receiving has nothing to decode against,
and it logged decode errors on streams that were arriving perfectly normally.
Those limits are now simply absent, which measured faster to first picture than
either the old setting or a larger one.

**If you already have an output profile for the banner, re-paste it.** Click the
plugin's Ticker filter button, copy what it prints, and paste it over your
profile's parameters, then restart the stream. Nothing updates a profile you
created earlier on its own.

## 1.26.2191208 (August 7, 2026)

**Action output files now work on a stock Dispatcharr installation.** Every
action writes its complete output to a file, because the pop-up toast is
clipped at roughly 280 characters from the middle and cannot show a long
result. That file was always written to `/config/newsflasharr/`, which only
works if your installation mounts a host directory at `/config`. In the stock
image `/config` is owned by root, so the plugin could not write there, and
every action reported `[readout file NOT written: PermissionError/EACCES]`
and produced no file at all. Validate settings was the worst affected, because
its output is far longer than a toast can hold, so there was no way to read it.

The plugin now falls back to `/data/newsflasharr/readouts/<action>.txt`, on the
volume it already uses for its queue, and the card names whichever path it
actually used. Nothing to configure. An installation that does mount `/config`
keeps writing there, so a file you could already open from the host stays where
it was.

Reported by a user. Delivery was never affected by this: notifications were
sent normally throughout, and only the output files were missing.

## 1.26.2171427 (August 5, 2026)

**Show status now lists which plugins send you reports.** One `report sources:`
line names every plugin that has delivered a report through Newsflasharr, with
how long ago its most recent one arrived. The list comes from Newsflasharr's own
record of what it has delivered, so a plugin appears as soon as it sends its
first report and there is nothing to add to any setting.

Where a calling plugin publishes a count of the reports it has written, that
count is shown beside it. The file is
`/data/<source>/report_count.json`, containing `{"reports_built": N}`, and
`docs/API.md` section 8 documents it for plugin authors. A plugin that publishes
no such count is still listed, just without a number, because printing zero for
it would say it has published nothing when the truth is that it publishes no
counter.

Treat that number as a floor rather than an exact total, which is why the
readout repeats the caveat underneath it. It counts reports written rather than
emails delivered, so it still rises while notifications are switched off. Its
writer does not lock the file, so two reports finishing in the same instant can
lose one. It is not stored in a database, so it restarts if that plugin's data
directory is cleared, and it counts only from the day that plugin started
publishing it rather than over its whole history.

**The line is informational and never turns the plugin card red.** Deciding that
a report is overdue remains the job of the report absence check and Validate
settings, judged against the cadence you configured. Two separate places making
that call would be two places that can disagree.

## 1.26.2142011 (August 2, 2026)

**The action output files are no longer readable by other users on the host.**
Files such as `show_redaction.txt` and `validate_settings.txt` print the list
of provider hostnames derived from your own electronic programme guide sources
and accounts, and each says so in its own header. They were being written with
mode 0644, which let any other user on the machine read them.

They are now left at 0600, the mode they are created with. The wider mode had
been set only for cosmetic consistency with another plugin's files in the same
directory, and the note that set it recorded that the narrower mode had already
been measured not to break reading the file from Windows. So it bought nothing.

Found by CodeQL when this plugin was submitted to the Dispatcharr Plugin Hub,
and confirmed by measuring the mode inside a running container before and after.

## 1.26.2141913 (August 2, 2026)

First release.

Newsflasharr is a central notification service for Dispatcharr plugins. A
calling plugin makes one call, and this plugin owns everything after it:
routing, deduplication, storm throttling, quiet hours, retry, and delivery to
Discord, a generic webhook, ntfy, Apprise, email, or a banner drawn over live
video.

What it does, in the terms you will notice:

- **A caller makes one call and is finished.** It writes a small file and
  returns. The call never blocks and never raises, so a calling plugin is
  unaffected even when this one is not running.
- **Repeats collapse instead of flooding you.** The same alert arriving over
  and over becomes one message, then a summary when the window closes. An
  alert that gets worse breaks the window and is sent at once, so a warning
  can never swallow the critical that follows it.
- **Quiet hours, an hourly cap and per-channel retry** are configured once
  here rather than separately in every plugin.
- **Your provider hostnames are removed from outgoing messages**, using the
  electronic programme guide sources and accounts Dispatcharr already holds.
- **It is read-only on Dispatcharr.** It writes nothing outside its own
  directory, and it never creates or edits an output profile, a channel or a
  stream.
- **Every action writes its full output to a file**, because the pop-up in
  Dispatcharr holds only about 280 characters and trims from the middle.

Two things to know before relying on it:

- **Delivery is at-least-once per channel.** A duplicate is possible after a
  crash. That is a deliberate tradeoff, described in the caller API.
- **Email is the one channel where a successful send can still be a lie.** A
  mail server accepting a message says nothing about spam filtering. Check the
  inbox and the spam folder before trusting that channel.

Documentation is the [user guide](USER-GUIDE.md) for running it, the
[caller API](API.md) for sending events to it from your own plugin, and the
[developer guide](DEVELOPER-GUIDE.md) for working on it.

Versions before this one were builds that ran on a single installation and
were never published, so there is nothing anyone could have upgraded from.
