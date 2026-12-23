# EDIS delivery checks | 上海访问实测

[Live case](https://dennis-nmlee.github.io/enterprise-decision-intelligence-studio/) · [Bilingual video](https://dennis-nmlee.github.io/enterprise-decision-intelligence-studio/watch.html) · [Pages build](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/actions/runs/51406536168)

**24 December 2026, China Standard Time (UTC+8)**

Use the GitHub Pages address for the demonstration. The original host returned a Cloudflare HTTP 403 to a mainland Chrome probe. That same machine later rendered the expected invoice and ¥1,800 discrepancy on GitHub Pages in both Chrome and Edge. The demo has no runtime dependency on the previous host.

**实测范围**　上海三网共六个家庭宽带节点均收到正确的 EDIS 页面标题。另一台中国大陆测试机使用 Chrome 和 Edge 打开了发票复核界面。全国检测有 35 个异常节点。凌晨结果不能代表工作时段、企业内网、手机移动数据或微信内置浏览器的体验。

## Shanghai HTTP checks

At 02:31, [宝塔拨测](https://t.bt.cn/http/) used its quick HTTPS test with the full project URL including the trailing slash. Selected China Telecom, China Unicom and China Mobile with carrier DNS. The Shanghai filter returned six residential broadband rows. All six responses included the EDIS title. Times measure the initial document request. These probes do not execute the application.

| Shanghai network | Response times | HTTP status |
|---|---|---|
| China Telecom | 1.922 s, 1.884 s | 200, 200 |
| China Unicom | 1.106 s, 0.834 s | 200, 200 |
| China Mobile | 0.511 s, 0.502 s | 200, 200 |

The service reported **90.79% success and 35 abnormal nodes out of 380** across the wider mainland sample. This point-in-time figure cannot estimate a visitor’s likelihood of success or an uptime guarantee. The service’s generated share link returned 404, so the primary record is the captured table.

![Shanghai broadband results with national exception count](verification/shanghai-broadband.jpg)

## Mainland browser rendering

[Access to China](https://webtest.accesstochina.com/) used one mainland test machine. Inspect the screenshot and request outcomes. The service labelled the first host available even though its only HTTP request failed. Browser background traffic can affect total requests and duration. Render means the service’s initial paint metric. It does not measure readiness for input.

| Time | Host and browser | Successful requests | Render | Load | Evidence |
|---|---|---:|---:|---:|---|
| 02:22:47 | Original site, Chrome | 0/1 | None | Block page | [Report](https://webtest.accesstochina.com/index.php?test=261223_MR_GH) · [403 screen](https://webtest.accesstochina.com/screen_shot.php?test=261223_W0_GJ&run=1) |
| 02:28:29 | GitHub Pages, Chrome | 12/12 | 2.20 s | 3.27 s | [Report](https://webtest.accesstochina.com/index.php?test=261223_9K_GN) · [Invoice](https://webtest.accesstochina.com/screen_shot.php?test=261223_26_GP&run=1) |
| 02:30:23 | GitHub Pages, Edge | 16/16 | 1.70 s | 5.43 s | [Report](https://webtest.accesstochina.com/index.php?test=261223_1H_GS) · [Invoice](https://webtest.accesstochina.com/screen_shot.php?test=261223_SX_GT&run=1) |

The independent cloud Chrome operator opened the public link without sign-in, inspected the receipt, changed tolerance, restored defaults, added the credit, inspected tool calls, recorded a simulated review and tested zero savings in Chinese. The final reset restored +¥1,800. The video played to the end. This interactive test was outside the mainland testing service. One local command-line Chromium attempt to reach the remote page failed with ERR_EMPTY_RESPONSE. Separate HTTPS downloads [matched all ten files](verification/github-pages.txt).

Still to verify on site are peak hours, physical phones, cellular data, Safari, WeChat and a corporate network. Repeat visits without a previous cache. Record carrier, browser, local time, first interaction, decision and reset. Try the same static build on another approved host if access deteriorates. A cached visit helps only after the first successful load.

## Release and rollback

1. Use a clean source checkout and an empty output directory. Run the [acceptance suite](ACCEPTANCE.md), then `python qa/package.py ../edis-static`. Bump the service worker cache revision when its cached files change.
2. The [gh-pages snapshot](https://github.com/dennis-nmlee/enterprise-decision-intelligence-studio/tree/fef4bb53aeedd8ea8108148ac864b78868cb8032) contains the ten package files and an empty `.nojekyll`. Its Git parent records source revision `cc7d2e1`. Pages serves the snapshot at branch root. Keep the application, video, captions and licence together. Never serve the source checkout or runtime data.
3. For an update, fetch the current publication branch into a separate worktree. Compare its contents to the expected manifest, copy in the reviewed release and inspect the staged diff. Use a normal fast-forward push. Preserve main and the release history. Roll back by reverting the release commit, keeping a working snapshot at the branch tip.
4. After the Pages deployment completes, compare each public object with the packaged bytes. With the [browser prerequisites](ACCEPTANCE.md) installed run `python qa/journeys.py --pages` to test the published build. The separate [published browser workflow](../.github/workflows/pages-check.yml) runs on relevant test and operations changes on edis-v2. It operates against the current public version. It cannot certify Shanghai network performance.
