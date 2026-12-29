#!/usr/bin/env python3
"""Bundle the Cat Companion web frontend and compiled WASM into a single offline HTML artifact."""
from __future__ import annotations

import argparse
import base64
import re
import sys
from pathlib import Path

WASM_MAGIC = b"\x00asm"

STYLESHEET_LINK_RE = re.compile(
    r'<link\s+rel=["\']stylesheet["\']\s+href=["\'](?:\./)?styles\.css["\']\s*/?>',
    re.IGNORECASE,
)

SCRIPT_BUNDLE_RE = re.compile(
    r'<script\s+src=["\'](?:\./)?renderer\.js["\']\s*></script>\s*'
    r'<script\s+src=["\'](?:\./)?audio\.js["\']\s*></script>\s*'
    r'<script\s+src=["\'](?:\./)?app\.js["\']\s*></script>',
    re.IGNORECASE,
)

EXTERNAL_TAG_RE = re.compile(
    r"<(?:script|link)\b[^>]*(?:src|href)\s*=\s*[\"'][^\"']*[\"'][^>]*>",
    re.IGNORECASE,
)

REMOTE_URL_TAG_RE = re.compile(
    r"<(?:script|link)\b[^>]*\b(?:https?:)?//[^>]*>",
    re.IGNORECASE,
)


def escape_inline_close_tag(content: str, tag_name: str) -> str:
    return re.sub(
        rf"</({tag_name})",
        r"<\/\1",
        content,
        flags=re.IGNORECASE,
    )


def read_required_text(path: Path) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"Missing required web asset: {path}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError(f"Web asset is empty: {path}")
    return text


def bundle_artifact(wasm_path: Path, web_dir: Path, out_path: Path) -> tuple[int, int, int]:
    if not wasm_path.is_file():
        raise FileNotFoundError(f"Missing compiled WASM binary: {wasm_path}")

    wasm_bytes = wasm_path.read_bytes()
    if len(wasm_bytes) < 8 or not wasm_bytes.startswith(WASM_MAGIC):
        raise ValueError(
            f"Invalid WebAssembly binary (missing \\0asm magic header): {wasm_path}"
        )

    index_html = read_required_text(web_dir / "index.html")
    styles_css = escape_inline_close_tag(read_required_text(web_dir / "styles.css"), "style")
    renderer_js = escape_inline_close_tag(read_required_text(web_dir / "renderer.js"), "script")
    audio_js = escape_inline_close_tag(read_required_text(web_dir / "audio.js"), "script")
    app_js = escape_inline_close_tag(read_required_text(web_dir / "app.js"), "script")

    if not STYLESHEET_LINK_RE.search(index_html):
        raise ValueError("index.html is missing expected <link rel=\"stylesheet\" href=\"./styles.css\"> tag.")
    if not SCRIPT_BUNDLE_RE.search(index_html):
        raise ValueError(
            "index.html is missing expected ordered script tags: renderer.js -> audio.js -> app.js."
        )

    wasm_b64 = base64.b64encode(wasm_bytes).decode("ascii")

    inline_style = f"<style>\n{styles_css.rstrip()}\n  </style>"
    inline_scripts = "\n  ".join(
        [
            f'<script>window.__CAT_WASM_BASE64__ = "{wasm_b64}";</script>',
            f"<script>\n{renderer_js.rstrip()}\n  </script>",
            f"<script>\n{audio_js.rstrip()}\n  </script>",
            f"<script>\n{app_js.rstrip()}\n  </script>",
        ]
    )

    bundled = STYLESHEET_LINK_RE.sub(lambda _m: inline_style, index_html, count=1)
    bundled = SCRIPT_BUNDLE_RE.sub(lambda _m: inline_scripts, bundled, count=1)

    verify_bundled_html(bundled)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_bytes = bundled.replace("\r\n", "\n").encode("utf-8")
    out_path.write_bytes(out_bytes)
    return len(wasm_bytes), len(wasm_b64), len(out_bytes)


def verify_bundled_html(html: str) -> None:
    remote_matches = REMOTE_URL_TAG_RE.findall(html)
    if remote_matches:
        raise ValueError(f"External URL tag remained in bundled HTML: {remote_matches[0]}")

    external_matches = EXTERNAL_TAG_RE.findall(html)
    if external_matches:
        raise ValueError(f"Uninlined <script>/<link> tag remained in bundled HTML: {external_matches[0]}")

    style_pos = html.find("<style>")
    wasm_pos = html.find("window.__CAT_WASM_BASE64__")
    if style_pos < 0 or wasm_pos < 0 or style_pos >= wasm_pos:
        raise ValueError("Bundled HTML asset order check failed (expected styles.css before WASM base64).")


def parse_args(argv: list[str]) -> argparse.Namespace:
    default_web_dir = Path(__file__).resolve().parent.parent / "web"
    parser = argparse.ArgumentParser(
        description="Bundle Cat Companion frontend and WASM into a standalone offline HTML artifact."
    )
    parser.add_argument("--wasm", required=True, type=Path, help="Path to compiled cat_wasm.wasm binary.")
    parser.add_argument("--out", required=True, type=Path, help="Destination path for standalone HTML artifact.")
    parser.add_argument(
        "--web-dir",
        type=Path,
        default=default_web_dir,
        help="Directory containing index.html, styles.css, renderer.js, audio.js, and app.js.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        wasm_size, b64_size, html_size = bundle_artifact(args.wasm, args.web_dir, args.out)
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"bundle_artifact error: {exc}", file=sys.stderr)
        return 1

    print(
        f"WASM binary: {wasm_size} bytes ({wasm_size / 1024:.1f} KB, base64 {b64_size} bytes)"
    )
    print(f"Bundled HTML: {html_size} bytes ({html_size / 1024:.1f} KB) -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
