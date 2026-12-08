#!/usr/bin/env python3
"""Validate a security-awareness episode storyboard.json before spending Colab GPU CU."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# Conservative speaking rate for clear corporate training English narration (words/sec)
ESTIMATED_WORDS_PER_SECOND = 2.45  # ~147 WPM
MAX_SUBTITLE_LINES = 2
MAX_SUBTITLE_DISPLAY_WIDTH = 20.5  # Aligns with <= 20 CJK full-width chars per line

VALID_CARD_LAYOUTS = {"title", "metrics", "timeline", "attack_chain", "checklist", "closing"}

# 2026 community-measured Colab CU/hr reference ranges (Google does not publish fixed official rates).
# Always calibrate with TEST_MAX_SHOTS=3 and the Colab top-right live resource panel.
CU_RATES_2026 = {
    "t4": (1.1, 1.2),
    "l4": (1.5, 1.7),
    "a100_40g": (5.3, 5.4),
    "a100_80g": (7.5, 8.9),
    "g4_96g": (6.4, 11.2),
}


def cjk_display_width(text: str) -> float:
    """Estimate visual width where CJK chars count as 1.0 and ASCII chars count as 0.55."""
    width = 0.0
    for ch in text:
        width += 1.0 if ord(ch) > 127 else 0.55
    return width


def estimate_speech_seconds(text: str) -> float:
    words = re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", text)
    pauses = (
        text.count(",") * 0.15
        + text.count("—") * 0.25
        + text.count(":") * 0.20
        + text.count(".") * 0.20
        + text.count("?") * 0.20
    )
    return len(words) / ESTIMATED_WORDS_PER_SECOND + pauses


def format_mmss(total_seconds: float) -> str:
    sec_int = int(round(max(0.0, total_seconds)))
    mm, ss = divmod(sec_int, 60)
    return f"{mm:02d}:{ss:02d}"


def estimate_clip_tokens(text: str) -> int:
    """Approximate CLIP BPE token count (splits punctuation and hyphens to avoid under-counting)."""
    parts = re.findall(r"[A-Za-z0-9]+|[^\sA-Za-z0-9]", text)
    # Long words often split into ~1.15 BPE tokens on average
    return int(round(len(parts) * 1.05)) + 2  # +2 for BOS/EOS


def validate_storyboard(path: Path) -> tuple[list[str], list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not path.exists():
        return [f"Storyboard file not found: {path}"], [], {}

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON syntax: {exc}"], [], {}

    for req_key in ("schema_version", "episode_id", "title_zh", "title_en", "video_spec", "shots"):
        if req_key not in data:
            errors.append(f"Missing top-level required key: '{req_key}'")

    style_anchor = data.get("style_anchor", "")
    negative_prompt = data.get("negative_prompt", "")
    if re.search(r"\bNO\s+[a-zA-Z]+", style_anchor):
        warnings.append(
            "style_anchor contains 'NO ...' negation phrasing; move negative terms to 'negative_prompt' to avoid diffusion artifacts."
        )
    neg_tokens = estimate_clip_tokens(negative_prompt)
    if neg_tokens > 77:
        warnings.append(
            f"negative_prompt has ~{neg_tokens} estimated CLIP tokens (>77); trailing terms may truncate in SDXL/RealVisXL."
        )

    shots = data.get("shots", [])
    if not isinstance(shots, list) or not shots:
        errors.append("'shots' must be a non-empty list")
        return errors, warnings, {}

    video_spec = data.get("video_spec", {})
    ai_max_clip = float(video_spec.get("ai_max_clip_seconds", 5.04))
    shot_pad = float(video_spec.get("shot_pad_seconds", 0.35))

    seen_ids: set[str] = set()
    ai_count = 0
    card_count = 0
    total_est_sec = 0.0

    for idx, shot in enumerate(shots, start=1):
        sid = shot.get("id", f"<missing_id_{idx}>")
        if sid in seen_ids:
            errors.append(f"Duplicate shot id: {sid}")
        seen_ids.add(sid)

        stype = shot.get("type")
        if stype not in ("ai_video", "infographic_card"):
            errors.append(f"[{sid}] Invalid shot type: {stype!r} (expected 'ai_video' or 'infographic_card')")
            continue

        narration = shot.get("narration_en", "").strip()
        if not narration:
            errors.append(f"[{sid}] Missing or empty 'narration_en'")
        est_sec = estimate_speech_seconds(narration)
        total_est_sec += est_sec + shot_pad

        subtitles = shot.get("subtitles_zh")
        if not isinstance(subtitles, list) or not subtitles:
            errors.append(f"[{sid}] 'subtitles_zh' must be a non-empty list of strings")
        else:
            if len(subtitles) > MAX_SUBTITLE_LINES:
                warnings.append(
                    f"[{sid}] Has {len(subtitles)} subtitle lines (recommended <= {MAX_SUBTITLE_LINES})"
                )
            for line_i, line in enumerate(subtitles, start=1):
                w = cjk_display_width(line)
                if w > MAX_SUBTITLE_DISPLAY_WIDTH:
                    warnings.append(
                        f"[{sid}] Subtitle line {line_i} width={w:.1f} exceeds {MAX_SUBTITLE_DISPLAY_WIDTH}: {line!r}"
                    )

        if stype == "ai_video":
            ai_count += 1
            for field in ("image_prompt", "video_prompt"):
                val = shot.get(field, "").strip()
                if not val:
                    errors.append(f"[{sid}] ai_video shot missing '{field}'")
                elif len(val) < 40:
                    warnings.append(f"[{sid}] '{field}' is very short ({len(val)} chars); consider more visual detail")
            # Guard SDXL/RealVisXL CLIP 77-token budget (accounting for commas/hyphens)
            est_pos_tokens = estimate_clip_tokens(f"{shot.get('image_prompt', '')}. {style_anchor}")
            if est_pos_tokens > 77:
                warnings.append(
                    f"[{sid}] image_prompt + style_anchor has ~{est_pos_tokens} estimated CLIP tokens (>77); end of prompt may truncate in SDXL/RealVisXL."
                )
            if "seed" not in shot or not isinstance(shot["seed"], int):
                warnings.append(f"[{sid}] Missing integer 'seed' (reproducibility recommended)")

            if est_sec > ai_max_clip * 1.25:
                errors.append(
                    f"[{sid}] Estimated narration ({est_sec:.2f}s) exceeds 1.25x AI clip budget ({ai_max_clip:.2f}s). Split shot or shorten narration."
                )
            elif est_sec > ai_max_clip * 1.08:
                warnings.append(
                    f"[{sid}] Estimated narration ({est_sec:.2f}s) slightly exceeds single AI clip ({ai_max_clip:.2f}s); gentle speed-retiming will be applied."
                )

        elif stype == "infographic_card":
            card_count += 1
            card = shot.get("card")
            if not isinstance(card, dict):
                errors.append(f"[{sid}] infographic_card shot missing 'card' object")
            else:
                layout = card.get("layout")
                if layout not in VALID_CARD_LAYOUTS:
                    errors.append(f"[{sid}] Unsupported card layout: {layout!r}")
                if not card.get("headline"):
                    errors.append(f"[{sid}] Card missing 'headline'")
                if layout == "closing" and not card.get("contact"):
                    warnings.append(f"[{sid}] Closing card has no 'contact' reporting channel field")

    # 2026 realistic runtime & CU estimates (includes model download + keyframe overhead)
    draft_l4_hours = (0.12 + ai_count * 0.008, 0.18 + ai_count * 0.012)  # ~16-25 min for 19 shots on L4
    l4_prod_hours = (0.35 + ai_count * (4.0 / 60.0), 0.45 + ai_count * (5.8 / 60.0))  # ~1.6-2.3 hr for 19 shots (5B)
    a100_prod_hours = (0.25 + ai_count * (3.5 / 60.0), 0.35 + ai_count * (5.0 / 60.0))  # ~1.4-1.9 hr for 19 shots (5B)
    a14b_prod_hours = (0.45 + ai_count * (5.0 / 60.0), 0.65 + ai_count * (9.0 / 60.0))  # ~2.0-3.5 hr for 19 shots (A14B MoE)

    cu_estimates = {
        "draft_l4_hours": (round(draft_l4_hours[0], 2), round(draft_l4_hours[1], 2)),
        "draft_l4_cu": (
            round(draft_l4_hours[0] * CU_RATES_2026["l4"][0], 2),
            round(draft_l4_hours[1] * CU_RATES_2026["l4"][1], 2),
        ),
        "l4_480p_hours": (round(l4_prod_hours[0], 1), round(l4_prod_hours[1], 1)),
        "l4_480p_cu": (
            round(l4_prod_hours[0] * CU_RATES_2026["l4"][0], 1),
            round(l4_prod_hours[1] * CU_RATES_2026["l4"][1], 1),
        ),
        "a100_40g_720p_hours": (round(a100_prod_hours[0], 1), round(a100_prod_hours[1], 1)),
        "a100_40g_720p_cu": (
            round(a100_prod_hours[0] * CU_RATES_2026["a100_40g"][0], 1),
            round(a100_prod_hours[1] * CU_RATES_2026["a100_40g"][1], 1),
        ),
        "a100_80g_720p_cu": (
            round(a100_prod_hours[0] * CU_RATES_2026["a100_80g"][0], 1),
            round(a100_prod_hours[1] * CU_RATES_2026["a100_80g"][1], 1),
        ),
        "a14b_hours": (round(a14b_prod_hours[0], 1), round(a14b_prod_hours[1], 1)),
        "a14b_cu": (
            round(a14b_prod_hours[0] * CU_RATES_2026["g4_96g"][0], 1),
            round(a14b_prod_hours[1] * CU_RATES_2026["g4_96g"][1], 1),
        ),
    }

    summary = {
        "episode_id": data.get("episode_id"),
        "total_shots": len(shots),
        "ai_video_shots": ai_count,
        "infographic_card_shots": card_count,
        "estimated_duration_seconds": round(total_est_sec, 1),
        "estimated_duration_mmss": format_mmss(total_est_sec),
        "cu_estimates": cu_estimates,
    }
    return errors, warnings, summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate storyboard.json and estimate Colab CU cost.")
    parser.add_argument("storyboard", type=Path, help="Path to storyboard.json")
    args = parser.parse_args()

    errors, warnings, summary = validate_storyboard(args.storyboard)

    print("=== Storyboard Validation Report ===")
    if summary:
        print(f"Episode ID         : {summary['episode_id']}")
        print(f"Total Shots        : {summary['total_shots']} ({summary['ai_video_shots']} AI video + {summary['infographic_card_shots']} infographic cards)")
        print(f"Estimated Runtime  : {summary['estimated_duration_seconds']}s (~{summary['estimated_duration_mmss']})")
        cu = summary["cu_estimates"]
        print("Estimated Colab Runtime & CU (2026 參考費率，建議先以 ONLY_SHOTS='S02' 或 TEST_MAX_SHOTS=3 實測校正):")
        print(f"  - Draft Preview (L4 Keyframe Ken Burns)       : ~{cu['draft_l4_hours'][0]*60:.0f}–{cu['draft_l4_hours'][1]*60:.0f} min -> ~{cu['draft_l4_cu'][0]} – {cu['draft_l4_cu'][1]} CU")
        print(f"  - Wan2.2-5B Balanced (L4 24GB, 480P->720P)    : ~{cu['l4_480p_hours'][0]}–{cu['l4_480p_hours'][1]} hr -> ~{cu['l4_480p_cu'][0]} – {cu['l4_480p_cu'][1]} CU")
        print(f"  - Wan2.2-5B 720P (A100 40GB / 80GB)           : ~{cu['a100_40g_720p_hours'][0]}–{cu['a100_40g_720p_hours'][1]} hr -> ~{cu['a100_40g_720p_cu'][0]}–{cu['a100_40g_720p_cu'][1]} / {cu['a100_80g_720p_cu'][0]}–{cu['a100_80g_720p_cu'][1]} CU")
        print(f"  - Wan2.2-I2V-A14B MoE (A100 80GB / G4 96GB)   : ~{cu['a14b_hours'][0]}–{cu['a14b_hours'][1]} hr -> ~{cu['a14b_cu'][0]} – {cu['a14b_cu'][1]} CU")

    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for w in warnings:
            print(f"  [WARN] {w}")

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for e in errors:
            print(f"  [ERR]  {e}")
        return 1

    print("\nStatus: PASS (ready for Google Colab workflow)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
