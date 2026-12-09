"""可重复的 OpenAlex Range 采集。

每次都重新请求同一个对象的同一个字节范围，解压并计数。
只有 SHA-256 与正式采集完全一致时才算复现成功。
失败或字节变化时，不覆盖已经保存的正式文件。
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

from range_preview import (
    OBJECT_KEY,
    RANGE_END,
    RANGE_START,
    decompress_gzip_prefix,
    expected_length,
    parse_jsonl,
    range_header,
    summarize,
)

ROOT = Path(__file__).resolve().parents[1]
FORMAL_SHA256 = "12c541206ae41bf2e4dae2586b480ef9ee5d89cfa130d71a1082e765a24f50a2"
FORMAL_LINES = 3822
FORMAL_INCOMPLETE_TAIL = 1
FORMAL_VALID = 3732
URLS = [
    f"https://openalex.s3.amazonaws.com/{OBJECT_KEY}",
    f"https://openalex.s3.us-east-1.amazonaws.com/{OBJECT_KEY}",
]
ATTEMPTS = 2
USER_AGENT = "p05-papers-collect"


def say(message: str) -> None:
    print(message, flush=True)


def download(url: str) -> tuple[bytes, dict]:
    response = requests.get(
        url,
        headers={"Range": range_header(), "Accept-Encoding": "identity", "User-Agent": USER_AGENT},
        timeout=180,
        stream=True,
    )
    try:
        status = response.status_code
        info = {
            "url": url,
            "final_url": response.url,
            "http_status": status,
            "content_range": response.headers.get("Content-Range", ""),
            "content_length": response.headers.get("Content-Length", ""),
        }
        if status != 206:
            return b"", {**info, "error": "响应不是 206 Partial Content，已停止读取正文"}
        chunks: list[bytes] = []
        received = 0
        limit = expected_length()
        next_report = 1024 * 1024
        for chunk in response.iter_content(64 * 1024):
            if not chunk:
                continue
            if received + len(chunk) > limit:
                return b"", {**info, "error": "响应超过请求的 Range，已中止"}
            chunks.append(chunk)
            received += len(chunk)
            if received >= next_report:
                say(f"    已接收 {received:,} / {limit:,} 字节")
                next_report += 1024 * 1024
        return b"".join(chunks), {**info, "error": ""}
    finally:
        response.close()


def fetch_with_retries() -> tuple[bytes, dict]:
    last_error = "没有可尝试的地址"
    last_info: dict = {}
    for attempt in range(1, ATTEMPTS + 1):
        for url in URLS:
            say(f"[1] 第 {attempt} 轮请求 {url}")
            say(f"    Range: {range_header()}")
            try:
                raw, info = download(url)
            except requests.RequestException as error:
                last_error = f"网络错误：{error.__class__.__name__}"
                last_info = {"url": url, "error": last_error}
                say(f"    失败：{last_error}")
                continue
            if info.get("error"):
                last_error = info["error"]
                last_info = info
                say(f"    失败：{last_error}；HTTP {info.get('http_status')}")
                continue
            return raw, info
        if attempt < ATTEMPTS:
            time.sleep(2)
    return b"", {**last_info, "error": last_error}


def restore_formal_files(raw: bytes, records: list[dict]) -> None:
    raw_dir = ROOT / "data" / "raw"
    jsonl_dir = ROOT / "data" / "jsonl"
    raw_dir.mkdir(parents=True, exist_ok=True)
    jsonl_dir.mkdir(parents=True, exist_ok=True)
    stem = f"openalex_works_updated_date_2026-10-01_part_0000_bytes_{RANGE_START}-{RANGE_END}"
    bin_path = raw_dir / f"{stem}.bin"
    jsonl_path = jsonl_dir / f"{stem}.jsonl"
    if not bin_path.is_file() or hashlib.sha256(bin_path.read_bytes()).hexdigest() != FORMAL_SHA256:
        bin_path.write_bytes(raw)
        say(f"[6] 正式 .bin 缺失或校验不一致，已用这次复现结果写回 {bin_path.relative_to(ROOT)}")
    if not jsonl_path.is_file():
        with jsonl_path.open("w", encoding="utf-8", newline="\n") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        say(f"[6] 正式 JSONL 缺失，已写回 {jsonl_path.relative_to(ROOT)}")


def append_reproduction(record: dict) -> None:
    sample = ROOT / "data" / "sample"
    sample.mkdir(parents=True, exist_ok=True)
    path = sample / "reproductions.jsonl"
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    say("OpenAlex works 快照复现采集")
    say(f"对象键：{OBJECT_KEY}")
    raw, info = fetch_with_retries()
    if info.get("error"):
        say(f"采集失败：{info['error']}")
        say("正式文件没有被覆盖。")
        return 1
    digest = hashlib.sha256(raw).hexdigest()
    gzip_magic = raw[:2] == b"\x1f\x8b"
    say(f"[2] HTTP {info['http_status']}  Content-Range: {info['content_range']}")
    say(f"[3] 收到 {len(raw):,} 字节，gzip 文件头：{gzip_magic}")
    say(f"[4] SHA-256：{digest}")
    if digest != FORMAL_SHA256 or len(raw) != expected_length() or not gzip_magic:
        unexpected = ROOT / "data" / "raw" / "unexpected"
        unexpected.mkdir(parents=True, exist_ok=True)
        (unexpected / f"{digest}.bin").write_bytes(raw)
        say("[4] 与正式采集的 SHA-256 不一致，或字节数不对。")
        say("正式 .bin 和 JSONL 没有被覆盖。这次响应另存在 data/raw/unexpected/。")
        return 2
    say("[4] 与 2026-12-07 正式采集的 SHA-256 一致。")
    records, errors, tail = parse_jsonl(decompress_gzip_prefix(raw))
    summary = summarize(records)
    say(f"[5] 完整 JSON {len(records):,} 行，解析失败 {errors} 行，末尾不完整行 {tail}。")
    say(f"[5] 有效唯一作品 {summary['valid_unique_works']:,} 条。")
    same_counts = (
        len(records) == FORMAL_LINES
        and tail == FORMAL_INCOMPLETE_TAIL
        and errors == 0
        and summary["valid_unique_works"] == FORMAL_VALID
    )
    if not same_counts:
        say("[5] 字节一致，但解析条数与正式采集不同。正式文件没有被覆盖。")
        return 3
    restore_formal_files(raw, records)
    record = {
        "ran_at": started,
        "url": info.get("final_url") or info.get("url"),
        "http_status": info["http_status"],
        "content_range": info["content_range"],
        "bytes_received": len(raw),
        "sha256": digest,
        "matches_formal_collection": True,
        "parsed_complete_json_lines": len(records),
        "incomplete_tail_lines": tail,
        "valid_unique_works": summary["valid_unique_works"],
    }
    append_reproduction(record)
    say("[6] 复现成功。同一次 Range 再次取得了同一份字节。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
