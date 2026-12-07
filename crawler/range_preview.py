"""阶段一数据源预跑：对 OpenAlex works 快照做一次受控 HTTP Range 请求。

只读取对象开头的连续字节，把响应原样存成 .bin，再用 gzip 流式解压保留完整 JSON 行。
这不是整对象下载，也不校验 gzip 尾部 CRC。
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
BUCKET = "openalex"
OBJECT_KEY = "data/jsonl/works/updated_date=2026-10-01/part_0000.gz"
OBJECT_URL = f"https://{BUCKET}.s3.amazonaws.com/{OBJECT_KEY}"
RANGE_START = 0
RANGE_END = 8_388_607
USER_AGENT = "p05-papers-phase1-preview"
SIX_FIELDS = {
    "27": "Medicine",
    "22": "Engineering",
    "33": "Social Sciences",
    "31": "Physics and Astronomy",
    "13": "Biochemistry, Genetics and Molecular Biology",
    "25": "Materials Science",
}
PREVIEW_LIMIT = 20


def range_header() -> str:
    return f"bytes={RANGE_START}-{RANGE_END}"


def expected_length() -> int:
    return RANGE_END - RANGE_START + 1


def field_id_of(work: dict) -> str:
    field = (work.get("primary_topic") or {}).get("field") or {}
    raw = str(field.get("id") or "")
    return raw.rstrip("/").split("/")[-1]


def field_name_of(work: dict) -> str:
    field = (work.get("primary_topic") or {}).get("field") or {}
    return str(field.get("display_name") or "")


def decompress_gzip_prefix(raw: bytes) -> bytes:
    """解压可能被截断的 gzip 前缀，保留已经解出的字节。"""
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    output = bytearray()
    step = 64 * 1024
    for offset in range(0, len(raw), step):
        try:
            output += decoder.decompress(raw[offset : offset + step])
        except zlib.error:
            break
    try:
        output += decoder.flush()
    except zlib.error:
        pass
    return bytes(output)


def parse_jsonl(payload: bytes) -> tuple[list[dict], int, int]:
    records: list[dict] = []
    errors = 0
    incomplete_tail = 0
    buffer = payload
    while True:
        newline = buffer.find(b"\n")
        if newline < 0:
            break
        line = buffer[:newline]
        buffer = buffer[newline + 1 :]
        if not line.strip():
            continue
        try:
            records.append(json.loads(line.decode("utf-8")))
        except (UnicodeDecodeError, json.JSONDecodeError):
            errors += 1
    if buffer.strip():
        incomplete_tail = 1
    return records, errors, incomplete_tail


def preview_row(work: dict) -> dict:
    authorships = work.get("authorships") or []
    abstract = work.get("abstract_inverted_index")
    referenced = work.get("referenced_works") or []
    return {
        "work_id": work.get("id") or "",
        "doi": work.get("doi") or "",
        "title": work.get("title") or "",
        "publication_date": work.get("publication_date") or "",
        "updated_date": work.get("updated_date") or "",
        "type": work.get("type") or "",
        "language": work.get("language") or "",
        "field_id": field_id_of(work),
        "field_name": field_name_of(work),
        "cited_by_count": work.get("cited_by_count"),
        "has_abstract": bool(abstract),
        "authorship_count": len(authorships),
        "referenced_works_count": len(referenced),
    }


def split_name(publication_date: str) -> str:
    if len(publication_date) < 4 or not publication_date[:4].isdigit():
        return "unknown"
    year = int(publication_date[:4])
    if year < 2011:
        return "train_before_2011"
    if year <= 2019:
        return "valid_2011_2019"
    return "test_2020_onward"


def summarize(records: list[dict]) -> dict:
    seen: set[str] = set()
    duplicate_ids = 0
    valid_ids: set[str] = set()
    nonempty_dois: set[str] = set()
    field_counts: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    missing = Counter()
    years: list[int] = []
    english_six = 0

    for work in records:
        work_id = str(work.get("id") or "").strip()
        title = str(work.get("title") or "").strip()
        publication_date = str(work.get("publication_date") or "").strip()
        if not work_id:
            missing["id"] += 1
            continue
        if work_id in seen:
            duplicate_ids += 1
            continue
        seen.add(work_id)
        if not title:
            missing["title"] += 1
        if not publication_date:
            missing["publication_date"] += 1
        doi = str(work.get("doi") or "").strip()
        if doi:
            nonempty_dois.add(doi)
        if not (work_id and title and publication_date):
            continue
        valid_ids.add(work_id)
        if len(publication_date) >= 4 and publication_date[:4].isdigit():
            years.append(int(publication_date[:4]))
        field_id = field_id_of(work)
        language = str(work.get("language") or "")
        if language == "en" and field_id in SIX_FIELDS:
            english_six += 1
            field_counts[f"{field_id}:{SIX_FIELDS[field_id]}"] += 1
            split_counts[split_name(publication_date)] += 1

    return {
        "unique_work_ids": len(seen),
        "duplicate_work_ids": duplicate_ids,
        "valid_unique_works": len(valid_ids),
        "nonempty_unique_dois": len(nonempty_dois),
        "missing_among_identified_works": dict(missing),
        "publication_year_min": min(years) if years else None,
        "publication_year_max": max(years) if years else None,
        "english_six_field_candidates_in_this_prefix": english_six,
        "english_six_field_counts": dict(field_counts),
        "english_six_field_time_split_in_this_prefix": dict(split_counts),
    }


def self_test() -> None:
    lines = [
        {"id": "https://openalex.org/W1", "title": "Alpha", "publication_date": "2001-01-01", "language": "en", "primary_topic": {"field": {"id": "https://openalex.org/fields/27", "display_name": "Medicine"}}},
        {"id": "https://openalex.org/W2", "title": "Beta", "publication_date": "2022-05-01", "language": "en", "primary_topic": {"field": {"id": "https://openalex.org/fields/22", "display_name": "Engineering"}}},
    ]
    raw_text = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in lines).encode("utf-8")
    compressed = gzip.compress(raw_text)
    records, errors, tail = parse_jsonl(decompress_gzip_prefix(compressed))
    if errors or tail or [item["id"] for item in records] != [item["id"] for item in lines]:
        raise RuntimeError("完整 gzip 自测未通过")
    truncated = decompress_gzip_prefix(compressed[:-12] if len(compressed) > 24 else compressed[:8])
    parse_jsonl(truncated)
    if field_id_of(lines[0]) != "27":
        raise RuntimeError("学科编号解析未通过")


def fetch_range() -> tuple[bytes, dict]:
    response = requests.get(
        OBJECT_URL,
        headers={"Range": range_header(), "Accept-Encoding": "identity", "User-Agent": USER_AGENT},
        timeout=180,
        stream=True,
    )
    try:
        status = response.status_code
        headers = {key: response.headers.get(key, "") for key in ("Content-Range", "Content-Length", "ETag", "Last-Modified")}
        if status != 206:
            return b"", {"http_status": status, "headers": headers, "final_url": response.url, "error": "响应不是 206 Partial Content，已停止读取正文"}
        chunks: list[bytes] = []
        received = 0
        limit = expected_length()
        for chunk in response.iter_content(64 * 1024):
            if not chunk:
                continue
            if received + len(chunk) > limit:
                return b"", {"http_status": status, "headers": headers, "final_url": response.url, "error": "响应超过请求的 Range，已中止"}
            chunks.append(chunk)
            received += len(chunk)
        return b"".join(chunks), {"http_status": status, "headers": headers, "final_url": response.url, "error": ""}
    finally:
        response.close()


def content_range_matches(content_range: str) -> bool:
    # 形如 bytes 0-8388607/583376950
    prefix = f"bytes {RANGE_START}-{RANGE_END}/"
    return content_range.strip().lower().startswith(prefix)


def write_outputs(raw: bytes, meta: dict) -> dict:
    raw_dir = ROOT / "data" / "raw"
    jsonl_dir = ROOT / "data" / "jsonl"
    sample_dir = ROOT / "data" / "sample"
    for directory in (raw_dir, jsonl_dir, sample_dir):
        directory.mkdir(parents=True, exist_ok=True)

    stem = f"openalex_works_updated_date_2026-10-01_part_0000_bytes_{RANGE_START}-{RANGE_END}"
    raw_path = raw_dir / f"{stem}.bin"
    jsonl_path = jsonl_dir / f"{stem}.jsonl"
    raw_path.write_bytes(raw)

    records, json_errors, incomplete_tail = parse_jsonl(decompress_gzip_prefix(raw))
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    preview = [preview_row(record) for record in records[:PREVIEW_LIMIT]]
    preview_path = sample_dir / "preview_records.jsonl"
    with preview_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in preview:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    log = {
        "stage": "阶段一数据源预跑",
        "label": "在线 Range 预跑，不是正式采集验收，也不是整对象下载",
        "requested_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "bucket": BUCKET,
        "object_key": OBJECT_KEY,
        "object_url": OBJECT_URL,
        "final_url": meta.get("final_url", ""),
        "range": range_header(),
        "http_status": meta.get("http_status"),
        "content_range": meta.get("headers", {}).get("Content-Range", ""),
        "content_range_matches_request": content_range_matches(meta.get("headers", {}).get("Content-Range", "")),
        "content_length": meta.get("headers", {}).get("Content-Length", ""),
        "etag": meta.get("headers", {}).get("ETag", ""),
        "bytes_received": len(raw),
        "expected_bytes": expected_length(),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "gzip_magic": raw[:2] == b"\x1f\x8b",
        "parsed_complete_json_lines": len(records),
        "json_decode_errors": json_errors,
        "incomplete_tail_lines": incomplete_tail,
        "gzip_crc": "未校验。Range 前缀没有完整 gzip 尾部，不能宣称 CRC 通过。",
        "raw_bin": str(raw_path.relative_to(ROOT)).replace("\\", "/"),
        "jsonl": str(jsonl_path.relative_to(ROOT)).replace("\\", "/"),
        "preview_jsonl": "data/sample/preview_records.jsonl",
        "summary": summarize(records),
        "error": meta.get("error", ""),
    }
    log_path = sample_dir / "collection_log.json"
    log_path.write_text(json.dumps(log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return log


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    self_test()
    raw, meta = fetch_range()
    if meta.get("error"):
        sample_dir = ROOT / "data" / "sample"
        sample_dir.mkdir(parents=True, exist_ok=True)
        failure = {
            "stage": "阶段一数据源预跑",
            "requested_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "bucket": BUCKET,
            "object_key": OBJECT_KEY,
            "object_url": OBJECT_URL,
            "range": range_header(),
            **meta,
        }
        (sample_dir / "collection_log.json").write_text(
            json.dumps(failure, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(json.dumps(failure, ensure_ascii=False, indent=2))
        return 1
    log = write_outputs(raw, meta)
    print(json.dumps({key: log[key] for key in ("http_status", "content_range", "bytes_received", "sha256", "gzip_magic", "parsed_complete_json_lines", "incomplete_tail_lines", "summary")}, ensure_ascii=False, indent=2))
    ok = (
        log["content_range_matches_request"]
        and log["bytes_received"] == expected_length()
        and log["gzip_magic"]
        and log["parsed_complete_json_lines"] > 0
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
