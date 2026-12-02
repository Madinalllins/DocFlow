# Interface walkthrough

[Watch the recording](interface-demo.mp4) (approximately 62 seconds, 1920 × 1020, H.264, 7.6 MB). Open the video file on GitHub; use its download control if your browser does not offer playback. The recording is available in this public portfolio repository.

## What the recording shows

| Approximate time | Visible interaction |
| --- | --- |
| 00:00–00:10 | Configure the AI provider; the token field is masked |
| 00:10–00:20 | Load a source document and connect its headings to template sections |
| 00:20–00:29 | Inspect and change transfer rules, including object-transfer options |
| 00:29–00:55 | Start assembly and observe job progress and messages |
| 00:55–01:02 | Observe completion and download the DOCX |

## Visual section mapping

![Source headings, template headings and mapping connections](section-mapping.png)

The editor displays source headings on the left and template headings on the right. Connections and per-link indicators make the mapping visible. Displayed percentages are similarity indicators, not measured accuracy or calibrated probabilities.

## Transfer-rule editor

![Transfer-rule dialog with table and figure options](transfer-rule.png)

The dialog exposes a processing rule and independent table/figure transfer options for a selected link.

## Scope and version note

This author-provided recording documents an earlier UI revision, rather than a fresh end-to-end verification of the published source. Some labels and behavior differ. Notably, the recording shows a semantic-review rejection message alongside a completed job; the current pipeline stops assembly when semantic review rejects a fragment. The footage is preserved in sequence, including its warnings. It does not establish the correctness of the downloaded document, model quality or current-build behavior.

For verified automated checks and remaining limitations, see [the technical audit](../AUDIT.md). Real-model quality still requires a reproducible evaluation with reviewed inputs and outputs.

## Media preparation

The source recording was preserved outside the repository. The published MP4 retains the complete video stream without re-encoding or trimming. Its silent audio track was omitted, container metadata was stripped, and streaming metadata was moved to the beginning for playback. Both screenshots are unmodified frames extracted at approximately 00:18 and 00:22.

Sampled frames, the settings screen, visible filenames and container metadata were reviewed before upload. The sampled credential field is masked; the visible document names are generic. No credentials or private document bodies were observed in the reviewed frames. This is a visual review, not an exhaustive forensic guarantee.
