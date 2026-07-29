#!/usr/bin/env python3
"""goofy — a system-wide website blocklist with a deliberately miserable off-switch.

    block on       apply the blocklist (instant, free)
    block off      lift the blocklist (only after The Game)
    block status   show whether the block is live
    block check    end-to-end audit of all three layers
    block add DOM  add a domain and re-apply

Blocking is done in /etc/hosts, so it applies to every browser and every app,
on any network, VPN or not.
"""

import json
import os
import random
import select
import shutil
import string
import subprocess
import sys
import tempfile
import termios
import time
import tty

HOSTS = "/etc/hosts"
BEGIN = "# >>> goofy blocklist >>>"
END = "# <<< goofy blocklist <<<"

HERE = os.path.dirname(os.path.abspath(__file__))
LISTFILE = os.path.join(HERE, "blocklist.txt")
URLFILE = os.path.join(HERE, "urlblocks.txt")
BACKUP = os.path.join(HERE, "hosts.backup")
GAME_NAME = "The Game That Is Definitely Not A Waste Of Your Time"

# Keystrokes arriving closer together than this are not human.
PASTE_GAP = 0.012

CONFESSION = (
    "I am unblocking a website out of pure weakness of will, "
    "and whatever is waiting for me there will not be worth what I just went through."
)

TAUNTS = [
    "Wrong. Back to the top.",
    "No. Start over.",
    "Incorrect. Everything resets.",
    "Nope. From the beginning.",
    "That was not it. Again, from stage one.",
]


# ----------------------------------------------------------------- typing gate

def _getch(deadline):
    """One character from stdin, or None if the deadline passes first."""
    if deadline is None:
        return sys.stdin.read(1)
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return None
    ready, _, _ = select.select([sys.stdin], [], [], remaining)
    if not ready:
        return None
    return sys.stdin.read(1)


def typed(label, deadline=None):
    """Read a line in raw mode.

    Returns (text, problem) where problem is None, "paste" or "timeout".
    Reading character by character lets us time the keystrokes, which is how
    pasting gets caught.
    """
    sys.stdout.write(label)
    sys.stdout.flush()

    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    chars, gaps, last, problem = [], [], None, None

    try:
        tty.setcbreak(fd)
        while True:
            ch = _getch(deadline)
            if ch is None or ch == "":
                problem = "timeout"
                break
            now = time.monotonic()
            if last is not None:
                gaps.append(now - last)
            last = now

            if ch in ("\r", "\n"):
                break
            if ch == "\x03":
                raise KeyboardInterrupt
            if ch in ("\x7f", "\b"):
                if chars:
                    chars.pop()
                    sys.stdout.write("\b \b")
                    sys.stdout.flush()
                continue
            if not ch.isprintable():
                continue

            chars.append(ch)
            sys.stdout.write(ch)
            sys.stdout.flush()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
        sys.stdout.write("\n")

    if problem is None and len(gaps) >= 6:
        inhuman = sum(1 for g in gaps if g < PASTE_GAP)
        if inhuman / len(gaps) > 0.7:
            problem = "paste"

    return "".join(chars), problem


def blame(problem):
    if problem == "paste":
        print("\n  Pasting. Absolutely not.")
    elif problem == "timeout":
        print("\n  Out of time.")


# ------------------------------------------------------------------ the game

def stage_mirror():
    """Transcribe a long random string backwards."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    target = "".join(random.choice(alphabet) for _ in range(48))

    print("  STAGE 1 — THE MIRROR")
    print("  Type this string backwards, right to left. 4 minutes.\n")
    print("    " + target + "\n")

    answer, problem = typed("  > ", deadline=time.monotonic() + 240)
    if problem:
        blame(problem)
        return False
    return answer.strip() == target[::-1]


def stage_chain():
    """Eight arithmetic operations, shown one at a time, then erased."""
    start = random.randint(20, 99)
    total = start
    operations = []
    for _ in range(8):
        kind = random.choice(["+", "-", "*"])
        n = random.randint(2, 9) if kind == "*" else random.randint(11, 99)
        if kind == "*":
            total *= n
        elif kind == "+":
            total += n
        else:
            total -= n
        operations.append(f"{kind} {n}")

    print("  STAGE 2 — THE CHAIN")
    print("  Eight operations, 5 seconds each, and then they are gone forever.")
    print("  Keep a running total in your head. No writing it down.\n")
    print(f"      start at {start}")
    time.sleep(4)

    for op in operations:
        sys.stdout.write(f"\r      {op}{' ' * 20}")
        sys.stdout.flush()
        time.sleep(5)
        sys.stdout.write("\r" + " " * 34)
        sys.stdout.flush()
    sys.stdout.write("\r")

    answer, problem = typed("  final total > ", deadline=time.monotonic() + 20)
    if problem:
        blame(problem)
        return False
    try:
        return int(answer.strip()) == total
    except ValueError:
        return False


def stage_haystack():
    """Count one letter in a wall of letters."""
    pool = "OQCGDUB"
    target = random.choice(pool)
    body = "".join(random.choice(pool) for _ in range(420))
    count = body.count(target)

    print(f"  STAGE 3 — THE HAYSTACK")
    print(f"  Count every '{target}' below. Exactly. 5 minutes.\n")
    for i in range(0, len(body), 60):
        print("    " + " ".join(body[i:i + 60]))
    print()

    answer, problem = typed(f"  how many '{target}' > ", deadline=time.monotonic() + 300)
    if problem:
        blame(problem)
        return False
    try:
        return int(answer.strip()) == count
    except ValueError:
        return False


def stage_vigil():
    """Five minutes of sitting there, proving it every thirty seconds."""
    rounds = 10
    print("  STAGE 4 — THE VIGIL")
    print("  Five minutes. A code every thirty seconds. You cannot walk away.\n")

    for i in range(1, rounds + 1):
        code = "".join(random.choice(string.ascii_uppercase) for _ in range(5))
        print(f"  [{i:>2}/{rounds}]  {code}", end="")
        sys.stdout.flush()
        answer, problem = typed("   > ", deadline=time.monotonic() + 15)
        if problem:
            blame(problem)
            return False
        if answer.strip().upper() != code:
            return False
        if i < rounds:
            time.sleep(28)
    return True


def stage_confession():
    """Type the sentence. Exactly the sentence."""
    print("  STAGE 5 — THE CONFESSION")
    print("  Type this exactly, punctuation and all. 3 minutes.\n")
    print("    " + CONFESSION + "\n")

    answer, problem = typed("  > ", deadline=time.monotonic() + 180)
    if problem:
        blame(problem)
        return False
    return answer.strip() == CONFESSION


STAGES = [stage_mirror, stage_chain, stage_haystack, stage_vigil, stage_confession]


def the_game():
    """All five stages back to back. One mistake and the whole thing resets."""
    attempt = 0
    while True:
        attempt += 1
        print()
        print("=" * 72)
        print(f"  {GAME_NAME.upper()}")
        print(f"  attempt {attempt}")
        print("  Five stages. One mistake anywhere sends you back to stage one.")
        print("  Ctrl-C gives up and leaves the block in place.")
        print("=" * 72)
        print()

        for i, stage in enumerate(STAGES, 1):
            if not stage():
                print()
                print("  " + random.choice(TAUNTS))
                print("  Sixty second penalty. Sit with it.")
                time.sleep(60)
                break
            print(f"\n  Stage {i} cleared.\n")
            time.sleep(1)
        else:
            return True


# ------------------------------------------------------------ hosts plumbing

def domains():
    if not os.path.exists(LISTFILE):
        sys.exit(f"blocklist missing: {LISTFILE}")
    out = []
    with open(LISTFILE) as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip().lower()
            if line:
                out.append(line)
    return out


def rendered_block():
    lines = [BEGIN]
    for d in domains():
        names = [d] if d.startswith("www.") else [d, "www." + d]
        for name in names:
            lines.append(f"0.0.0.0\t{name}")
            lines.append(f"::\t{name}")
    lines.append(END)
    return "\n".join(lines) + "\n"


def current_hosts():
    with open(HOSTS) as fh:
        return fh.read()


def without_block(text):
    """Strip any existing goofy section, leaving the rest of /etc/hosts alone."""
    if BEGIN not in text:
        return text
    head, rest = text.split(BEGIN, 1)
    if END in rest:
        rest = rest.split(END, 1)[1]
    else:
        rest = ""
    return (head.rstrip("\n") + "\n" + rest.lstrip("\n")).rstrip("\n") + "\n"


def install(text):
    """Write /etc/hosts via sudo, backing up the original once, then flush DNS."""
    if not os.path.exists(BACKUP):
        shutil.copyfile(HOSTS, BACKUP)
        print(f"  Original /etc/hosts backed up to {BACKUP}")

    tmp = tempfile.NamedTemporaryFile("w", delete=False, suffix=".hosts")
    tmp.write(text)
    tmp.close()
    os.chmod(tmp.name, 0o644)
    try:
        subprocess.run(["sudo", "cp", tmp.name, HOSTS], check=True)
    finally:
        os.unlink(tmp.name)

    subprocess.run(["sudo", "dscacheutil", "-flushcache"], check=False)
    subprocess.run(["sudo", "killall", "-HUP", "mDNSResponder"],
                   check=False, stderr=subprocess.DEVNULL)


def is_active():
    return BEGIN in current_hosts()


# ------------------------------------------------------------- firefox layer
# Firefox ships with DNS-over-HTTPS on by default in the US, which resolves
# names through Cloudflare without ever consulting /etc/hosts. An enterprise
# policy file turns that off and, belt-and-suspenders, blocks the URLs inside
# the browser so cache and service workers can't serve the page either.

FF_APP = "/Applications/Firefox.app"
if sys.platform == "darwin":
    FF_POLICY = os.path.join(FF_APP, "Contents/Resources/distribution/policies.json")
else:
    FF_POLICY = "/etc/firefox/policies/policies.json"


def firefox_present():
    return os.path.isdir(FF_APP)


def read_policies():
    if os.path.exists(FF_POLICY):
        try:
            with open(FF_POLICY) as fh:
                return json.load(fh)
        except (ValueError, OSError):
            pass
    return {}


def write_policies(data):
    tmp = tempfile.NamedTemporaryFile("w", delete=False, suffix=".json")
    json.dump(data, tmp, indent=2)
    tmp.write("\n")
    tmp.close()
    os.chmod(tmp.name, 0o644)
    try:
        subprocess.run(["sudo", "mkdir", "-p", os.path.dirname(FF_POLICY)], check=True)
        subprocess.run(["sudo", "cp", tmp.name, FF_POLICY], check=True)
    finally:
        os.unlink(tmp.name)


def url_patterns():
    """Path-level blocks, e.g. youtube.com/shorts, for the Firefox layer only.

    Nothing DNS-based can honour these — a resolver is asked about a hostname and
    never learns the path. Firefox's WebsiteFilter matches whole URLs, so this is
    the only layer that can block part of a site while leaving the rest working.
    """
    if not os.path.exists(URLFILE):
        return []
    out = []
    with open(URLFILE) as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if line:
                out.append(line)
    return out


def firefox_on():
    """Disable DoH and block the domains in-browser. Other policies are preserved."""
    if not firefox_present():
        return False
    data = read_policies()
    policies = data.setdefault("policies", {})
    policies["DNSOverHTTPS"] = {"Enabled": False, "Locked": True}
    policies["WebsiteFilter"] = {
        "Block": [f"*://*.{d}/*" for d in domains()] + url_patterns(),
        "Exceptions": [],
    }
    write_policies(data)
    return True


def firefox_off():
    if not firefox_present() or not os.path.exists(FF_POLICY):
        return False
    data = read_policies()
    policies = data.get("policies", {})
    policies.pop("WebsiteFilter", None)
    policies.pop("DNSOverHTTPS", None)
    if policies:
        write_policies(data)
    else:
        subprocess.run(["sudo", "rm", "-f", FF_POLICY], check=False)
    return True


def firefox_active():
    return "WebsiteFilter" in read_policies().get("policies", {})


# ------------------------------------------------------------------ commands

def cmd_on():
    install(without_block(current_hosts()).rstrip("\n") + "\n\n" + rendered_block())
    n = len(domains())
    print(f"  Blocked. {n} domains are now unreachable from this machine.")
    if firefox_on():
        print("  Firefox: DNS-over-HTTPS disabled and URLs filtered.")
        print("  >>> Quit Firefox completely (Cmd-Q) and reopen it, or it won't apply.")
    print("  Turning it off costs you five stages. Choose better.")


def cmd_off():
    if not is_active():
        print("  Nothing is blocked. There is nothing to turn off.")
        return
    print("  You want the block lifted.")
    print("  There is exactly one way through, and you will not enjoy it.")
    try:
        the_game()
    except KeyboardInterrupt:
        print("\n\n  Gave up. The block stays. Good.")
        return
    install(without_block(current_hosts()))
    firefox_off()
    print()
    print("  Fine. Unblocked. Was it worth it?")
    print("  Run `block on` when you come to your senses.")


def cmd_status():
    active = is_active()
    print(f"  blocklist: {'ACTIVE' if active else 'off'}")
    print(f"  domains:   {len(domains())} in {LISTFILE}")
    print(f"  /etc/hosts: {'ACTIVE' if active else 'off'}  (Safari and all other apps)")
    if firefox_present():
        ff = firefox_active()
        print(f"  firefox:    {'ACTIVE' if ff else 'off'}  (policy filter + DoH disabled)")
        if active and not ff:
            print("              ^ Firefox is NOT covered. Its DNS-over-HTTPS bypasses")
            print("                /etc/hosts entirely. Re-run `block on`.")
    if active:
        print(f"  off-switch: {GAME_NAME}")
        print("              (5 stages, ~15 minutes, resets on any error)")


def resolves_to_sinkhole(domain):
    """Does the OS resolver actually return the sinkhole for this domain?

    This is a behaviour check, not a config check. Reading /etc/hosts only proves
    the file is right; this proves the resolver honours it, which is the claim
    that matters. Uses getaddrinfo so it goes through the same path apps use.
    """
    import socket
    try:
        infos = socket.getaddrinfo(domain, None)
    except socket.gaierror:
        return True          # refused outright, also blocked
    addrs = {i[4][0] for i in infos}
    return bool(addrs) and addrs <= {"0.0.0.0", "::", "127.0.0.1", "::1"}


def cmd_check():
    """Audit each layer, preferring real behaviour over what the config says."""
    print()
    doms = domains()

    print(f"  [{'OK' if is_active() else 'NO'}]  /etc/hosts block present")

    if doms:
        probe = doms[0]
        blocked = resolves_to_sinkhole(probe)
        print(f"  [{'OK' if blocked else 'NO'}]  OS resolver actually blocks {probe}")
        if is_active() and not blocked:
            print("          the entries are in the file but the resolver isn't")
            print("          honouring them - try: sudo dscacheutil -flushcache")

    if firefox_present():
        ff = firefox_active()
        print(f"  [{'OK' if ff else 'NO'}]  Firefox policy installed "
              f"(DoH off + {len(url_patterns())} URL patterns)")
        if is_active() and not ff:
            print("          Firefox is NOT covered. Its DNS-over-HTTPS bypasses")
            print("          /etc/hosts entirely. Re-run `block on`.")
        elif ff:
            print("          note: only you can confirm Firefox is really blocking -")
            print("          policies load at startup, so quit it fully after changes.")

    print()


def cmd_add(new):
    new = new.strip().lower().removeprefix("http://").removeprefix("https://").split("/")[0]
    if not new:
        sys.exit("give me a domain")
    if new in domains():
        print(f"  {new} is already on the list.")
        return
    # The blocklist is root-owned, so appending goes through sudo too.
    subprocess.run(["sudo", "sh", "-c", f"printf '%s\\n' {new!r} >> {LISTFILE!r}"], check=True)
    print(f"  Added {new}.")
    if is_active():
        cmd_on()


def main():
    if not sys.stdin.isatty() and (len(sys.argv) < 2 or sys.argv[1] == "off"):
        sys.exit("block: needs a real terminal")

    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "on":
        cmd_on()
    elif cmd == "off":
        cmd_off()
    elif cmd == "status":
        cmd_status()
    elif cmd == "check":
        cmd_check()
    elif cmd == "add":
        cmd_add(sys.argv[2] if len(sys.argv) > 2 else "")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        sys.exit(130)
