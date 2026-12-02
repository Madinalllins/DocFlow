# Current interface demonstration

[Watch the current browser recording](current/interface-current.webm).

The recording is produced by `python -m scripts.browser_smoke` against the current source and a fresh temporary data directory. It uses a real browser and the included synthetic documents. It covers loading the example, editing a mapping rule, returning to direct transfer, assembling/downloading DOCX and displaying a genuinely unavailable-provider error. No model response is mocked or shown as successful AI inference.

![Current section mapping](current/mapping.png)

![Current transfer-rule dialog](current/rule.png)

![Completed direct-transfer job](current/completed.png)

![Unavailable-provider error](current/provider-error.png)

[Machine-readable smoke result](current/smoke.json). Browser JavaScript errors are asserted absent. A malformed DOCX is also rejected through the real API. Semantic-rejection/fail-closed behavior is tested separately using a controlled HTTP service in the automated integration suite; this direct-transfer recording does not demonstrate semantic quality.

To reproduce on a machine with Playwright Chromium:

```sh
python -m pip install -r requirements-evaluation.txt
python -m playwright install chromium ffmpeg
python -m scripts.browser_smoke
```

Alternatively set `DOCFLOW_BROWSER_EXE` to an installed Chrome/Edge executable. Generated source recordings are kept in temporary directories; only the named current video and selected screenshots belong in Git. No runtime documents or credentials are included.

## Earlier author-provided recording

[Earlier 62-second recording](interface-demo.mp4) · [Earlier mapping screenshot](section-mapping.png) · [Earlier rule screenshot](transfer-rule.png).

This recording was supplied by the author and retained for historical context. It captures a previous UI revision; the semantic-review warning shown alongside a completed job differs from the current fail-closed pipeline. It is not evidence of current-build correctness or AI quality. The full video stream was retained without re-encoding or trimming; its silent audio track was removed. The original source file remains outside the repository unchanged.
