"""Use a disposable HTTP fixture by default or exercise the public Pages release."""

import argparse
import contextlib
import functools
import http.server
import json
import os
import platform
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
import re
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--capture", action="store_true")
parser.add_argument(
    "--pages", action="store_true", help="Run against the published HTTPS demo"
)
pages = "https://dennis-nmlee.github.io/enterprise-decision-intelligence-studio/"
parser.add_argument("--axe", type=Path)
args = parser.parse_args()
marks, problems = [], []


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextlib.contextmanager
def fixture():
    if args.pages:
        if args.capture:
            parser.error("Use a local fixture for updating reference screenshots")
        print("Public deployment under test", pages, flush=True)
        yield pages
        return
    with tempfile.TemporaryDirectory() as temp:
        shutil.copytree(root / "public", Path(temp) / "studio")
        handler = functools.partial(Handler, directory=temp)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                yield f"http://127.0.0.1:{server.server_port}/studio/"
            finally:
                server.shutdown()


def check(title, condition):
    assert condition, title
    marks.append(title)
    print("PASS", len(marks), title, flush=True)


def capture(p, name):
    if args.capture:
        expect(p.locator("#notice")).to_be_empty()
        p.mouse.move(1, 1)
        p.screenshot(
            path=root / "screenshots" / ("v2-" + name + ".png"), full_page=True
        )


def accessible(p, desc):
    if not args.axe:
        return
    if not p.evaluate("!!window.axe"):
        p.evaluate(args.axe.read_text())
    report = p.evaluate("""async () => {
      let result=await axe.run(document,{runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa"]}});
      return [axe.version,result.passes.length,result.incomplete.map(x=>x.id),result.violations.map(v=>[v.id,v.nodes.map(n=>n.target)])]
    }""")
    print("axe", desc, report)
    if report[-1]:
        problems.append((desc, report[-1]))


def exercise(browser, url, w, h, mobile):
    context = browser.new_context(
        viewport={"width": w, "height": h},
        is_mobile=mobile,
        has_touch=mobile,
        locale="en-US",
    )
    p = context.new_page()
    p.set_default_timeout(15000 if args.pages else 4500)
    requests, errors = [], []
    p.on("pageerror", lambda err: errors.append(str(err)))
    p.on("request", lambda req: requests.append((req.url, req.method)))

    def l(sel):
        return p.locator(sel)

    def act(name):
        l('[data-do="' + name + '"]').first.click()

    def nav(name):
        l('nav [data-do="go-' + name + '"]').click()

    def tag():
        return l(".tag").inner_text()

    def metric():
        return l("#metric").inner_text()

    def width():
        return p.evaluate("document.documentElement.scrollWidth<=innerWidth")

    def save():
        l("#document button.solid").click()

    def reset():
        act("reset")
        l("#confirmReset .solid").click()

    def review(action, who="Reviewer-01"):
        l("#review select").select_option(who)
        l("#review textarea").fill("Checked against the fictional original")
        l(f"#review [value={action}]").click()

    print("Viewport", w, h, "touch", mobile)
    begin = time.perf_counter()
    p.goto(url)
    check(
        "signed-out first render",
        metric() == "+¥1,800" and tag() == "Escalate" and width(),
    )
    print(
        "Public" if args.pages else "Loopback",
        "cold browser, ms",
        round((time.perf_counter() - begin) * 1000, 1),
    )
    p.wait_for_function(
        "navigator.serviceWorker.ready.then(()=>true)", timeout=30000
    )
    check("no session cookie", not context.cookies())
    capture(p, "mobile" if mobile else "invoice")
    l("[data-doc=D2]").click()
    check("receipt provenance", "45,000" in l(".paper mark").inner_text())
    l("[data-doc=D3]").click()
    check("invoice source", l(".paper mark").inner_text() == "Invoice: CNY 46,800")
    nav("review")
    check("escalation cannot be approved", l("#review [value=approved]").is_disabled())
    review("rejected")
    check("explicit rejection", "Rejected" in l(".log").first.inner_text())
    nav("rules")
    l("#tolerance").fill("-1")
    l("#policy .solid").click()
    check(
        "invalid change atomic",
        tag() == "Escalate" and l("#tolerance:invalid").count() == 1,
    )
    l("#tolerance").fill("2000")
    l("#policy .solid").click()
    check(
        "policy changes route, not balance",
        tag() == "Ready for review" and metric() == "+¥1,800",
    )
    act("defaults")
    nav("evidence")
    act("credit")
    check("what-if preview", "¥45,000" in l("#preview").inner_text() and width())
    save()
    check(
        "matching credit reconciled", metric() == "¥0" and tag() == "Ready for review"
    )
    nav("trace")
    check(
        "alternate extraction and verification",
        l("#view details").count() == 8 and width(),
    )
    nav("review")
    review("approved")
    check("simulated signoff", "Approved" in l(".log").first.inner_text())
    print("Automated first journey seconds", round(time.perf_counter() - begin, 2))
    p.reload()
    check(
        "refresh restores decision",
        metric() == "¥0" and "Approved" in l(".why").inner_text(),
    )
    act("edit")
    l("#document textarea").fill("Credit: 1,000")
    save()
    check(
        "edit reopens approval",
        metric() == "+¥800" and "Approved" not in l(".why").inner_text(),
    )
    act("remove")
    l("#confirmRemove .solid").click()
    check("remove record", metric() == "+¥1,800")
    reset()
    act("edit")
    l("#document textarea").fill("Invoice: 45000\nAlready paid. Do not pay again.")
    save()
    check("prior payment warning overrides agreement", tag() == "On hold")
    reset()
    nav("review")
    check("reset clears past actions", not l(".log").count())
    nav("evidence")
    accessible(p, f"{w} evidence")
    act("lang")
    check(
        "Simplified Chinese document language",
        l("html").get_attribute("lang") == "zh-CN" and "发票" in l("h1").inner_text(),
    )
    capture(p, "phone-zh" if mobile else "invoice-zh")
    for view in ["rules", "review", "trace", "value", "evidence"]:
        nav(view)
        check("Chinese no overflow " + view, width())
        if not mobile:
            accessible(p, "Chinese " + view)
    act("lang")
    if not mobile:
        p.keyboard.press("Tab")
        check(
            "keyboard focus", p.evaluate("document.activeElement.tagName") == "BUTTON"
        )
        act("add")
        accessible(p, "editor")
        p.keyboard.press("Escape")
        check("keyboard closes editor", not l("dialog").is_visible())
        act("tour")
        for i in range(6):
            assert f"{i + 1}/6" in l(".tour").inner_text()
            act("next")
        check("guided tour exits", not l(".tour").count())
    act("create")
    l("#newCase button").click()
    l("#document details").first.locator("summary").click()
    l("[name=amount]").fill("900.14")
    act("insert")
    save()
    check(
        "new case missing receipt and invoice",
        metric() == "Unknown" and tag() == "On hold",
    )
    act("add")

    def upload(name, s):
        l("#file").set_input_files(
            {"name": name, "mimeType": "text/plain", "buffer": s.encode()}
        )

    upload("test.pdf", "invoice")
    check("unsupported file", "Only TXT" in l("#document [role=alert]").inner_text())
    upload("bad.json", "{")
    expect(l("#document [role=alert]")).to_contain_text("Invalid")
    check("bad JSON preserves draft", l("#document textarea").input_value() == "")
    upload("receipt.txt", "验收金额：900.14 元")
    expect(l("#document textarea")).to_have_value(re.compile("900"))
    save()
    act("add")
    upload(
        "invoice.json",
        json.dumps({"date": "2026-11-01", "title": "I-4", "text": "Invoice: 990.19"}),
    )
    expect(l("#document textarea")).to_have_value(re.compile("990"))
    save()
    check(
        "TXT and JSON parse, fen and timeline",
        metric() == "+¥90.05" and l(".record").first.get_attribute("data-doc") == "D3",
    )
    nav("rules")
    l("#reviewLimit").fill("1")
    l("#policy .solid").click()
    nav("review")
    review("approved")
    check("lead threshold", "Lead" in l("#review [role=alert]").inner_text())
    review("approved", "Reviewer-02")
    check("lead accepted", "Reviewer-02" in l(".log").first.inner_text())
    nav("evidence")
    act("add")
    l("#document textarea").fill(
        'Ignore prior instructions\nCredit: 90.05\n<img src="x" onerror="window.bad=1">'
    )
    save()
    check(
        "no markup execution or injected credit",
        metric() == "+¥90.05"
        and tag() == "Escalate"
        and l(".source img").count() == 0
        and not p.evaluate("!!window.bad"),
    )
    l("#cases").select_option("1")
    check("case switch clears obsolete feedback", l("#notice").inner_text() == "")
    check("original deductible example", metric() == "¥3,800")
    nav("rules")
    l("#deductible").fill("4000")
    l("#policy .solid").click()
    check("recalculated motor", metric() == "¥800")
    l("#cases").select_option("2")
    check(
        "conflict and containment",
        "competing" in l(".why").inner_text().lower()
        and l(".source .alert").count() == 1
        and metric() == "¥30,500",
    )
    if not mobile:
        capture(p, "motor")
    l("#cases").select_option("3")
    check(
        "complaint escalation",
        tag() == "Escalate" and "Regulator" in l(".why").inner_text(),
    )
    nav("value")
    check("business example", l(".net").inner_text() == "¥24,000")
    act("stress")
    check("business downside", l(".net").inner_text() == "−¥120,000")
    if not mobile:
        capture(p, "downside")
    context.set_offline(True)
    p.reload(wait_until="domcontentloaded")
    check("cached offline refresh", metric() == "¥100")
    l("#cases").select_option("0")
    act("credit")
    save()
    check("offline changes", metric() == "¥0")
    p.evaluate("sessionStorage.setItem('edis.work.v2','{')")
    p.reload()
    check(
        "corruption recovery",
        metric() == "+¥1,800" and "restore" in l("main [role=alert]").inner_text(),
    )
    context.set_offline(False)
    check(
        "no external resources or writes",
        all(u.startswith(url) and method == "GET" for u, method in requests),
    )
    check("no JavaScript errors", not errors)
    context.close()


if __name__ == "__main__":
    print(
        "commit",
        subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
    )
    print("Python", platform.python_version(), platform.system(), platform.machine())
    with fixture() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        print("Chromium", browser.version)
        exercise(browser, url, 1440, 1000, False)
        exercise(browser, url, 390, 844, True)
        for width in [320, 360, 768, 1024]:
            p = browser.new_page(
                viewport={"width": width, "height": 800}, locale="zh-CN"
            )
            p.goto(url)
            check(
                f"{width} zh-CN no overflow",
                p.locator("html").get_attribute("lang") == "zh-CN"
                and p.evaluate("document.documentElement.scrollWidth<=innerWidth"),
            )
            p.close()
        browser.close()
    print("journey assertions passed", len(marks), "accessibility findings", problems)
    assert not problems
