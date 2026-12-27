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


print(adb("install", "-r", sys.argv[1], timeout=600)[-300:])
print(adb("shell", "getprop", "ro.product.cpu.abilist"))
adb("logcat", "-c")
start = ["shell", "am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", "firefix://urls_bookmarks", PKG]
print(adb(*start)); time.sleep(40)
show("opened")
adb("shell", "pm", "grant", PKG, "android.permission.POST_NOTIFICATIONS")
for _ in range(9):
    if any(n["content-desc"].lower() == "import from file" for n in nodes()):
        break
    if not tap("not now", "skip", "cancel", "continue", "save and continue", "start browsing", "done", "next", "close", tries=2):
        break
show("after welcome")
if not any("import from file" == n["content-desc"].lower() for n in nodes()):
    print(adb(*start)); time.sleep(20); show("opened again")
PID0 = (adb("shell", "pidof", PKG).split() or ["0"])[0]
adb("push", "test/sample.html", "/sdcard/Download/sample.html")
adb("shell", "am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE", "-d", "file:///sdcard/Download/sample.html")
tap("import from file")
tap("import from file")  # The menu button and the menu item share this label.
show("import picker")
if not tap("sample.html", tries=3):
    tap("show roots") and tap("downloads") and tap("sample.html")
time.sleep(5)
show("after import")
adb("logcat", "-c")
ok = tap("import from file") and tap("export to file")
PID = PID0
pid = adb("shell", "pidof", PKG).strip()
show("after export tapped"); print("pid", pid)
if ok:
    ok = tap("save")
    time.sleep(6)
    show("after save")
print(adb("shell", "ls", "-la", "/sdcard/Download"))
adb("shell", "rm", "-f", "/sdcard/Download/bookmarks-*.html")
# Now act like a phone with no file picker at all.
for pkg in re.findall(r"package:(\S*documentsui\S*)", adb("shell", "pm", "list", "packages")):
    print(adb("shell", "pm", "disable-user", "--user", "0", pkg))
print(adb("shell", "cmd", "package", "query-activities", "--brief", "-a", "android.intent.action.CREATE_DOCUMENT", "-c", "android.intent.category.DEFAULT", "-t", "text/html"))
ok = tap("import from file") and tap("export to file") and ok
time.sleep(3)
show("no picker: after export")
files = adb("shell", "ls", "-la", "/sdcard/Download")
print(files)
print(adb("shell", "cat /sdcard/Download/bookmarks-*.html"))
ok = tap("import from file") and tap("import from file") and ok
time.sleep(3)
show("no picker: after import")
now = adb("shell", "pidof", PKG).strip()
print("pid now", now)
report()
sys.exit(0 if ok and pid and pid == now and "bookmarks-" in files else 1)
