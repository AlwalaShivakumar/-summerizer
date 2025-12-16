from __future__ import annotations


def _fmt_ts(ms: int) -> str:
    s, ms_rem = divmod(ms, 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d}.{ms_rem:03d}"


def write_vtt(*, segments: list[dict], out_path: str) -> None:
    lines = ["WEBVTT", ""]
    for i, seg in enumerate(segments, start=1):
        start = _fmt_ts(int(seg.get("start_ms") or 0))
        end = _fmt_ts(int(seg.get("end_ms") or 0))
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
