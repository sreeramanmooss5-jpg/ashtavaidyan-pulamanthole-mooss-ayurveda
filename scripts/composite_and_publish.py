import hashlib
import json
import os
import sys
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[1]
LOGOS_DIR = REPO_ROOT / "assets" / "logos"
IMG_DIR = REPO_ROOT / "assets" / "img"
PLATES_DIR = REPO_ROOT / "assets" / "plates"
OUT_DIR = REPO_ROOT / "assets" / "published"
STATE_FILE = REPO_ROOT / "state" / "posted_hashes.json"

BANNED_CLAIM_TERMS = ("cure", "100% relief", "guaranteed", "permanent fix", "moossy", "srd ayurveda")

ACCOUNT_RULES = {
    "agniayurveda_2026": {
        "mode": "dual_logo_nagercoil",
        "footer_phone": "+91 73050 60773",
    },
    "sarvaroga_nivarana_temple": {
        "mode": "temple_exempt",
        "footer_phone": None,
    },
    "ayurveda_pulamantholemooss": {
        "mode": "mooss_horizontal",
        "footer_phone": None,
    },
    "pulamantholemoosstvm": {
        "mode": "mooss_horizontal",
        "footer_phone": None,
    },
    "mooss.ayurveda": {
        "mode": "mooss_horizontal",
        "footer_phone": None,
    },
    "vedic.bloom": {
        "mode": "mooss_plus_vedic_bloom",
        "footer_phone": None,
    },
    "inherited_clinic": {
        "mode": "mooss_plus_pmic",
        "footer_phone": None,
    },
    "ayurveda_thanal_foundation": {
        "mode": "mooss_horizontal",
        "footer_phone": None,
    },
}


def resolve_asset_path(*candidates: Path) -> Path:
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def get_required_logos(mode: str) -> list[Path]:
    mooss_horiz = resolve_asset_path(
        LOGOS_DIR / "Official_Logo_Pulamanthole_Mooss_Horizontal_Transparent.png",
        IMG_DIR / "Official_Logo_Pulamanthole_Mooss_Horizontal_Transparent.png",
    )
    agni_logo = resolve_asset_path(
        LOGOS_DIR / "agni_ayurveda_hospital_logo.jpg",
        IMG_DIR / "agni_ayurveda_hospital_logo.jpg",
        IMG_DIR / "agni ayurveda hospital logo.jpg",
    )
    pmic_logo = resolve_asset_path(
        LOGOS_DIR / "Official_Logo_PMIC_Inherited_Horizontal_DarkBG.png",
        IMG_DIR / "Official_Logo_PMIC_Inherited_Horizontal_DarkBG.png",
    )
    vedic_bloom_logo = resolve_asset_path(
        LOGOS_DIR / "vedic_bloom_logo.jpg",
        LOGOS_DIR / "vedic_bloom_logo.png",
        IMG_DIR / "vedic bloom Final Out-01.jpg",
        IMG_DIR / "vedic_bloom_logo.jpg",
    )

    if mode == "dual_logo_nagercoil":
        return [mooss_horiz, agni_logo]
    if mode == "mooss_horizontal":
        return [mooss_horiz]
    if mode == "mooss_plus_vedic_bloom":
        return [mooss_horiz, vedic_bloom_logo]
    if mode == "mooss_plus_pmic":
        return [mooss_horiz, pmic_logo]
    if mode == "temple_exempt":
        return []
    raise ValueError(f"Unsupported logo mode: {mode}")


def validate_logo_rules_for_account(handle: str, rule: dict) -> None:
    mode = rule["mode"]
    required_logos = get_required_logos(mode)
    missing = [str(p) for p in required_logos if not p.exists()]
    if missing:
        raise FileNotFoundError(
            f"Logo gate failed for {handle} (mode={mode}): missing {', '.join(missing)}"
        )
    if mode == "dual_logo_nagercoil" and not rule.get("footer_phone"):
        raise ValueError(f"Logo gate failed for {handle}: missing Nagercoil footer phone")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"hashes": [], "topics": {}}


ALLOWED_LAYOUT_GRIDS = (
    "editorial_split_left",
    "editorial_split_right",
    "monograph_top_frame",
    "archive_inset_bottom",
    "field_note_asymmetric",
)
BLOCKED_PROVENANCE_TAGS = ("synthetic_face", "stock_template", "ai_gloss", "bni_photo")


def validate_provenance_and_layout(item: dict, state: dict, handle: str) -> None:
    provenance = str(item.get("provenance_tag", "verified_shoot")).lower()
    for bad in BLOCKED_PROVENANCE_TAGS:
        if bad in provenance:
            raise ValueError(f"Blocked unverified asset provenance for {handle}: {provenance}")
    if not item.get("plate_sha256") and os.getenv("REQUIRE_PLATE_SHA256", "false").lower() == "true":
        raise ValueError(f"Missing plate_sha256 provenance manifest entry for {handle}")
    layout_grid = item.get("layout_grid", "editorial_split_left")
    if layout_grid not in ALLOWED_LAYOUT_GRIDS:
        raise ValueError(f"Invalid layout_grid '{layout_grid}' for {handle}")
    last_grids = state.setdefault("last_layout_grids", {})
    if last_grids.get(handle) == layout_grid:
        raise ValueError(f"Consecutive duplicate layout_grid '{layout_grid}' blocked for {handle}")
    last_grids[handle] = layout_grid


def validate_caption(caption: str, mode: str) -> None:
    lower = caption.lower()
    for term in BANNED_CLAIM_TERMS:
        if term in lower:
            raise ValueError(f"Blocked non-compliant caption term: {term}")
    if mode == "dual_logo_nagercoil" and "+91 73050 60773" not in caption:
        raise ValueError("Nagercoil caption missing mandatory +91 73050 60773 footer/contact")


def paste_fitted(canvas: Image.Image, logo_path: Path, box: tuple[int, int, int, int]) -> None:
    if not logo_path.exists():
        raise FileNotFoundError(f"Missing required official logo: {logo_path}")
    x0, y0, x1, y1 = box
    max_w, max_h = x1 - x0, y1 - y0
    logo = Image.open(logo_path).convert("RGBA")
    scale = min(max_w / logo.width, max_h / logo.height)
    resized = logo.resize(
        (max(1, int(logo.width * scale)), max(1, int(logo.height * scale))),
        Image.Resampling.LANCZOS,
    )
    offset_x = x0 + (max_w - resized.width) // 2
    offset_y = y0 + (max_h - resized.height) // 2
    canvas.alpha_composite(resized, (offset_x, offset_y))


def composite_poster(handle: str, plate_path: Path, out_path: Path) -> None:
    rule = ACCOUNT_RULES.get(handle, {"mode": "mooss_horizontal", "footer_phone": None})
    validate_logo_rules_for_account(handle, rule)
    base = Image.open(plate_path).convert("RGBA").resize((1080, 1350), Image.Resampling.LANCZOS)

    mode = rule["mode"]
    if mode != "temple_exempt":
        header_bar = Image.new("RGBA", (1080, 130), (248, 245, 238, 235))
        base.alpha_composite(header_bar, (0, 0))

    required_logos = get_required_logos(mode)

    if mode == "dual_logo_nagercoil":
        paste_fitted(base, required_logos[0], (36, 18, 520, 112))
        paste_fitted(base, required_logos[1], (680, 16, 1044, 114))
    elif mode == "mooss_horizontal":
        paste_fitted(base, required_logos[0], (36, 18, 620, 112))
    elif mode == "mooss_plus_vedic_bloom":
        paste_fitted(base, required_logos[0], (36, 18, 520, 112))
        paste_fitted(base, required_logos[1], (640, 18, 1044, 112))
    elif mode == "mooss_plus_pmic":
        paste_fitted(base, required_logos[0], (36, 18, 520, 112))
        paste_fitted(base, required_logos[1], (640, 18, 1044, 112))
    elif mode == "temple_exempt":
        pass

    if rule.get("footer_phone"):
        strip_h = 68
        footer = Image.new("RGBA", (1080, strip_h), (23, 74, 58, 255))
        base.alpha_composite(footer, (0, 1350 - strip_h))
        draw = ImageDraw.Draw(base)
        font = ImageFont.load_default()
        text = rule["footer_phone"]
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(((1080 - tw) // 2, 1350 - strip_h + 26), text, fill=(248, 245, 238, 255), font=font)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(out_path, "JPEG", quality=95)


def publish_instagram_image(ig_user_id: str, token: str, image_url: str, caption: str, version: str) -> str:
    create_resp = requests.post(
        f"https://graph.instagram.com/{version}/{ig_user_id}/media",
        data={"image_url": image_url, "caption": caption, "access_token": token},
        timeout=30,
    )
    create_resp.raise_for_status()
    creation_id = create_resp.json()["id"]

    pub_resp = requests.post(
        f"https://graph.instagram.com/{version}/{ig_user_id}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=30,
    )
    pub_resp.raise_for_status()
    return pub_resp.json()["id"]


def main() -> None:
    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
    version = os.getenv("IG_GRAPH_VERSION", "v21.0")
    base_url = os.environ["PUBLIC_BASE_URL"]
    accounts = json.loads(os.environ.get("IG_ACCOUNTS_JSON", "[]"))

    # Pre-flight logo rule check for all configured accounts before any compositing or publishing
    for handle, rule in ACCOUNT_RULES.items():
        validate_logo_rules_for_account(handle, rule)

    state = load_state()
    seen_hashes = set(state["hashes"])

    for item in accounts:
        handle = item["handle"]
        rule = ACCOUNT_RULES.get(handle, {"mode": "mooss_horizontal", "footer_phone": None})
        validate_logo_rules_for_account(handle, rule)

        topic = item["topic"]
        caption = item["caption"]
        plate_path = resolve_asset_path(
            PLATES_DIR / item["plate_file"],
            IMG_DIR / item["plate_file"],
        )

        validate_provenance_and_layout(item, state, handle)
        validate_caption(caption, rule["mode"])

        used_topics = state["topics"].setdefault(handle, [])
        if topic in used_topics:
            print(f"SKIP {handle}: repeat topic '{topic}'")
            continue

        out_name = f"{handle}_{item['date']}.jpg"
        out_path = OUT_DIR / out_name
        composite_poster(handle, plate_path, out_path)

        digest = sha256_file(out_path)
        if digest in seen_hashes:
            print(f"SKIP {handle}: duplicate graphic hash {digest[:12]}")
            continue

        image_url = f"{base_url}/{out_name}"
        if dry_run:
            print(f"DRY_RUN OK {handle}: {image_url}")
            continue

        media_id = publish_instagram_image(item["ig_user_id"], item["token"], image_url, caption, version)
        seen_hashes.add(digest)
        used_topics.append(topic)
        print(f"PUBLISHED {handle}: media_id={media_id} url={image_url}")

    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    state["hashes"] = sorted(seen_hashes)
    STATE_FILE.write_text(json.dumps(state, indent=2))


if __name__ == "__main__":
    main()
