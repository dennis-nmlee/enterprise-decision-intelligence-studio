"""Supplement the automated report where select background images obscure contrast."""

import sys
from pathlib import Path
from os import environ
from journeys import fixture, sync_playwright


def luminance(hexval):
    rgb = [int(hexval[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return sum(
        weight * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
        for weight, v in zip((0.2126, 0.7152, 0.0722), rgb)
    )


with fixture() as url, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=environ.get("CHROMIUM"))
    tab = browser.new_page(locale="en-US")
    tab.goto(url)
    tab.evaluate(Path(sys.argv[sys.argv.index("--axe") + 1]).read_text())
    for view in ["evidence", "review", "rules", "trace", "value"]:
        tab.locator(f"nav [data-do=go-{view}]").click()
        incomplete = tab.evaluate("""async () => {
          let r=await axe.run(document,{runOnly:{type:"rule", values:["color-contrast"]}});
          return r.incomplete.flatMap(x=>x.nodes.map(n=>[n.target,n.failureSummary]))
        }""")
        print(view, incomplete)
    browser.close()
for fg, bg in [
    ("112b3c", "ffffff"),
    ("516679", "ffffff"),
    ("00685f", "ffffff"),
    ("963905", "fff4e7"),
    ("4e2d05", "ffdf9d"),
]:
    ratio = (luminance(bg) + 0.05) / (luminance(fg) + 0.05)
    print(fg, bg, round(ratio, 2))
    assert ratio >= 4.5
