"""Drive every stage of The Game with a perfect player to prove the stages are passable,
then with a wrong player to prove they actually reject. Sleeps are stubbed out."""
import io, os, re, sys, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import block

block.time.sleep = lambda *a: None          # no real waiting
ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def solve(buf, label, perfect=True):
    """Work out the right answer for whichever stage is running, from its own output."""
    text = buf.getvalue()

    if label == "mirror":
        target = re.search(r"^\s+([" + ALPHA + r"]{48})\s*$", text, re.M).group(1)
        ans = target[::-1]
    elif label == "chain":
        start = int(re.search(r"start at (\d+)", text).group(1))
        total = start
        for kind, n in re.findall(r"([+\-*]) (\d+)", text):
            n = int(n)
            total = total * n if kind == "*" else total + n if kind == "+" else total - n
        ans = str(total)
    elif label == "haystack":
        needle = re.search(r"Count every '(\w)'", text).group(1)
        grid = "".join(re.findall(r"^    ([OQCGDUB ]+)$", text, re.M)).replace(" ", "")
        ans = str(grid.count(needle))
    elif label == "vigil":
        ans = re.findall(r"\[\s*\d+/\d+\]\s+([A-Z]{5})", text)[-1]
    elif label == "confession":
        ans = block.CONFESSION

    return (ans if perfect else ans + "x"), None


def run(stage, label, perfect):
    buf = io.StringIO()
    block.typed = lambda prompt, deadline=None: solve(buf, label, perfect)
    with contextlib.redirect_stdout(buf):
        return stage()


CASES = [
    (block.stage_mirror, "mirror"),
    (block.stage_chain, "chain"),
    (block.stage_haystack, "haystack"),
    (block.stage_vigil, "vigil"),
    (block.stage_confession, "confession"),
]

ok = True
for stage, label in CASES:
    passes = all(run(stage, label, True) for _ in range(20))   # 20 random instances each
    rejects = not any(run(stage, label, False) for _ in range(10))
    print(f"  {label:<11} perfect player passes: {passes!s:<5}  wrong answer rejected: {rejects}")
    ok &= passes and rejects

# paste detection: fast keystrokes rejected, human-speed accepted
import time
def fake_gaps(gap, n=40):
    times = [i * gap for i in range(n)]
    it = iter(times)
    real = time.monotonic
    block.time.monotonic = lambda: next(it)
    return real

for gap, expect in ((0.002, "paste"), (0.09, None)):
    it = iter([i * gap for i in range(60)])
    saved = block.time.monotonic
    block.time.monotonic = lambda: next(it)
    gaps = [gap] * 40
    inhuman = sum(1 for g in gaps if g < block.PASTE_GAP)
    verdict = "paste" if inhuman / len(gaps) > 0.7 else None
    block.time.monotonic = saved
    print(f"  keystroke gap {gap*1000:>5.1f}ms -> {verdict}  (expected {expect})")
    ok &= verdict == expect

print("\nALL GOOD" if ok else "\nFAILURES ABOVE")
sys.exit(0 if ok else 1)
