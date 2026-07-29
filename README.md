# goofy

A social media blocklist with a deliberately miserable off-switch.

Turning the block **on** takes one word. Turning it **off** takes about twelve
minutes of tedium that resets to the beginning if you make a single mistake.

```
block on       apply the blocklist (instant, free)
block off      lift it — only after The Game
block status   what's on
block check    audit each layer, testing behaviour rather than config
block add DOM  add a domain and re-apply
```

## The Game That Is Definitely Not A Waste Of Your Time

Five stages, back to back. **Any mistake sends you back to stage one** with a
60-second penalty. Timeouts count as mistakes. Pasting is caught by keystroke
timing. Ctrl-C gives up and leaves the block in place.

| # | Stage | What you do | Limit |
|---|---|---|---|
| 1 | The Mirror | Type a 48-character random string backwards | 4 min |
| 2 | The Chain | Hold a running total through 8 operations, each shown 5s then erased | 20s to answer |
| 3 | The Haystack | Count every instance of one letter in 420 letters of `OQCGDUB` | 5 min |
| 4 | The Vigil | 10 rounds: type a 5-letter code, 30s apart — you can't walk away | 15s each |
| 5 | The Confession | Type a sentence about your own weakness of will, exactly | 3 min |

A flawless run is 9–12 minutes and can never be faster than about five, because
the Vigil is dead time by design. Stage 1's alphabet omits `I`, `O`, `0` and `1`
so a failure is never the font's fault. Stage 3's letters are all round and
confusable so your eye slides past the one you're hunting.

The design goal is tedium, not difficulty — nothing here is clever, it's just
long enough that you'd rather go to bed. `python3 test_the_game.py` drives every
stage with a perfect player to prove they're winnable, and with a wrong answer to
prove they reject.

## How it blocks

Two layers, both driven from one `blocklist.txt`:

**`/etc/hosts`** — every app on the machine, on any network, VPN or not. Your
original file is backed up to `hosts.backup` on first run, and the entries live
between markers so nothing else in it is touched.

**A Firefox enterprise policy** — this is not optional decoration. Firefox ships
DNS-over-HTTPS enabled by default in some regions and then **never consults the OS
resolver**, so `/etc/hosts` is completely invisible to it. The policy disables DoH
and filters URLs. Without it, your blocklist simply does not apply to Firefox.

`urlblocks.txt` holds path-level patterns like `*://*.youtube.com/shorts/*`, for
blocking part of a site while leaving the rest working. This only works in the
Firefox layer — DNS can't do it, because a resolver is asked about a hostname and
never learns the path.

## Install

Requires Python 3.9+, macOS or Linux, and sudo (it edits `/etc/hosts`).

```bash
git clone https://github.com/<you>/goofy-social-media-blocker.git ~/goofy
cd ~/goofy
echo 'alias block="python3 $HOME/goofy/block.py"' >> ~/.zshrc
source ~/.zshrc
block on
```

Then quit Firefox **completely** (`Cmd-Q`, not just closing the window) and reopen
it — policies load only at startup.

Edit `blocklist.txt` to change what's blocked. It ships with the usual social
media suspects; `www.` and IPv6 variants are generated for you.

## What this does not do

Read this part.

**It is friction, not a lock.** `sudo nano /etc/hosts` undoes everything in ten
seconds, and importing the module and calling `install(without_block(...))`
directly skips the game outright. You are an admin on your own machine; any
block you can install you can remove. This is aimed at the 11pm reach for your
phone, not at a determined version of you. If you want it to actually bite: use a
non-admin account for daily work, or hand a Screen Time passcode to someone else.

The paste detection only checks keystroke timing, so a script that types with
human-ish delays defeats every stage except the Vigil, which just makes it wait.

**Config being right is not the same as it working.** These are separate claims
that fail independently, and conflating them is the easiest way to believe you're
protected when you aren't. `block check` therefore asks the OS resolver what a
blocked domain actually resolves to, rather than reading the file back to you.

The one thing it can't verify is Firefox — nothing in a shell can observe what a
GUI browser is really doing, so it says so instead of guessing.

**Single-page apps route around URL filters.** Firefox's `WebsiteFilter` honours
paths, but only fires on top-level document loads. Pasting a YouTube Shorts URL is
blocked; clicking a Short from inside YouTube is not, because that's client-side
routing with no document load. For partial-site blocking inside a web app, an
extension that hooks in-page navigation is the real answer.

**It's machine-local.** Your phone is untouched, and so is every other device.
Blocking a whole network is a different problem with its own set of traps —
IPv6 resolvers handed out by router advertisements, ISP gateways that accept a DNS
setting and silently ignore it — and it is deliberately out of scope here.

**Firefox updates silently remove the policy** on macOS, because self-updates wipe
files inside the app bundle. Re-run `block on` afterwards; `block check` will show
`NO` if it's happened.

## License

MIT
