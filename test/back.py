"""Drive the bookmarks export in an emulator and print any crash."""
import re, subprocess, sys, time
import xml.etree.ElementTree as ET

PKG = "io.github.marksanders54.firefix"


def adb(*a, timeout=90):
    r = subprocess.run(["adb", *a], capture_output=True, text=True, timeout=timeout, errors="replace")
    return r.stdout + r.stderr


def nodes():
    for _ in range(5):
        adb("shell", "uiautomator", "dump", "/sdcard/u.xml")
        x = adb("exec-out", "cat", "/sdcard/u.xml")
        try:
            return [n.attrib for n in ET.fromstring(x[x.index("<?xml"):]).iter("node")]
        except (ValueError, ET.ParseError):
            time.sleep(2)
    return []


def show(label):
    print(f"--- {label}: ", [(n["package"].split(".")[-1], n["text"] or n["content-desc"]) for n in nodes() if n["text"] or n["content-desc"]][:40], flush=True)


def tap(*labels, tries=15):
    for _ in range(tries):
        for n in reversed(nodes()):
            if (n["text"].lower() in labels or n["content-desc"].lower() in labels) and n["bounds"]:
                a, b, c, d = map(int, re.findall(r"\d+", n["bounds"]))
                adb("shell", "input", "tap", str((a + c) // 2), str((b + d) // 2))
                print("tapped", n["text"] or n["content-desc"], flush=True)
                time.sleep(4)
                return True
        time.sleep(3)
    show(f"NOT FOUND {labels}")
    return False


PID = "0"


def report():
    print("=== crash output")
    print(adb("logcat", "-d", "-b", "crash")[-9000:])
    log = adb("logcat", "-d", "-v", "brief", "--pid=" + PID).splitlines()
    hits = [i for i, l in enumerate(log) if re.search(r"FATAL EXCEPTION|Uncaught|has died|E/AndroidRuntime|CrashReporter|firefi.*Exception", l)]
    keep = sorted({j for i in hits for j in range(i - 1, i + 25) if 0 <= j < len(log)})
    print("\n".join(log[j] for j in keep)[-14000:])
    print(adb("shell", "dumpsys", "dropbox", "--print", "data_app_crash")[-6000:])




def front():
    return PKG in "".join(l for l in adb("shell", "dumpsys", "window").splitlines() if "mCurrentFocus" in l)


def seen(text):
    return any(text in (n["text"] + n["content-desc"]).lower() for n in nodes())


def tap_match(pattern):
    for n in nodes():
        label = n["content-desc"] or n["text"]
        if re.search(pattern, label, re.I):
            return tap(label.lower(), tries=3)
    show(f"NO MATCH {pattern}")
    return False


def back(label):
    adb("shell", "input", "keyevent", "4"); time.sleep(4)
    print(label, "front:", front(), "org:", seen("example.org"), "com:", seen("example.com"), flush=True)
    show(label)


def check(name, ok):
    if "emulator" not in adb("devices"):
        sys.exit("EMULATOR DIED")
    print("CHECK", name, "PASS" if ok else "FAIL", flush=True)
    results.append(ok)


def view(url):
    adb("shell", "am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", url, PKG); time.sleep(12)


def new_tab_then_back(name, expect):
    """Press + and then back until a tab shows. The first press may only close the keyboard."""
    before = [n["content-desc"] for n in nodes() if re.search(r"open tab|tabs? open", n["content-desc"], re.I)]
    tap_match(r"open tab|tabs? open"); show(f"{name}: tab list")
    tap("add tab", tries=4); show(f"{name}: new tab screen")
    for i in range(1, 4):
        back(f"{name}: back {i}")
        if not front() or seen(expect):
            break
    after = [n["content-desc"] for n in nodes() if re.search(r"open tab|tabs? open", n["content-desc"], re.I)]
    print("tabs before/after", before, after, "presses", i)
    check(name, front() and seen(expect) and before == after)


results = []
print(adb("install", "-r", sys.argv[1], timeout=600)[-60:])
main = ["shell", "am", "start", "-W", "-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-n", f"{PKG}/{PKG}.App"]
print(adb(*main)); time.sleep(40); show("opened")
adb("shell", "pm", "grant", PKG, "android.permission.POST_NOTIFICATIONS")
for _ in range(9):
    if not tap("not now", "skip", "cancel", "continue", "save and continue", "start browsing", "done", tries=2):
        break
adb(*main); time.sleep(6); show("home, no tabs"); opened = front()
for i in range(3):
    if not front():
        break
    back(f"no tabs: back {i + 1}")
check("with no tabs, back leaves the app", opened and not front())
view("https://example.com/"); view("https://example.org/"); show("two tabs")
new_tab_then_back("back returns to current tab", "example.org")
tap_match(r"open tab|tabs? open"); tap_match(r"example domain.*example\.com|example\.com|^example domain"); time.sleep(3); show("switched tab")
cur = "example.com" if seen("example.com") and not seen("example.org") else "example.org"
new_tab_then_back("back returns after switching tabs, to " + cur, cur)
print(adb("logcat", "-d", "-b", "crash")[-4000:])
sys.exit(0 if all(results) else 1)
