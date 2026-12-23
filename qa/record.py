"""Capture an actual scripted EDIS journey and burn in English and Chinese captions.

Run CHROMIUM=/path/to/chromium python qa/record.py with Python Playwright
1.62+, ffmpeg/libass, Inter and Noto Sans CJK SC. No recording assets are
downloaded. The only instrumentation is a visible pointer on the captured tab.
Use --check for a faster rehearsal that exercises the controls without export.
"""

import argparse
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "media"
WIDTH, HEIGHT, FOOTER = 1440, 880, 112
LENGTH = 90
CHAPTERS = [
    ("Evidence", "证据核查"),
    ("Rules", "规则调整"),
    ("Credit note", "核对贷项"),
    ("Tool trace", "调用轨迹"),
    ("Review", "人工复核"),
    ("Motor claim", "车险理赔"),
    ("Business case", "商业测算"),
]
# Start second, chapter, English, Simplified Chinese
CUES = [
    (
        0,
        1,
        "The supplier billed ¥46,800 against a ¥45,000 order.",
        "采购订单为 45,000 元，供应商却开了 46,800 元的发票。",
    ),
    (
        5,
        1,
        "The warehouse accepted ¥45,000. Who agreed to express freight?",
        "仓库确认收货金额为 45,000 元。谁同意了加急运费？",
    ),
    (10, 2, "The ¥1,800 difference exceeds the ¥100 tolerance.", "差额为 1,800 元，超过了 100 元的容差。"),
    (
        15,
        2,
        "Raise the tolerance to ¥2,000. The extra charge is still there.",
        "放宽容差到 2,000 元后，案件可送审，但这笔费用依然存在。",
    ),
    (20, 2, "Restore the original rule and check the evidence.", "恢复原规则，回到证据核查。"),
    (24, 3, "Suppose the supplier issues a ¥1,800 credit note.", "假设供应商为这笔费用开具了 1,800 元的贷项通知单。"),
    (
        29,
        3,
        "The net invoice now matches the order and receipt at ¥45,000.",
        "抵扣后净额为 45,000 元，与订单及验收单一致。",
    ),
    (
        34,
        4,
        "Local rules retry unfamiliar labels once. No model is called.",
        "本地规则会对未识别的字段重试一次。全程未调用大模型。",
    ),
    (39, 4, "Inspect the exact inputs and the calculation in fen.", "展开计算工具，按分核对输入与结果。"),
    (44, 5, "A simulated reviewer records a reason before signing off.", "模拟复核人填写理由后签核。"),
    (50, 5, "The local history records the approval. No money moves.", "本地记录保留审批意见，系统不会付款。"),
    (54, 6, "A ¥4,800 repair quote gives a ¥3,800 payout estimate.", "维修报价为 4,800 元，预计赔付 3,800 元。"),
    (
        59,
        6,
        "Set the deductible to ¥4,000. The estimate drops to ¥800.",
        "将免赔额改为 4,000 元后，预计赔付降至 800 元。",
    ),
    (
        64,
        6,
        "Another claim has two competing quotes and a suspect email.",
        "另一起理赔中有两份相互冲突的报价和一封可疑邮件。",
    ),
    (
        69,
        6,
        "The system excludes the ¥1 quote and flags the dispute.",
        "系统隔离了含 1 元报价的邮件，仍需调查另外两份报价的差异。",
    ),
    (74, 7, "The example assumes a first-year net benefit of ¥24,000.", "按示例假设计算，首年净收益为 24,000 元。"),
    (
        79,
        7,
        "If saved time has no cash value, year one loses ¥120,000.",
        "若省下的工时无法转化为收益，首年将亏损 120,000 元。",
    ),
    (
        85,
        7,
        "Switch to Chinese. The same assumptions still argue against rollout.",
        "切换到中文后，假设不变。按此测算，建议暂缓推广。",
    ),
]


def stamp(sec, srt=False):
    return f"00:{sec // 60:02d}:{sec % 60:02d},000" if srt else f"0:{sec // 60:02d}:{sec % 60:02d}.00"


def captions(temp):
    """Put captions in a separate band so they never obscure application content."""
    srt = []
    ass = [
        f"""[Script Info]
ScriptType: v4.00+
PlayResX: {WIDTH}
PlayResY: {HEIGHT + FOOTER}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EN,Inter,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
Style: CN,Noto Sans CJK SC,32,&H00E5E3CE,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
Style: Title,Inter,24,&H00D6E87B,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
Style: Sub,Noto Sans CJK SC,26,&H00D6E87B,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""
    ]
    for i, (start, chapter, en, zh) in enumerate(CUES):
        end = CUES[i + 1][0] if i + 1 < len(CUES) else LENGTH
        srt.append(f"{i + 1}\n{stamp(start, True)} --> {stamp(end, True)}\n{en}\n{zh}\n")
        top, bottom = CHAPTERS[chapter - 1]
        for style, x, y, content in [
            ("Title", 74, 38, f"{chapter:02d}   {top}"),
            ("Sub", 107, 76, bottom),
            ("EN", 338, 38, en),
            ("CN", 338, 76, zh),
        ]:
            ass.append(
                f"Dialogue: 1,{stamp(start)},{stamp(end)},{style},,0,0,0,," + rf"{{\pos({x},{HEIGHT + y})}}{content}"
            )
    ass.append(
        f"Dialogue: 1,{stamp(0)},{stamp(LENGTH)},Title,,0,0,0,,"
        + rf"{{\an7\p1\move(-{WIDTH},{HEIGHT},0,{HEIGHT})}}m 0 0 l {WIDTH} 0 {WIDTH} 4 0 4"
    )
    (temp / "style.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    (temp / "captions.srt").write_text("\n".join(srt), encoding="utf-8")


POINTER = """() => {
  const marker = document.createElement("div");
  marker.setAttribute("aria-hidden", "true");
  marker.style.cssText = 'position:fixed;left:-60px;top:-60px;width:38px;height:38px;z-index:2147483647;pointer-events:none;transform:translate(-50%,-50%);background:rgba(25,173,162,.18);border:1px solid rgba(8,148,136,.58);border-radius:50%';
  marker.innerHTML = '<svg width="22" height="25" viewBox="0 0 22 25"><path d="M2 1L3 21L8 16L12 24L16 22L12 14L20 14Z" fill="#0b2232" stroke="white" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  marker.firstChild.style.cssText='position:absolute;left:16px;top:16px;width:22px;height:25px;stroke:none;fill:#0b2232';
  document.body.appendChild(marker);
  document.addEventListener('pointermove', e => {
    const owner = document.querySelector("dialog[open]") || document.body;
    if(marker.parentNode !== owner) owner.appendChild(marker);
    marker.style.left=e.clientX+'px';
    marker.style.top=e.clientY+'px';
  }, true);
  document.addEventListener('pointerdown', () => {
    marker.animate([{boxShadow:'0 0 0 0 rgba(8,143,125,.8)'},{boxShadow:'0 0 0 18px transparent'}],
                   {duration:460, easing:'ease-out'});
  }, true);
}"""


def capture(temp, check):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"))
        size = {"width": WIDTH, "height": HEIGHT}
        tab = browser.new_page(viewport=size, locale="en-US", timezone_id="Asia/Shanghai")
        tab.set_default_timeout(3000)
        errors = []
        tab.on("pageerror", lambda error: errors.append(str(error)))
        tab.goto((ROOT / "public/index.html").as_uri())
        tab.wait_for_selector("#metric")
        tab.evaluate(POINTER)
        tab.context.set_offline(True)
        frames = []

        def receive(data):
            name = f"{len(frames):06d}.jpg"
            (temp / name).write_bytes(data["data"])
            frames.append((data["timestamp"] / 1000, name))

        if not check:
            tab.screencast.start(on_frame=receive, quality=98, size=size)
        start = time.time()
        position = (WIDTH - 64, HEIGHT - 32)
        tab.mouse.move(*position)

        def wait(sec):
            ms = 35 if check else max(0, (start + sec - time.time()) * 1000)
            tab.wait_for_timeout(ms)

        def goto(selector, click=False, anchor=0.5):
            nonlocal position
            target = tab.locator(selector).first
            target.scroll_into_view_if_needed()
            box = target.bounding_box()
            assert box, selector
            x, y = round(box["x"] + anchor * box["width"]), round(box["y"] + box["height"] * 0.5)
            ox, oy = position
            steps = 1 if check else 21
            for i in range(1, steps + 1):
                a = i / steps
                r = a * a * (3 - 2 * a)
                tab.mouse.move(ox + (x - ox) * r, oy + (y - oy) * r)
            position = (x, y)
            if click:
                tab.mouse.click(x, y, delay=5 if check else 90)
            return target

        def click(selector):
            return goto(selector, True)

        def number(selector, value):
            click(selector).select_text()
            tab.keyboard.type(value, delay=5 if check else 125)

        def metric(expected):
            actual = tab.locator("#metric").inner_text()
            assert actual == expected, (actual, expected)

        def choose(i):
            goto("#cases").select_option(str(i))
            tab.wait_for_timeout(50)

        metric("+¥1,800")
        wait(1)
        goto(".source mark", anchor=0.95)
        wait(4.3)
        click("[data-doc=D2]")
        wait(7.6)
        click("[data-doc=D3]")
        wait(9.6)
        click("nav [data-do=go-rules]")
        wait(13.6)
        number("#tolerance", "2000")
        wait(15.55)
        click("#policy button.solid")
        metric("+¥1,800")
        assert "Ready" in tab.locator(".verdict .tag").inner_text()
        wait(19.8)
        click("[data-do=defaults]")
        wait(21.7)
        click("nav [data-do=go-evidence]")
        wait(23.6)
        click("[data-do=credit]")
        wait(24.6)
        title = tab.locator("#document [name=title]")
        if title.input_value() != "Illustrative credit · 模拟贷项":
            goto("#document [name=title]").fill("Illustrative credit · 模拟贷项")
        wait(25.7)
        goto("#document textarea", anchor=0.82)
        wait(27.7)
        click("#document button.solid")
        metric("¥0")
        wait(30.5)
        goto("[data-doc=D4]", anchor=0.78)
        wait(33.6)
        click("nav [data-do=go-trace]")
        wait(35.2)
        goto('summary:has-text("retry()")', anchor=0.75)
        wait(38.7)
        click('summary:has-text("calculate()")')
        wait(39.6)
        tab.locator('details:has(summary:has-text("calculate()"))').first.scroll_into_view_if_needed()
        wait(43)
        tab.mouse.wheel(0, -940)
        wait(43.7)
        click("nav [data-do=go-review]")
        wait(44.8)
        goto("#review select").select_option("Reviewer-01")
        wait(45.8)
        click("#review textarea")
        tab.keyboard.type("Credit matches the freight variance.", delay=4 if check else 61)
        wait(49)
        click("#review button[value=approved]")
        assert "Approved" in tab.locator(".log").first.inner_text()
        wait(53.5)
        choose(1)
        metric("¥3,800")
        wait(56.25)
        click("nav [data-do=go-rules]")
        wait(58.2)
        number("#deductible", "4000")
        wait(60.1)
        click("#policy button.solid")
        metric("¥800")
        wait(63.6)
        choose(2)
        wait(65.2)
        click("[data-doc=D3]")
        assert "excluded" in tab.locator(".source .alert").inner_text()
        wait(68.5)
        goto(".source .alert", anchor=0.86)
        wait(73.5)
        click("nav [data-do=go-value]")
        assert "24,000" in tab.locator(".net").inner_text()
        wait(78.9)
        click("[data-do=stress]")
        assert "−¥120,000" == tab.locator(".net").inner_text()
        wait(84.7)
        click("[data-do=lang]")
        assert "不宜" in tab.locator("#economics").inner_text()
        wait(86.5)
        goto("#economics .note", anchor=0.85)
        wait(90.1)
        assert not errors, errors
        if not check:
            tab.screencast.stop()
        print("Chromium", browser.version, "journey passed, frames", len(frames))
        browser.close()
    if check:
        return
    assert len(frames) > 100
    lines = ["ffconcat version 1.0"]
    for j, (ts, name) in enumerate(frames):
        next_ts = frames[j + 1][0] if j + 1 < len(frames) else max(ts + 0.1, start + 90.25)
        lines.extend([f"file {name}", f"duration {max(0.001, next_ts - ts):.6f}"])
    lines.append(f"file {frames[-1][1]}")
    (temp / "frames.ffconcat").write_text("\n".join(lines) + "\n")


def encode(temp):
    captions(temp)
    output = "edis-90s.mp4"
    filt = (
        f"fps=24,pad=iw:ih+{FOOTER}:0:0:color=0x11293A,"
        f"drawbox=x=300:y={HEIGHT + 26}:w=2:h=62:color=0x486069:t=fill,ass=style.ass,format=yuv420p"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-i",
            "frames.ffconcat",
            "-vf",
            filt,
            "-t",
            "90",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "4",
            "-crf",
            "17",
            "-movflags",
            "+faststart",
            "-metadata",
            "title=EDIS | Invoice review · 发票复核",
            output,
        ],
        check=True,
        cwd=temp,
    )
    info = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "default=nw=1", output],
        text=True,
        cwd=temp,
    )
    print(info)
    assert "duration=90.000" in info
    MEDIA.mkdir(exist_ok=True)
    for name in [output, "captions.srt"]:
        shutil.copyfile(temp / name, MEDIA / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        capture(Path(folder), options.check)
        if not options.check:
            encode(Path(folder))
