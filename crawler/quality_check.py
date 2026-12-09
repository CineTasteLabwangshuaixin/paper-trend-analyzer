"""阶段二：核对本机 Range 原始文件，并统计去重与字段质量。

不重新访问 OpenAlex。正式采集仍是 2026-12-07 那一次 HTTP 206 响应。
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

from range_preview import SIX_FIELDS, field_id_of, field_name_of

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data" / "sample"
LOG_PATH = SAMPLE / "collection_log.json"
TODAY = date(2026, 12, 9)
EXAMPLE_LIMIT = 8


def normalize_doi(value: object) -> str:
    text = str(value or "").strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if text.startswith(prefix):
            text = text[len(prefix) :]
            break
    return text.strip()


def parse_publication_date(value: object) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def has_author(work: dict) -> bool:
    for item in work.get("authorships") or []:
        if not isinstance(item, dict):
            continue
        author = item.get("author") or {}
        if str(author.get("display_name") or "").strip():
            return True
        if str(item.get("raw_author_name") or "").strip():
            return True
    return False


def has_institution(work: dict) -> bool:
    def usable(item: object) -> bool:
        if isinstance(item, str):
            return bool(item.strip())
        if isinstance(item, dict):
            return bool(str(item.get("id") or "").strip() or str(item.get("display_name") or "").strip())
        return False

    if any(usable(item) for item in work.get("institutions") or []):
        return True
    for authorship in work.get("authorships") or []:
        if isinstance(authorship, dict) and any(usable(item) for item in authorship.get("institutions") or []):
            return True
    return False


def has_abstract(work: dict) -> bool:
    value = work.get("abstract_inverted_index")
    return isinstance(value, dict) and len(value) > 0


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def add_example(bucket: dict[str, list[str]], name: str, work_id: str) -> None:
    items = bucket.setdefault(name, [])
    if len(items) < EXAMPLE_LIMIT:
        items.append(work_id)


def self_test() -> None:
    if parse_publication_date("2022-01-01") != date(2022, 1, 1):
        raise RuntimeError("日期解析未通过")
    if parse_publication_date("2022-13-01") is not None:
        raise RuntimeError("非法日期未被拒绝")
    if normalize_doi("https://doi.org/10.1/ABC") != normalize_doi("10.1/abc"):
        raise RuntimeError("DOI 规范化未通过")
    if normalize_doi("") or normalize_doi(None):
        raise RuntimeError("空 DOI 被当成了同一个 DOI")
    work = {
        "authorships": [
            {"author": {"display_name": "Ada"}, "institutions": [{"id": "https://openalex.org/I1", "display_name": "Lab"}]}
        ],
        "abstract_inverted_index": {"word": [0]},
    }
    if not (has_author(work) and has_institution(work) and has_abstract(work)):
        raise RuntimeError("作者、机构或摘要判断未通过")
    if has_author({}) or has_institution({}) or has_abstract({}):
        raise RuntimeError("缺失字段被当成了存在")


def load_works(jsonl_path: Path) -> list[dict]:
    works: list[dict] = []
    with jsonl_path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                works.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise RuntimeError(f"JSONL 第 {line_number} 行无法解析") from error
    return works


def analyze(works: list[dict]) -> dict:
    seen: set[str] = set()
    duplicate_ids = 0
    missing_id = 0
    missing_title_only = 0
    missing_date_only = 0
    missing_both = 0
    unparseable_date = 0
    valid_ids: list[str] = []
    valid_works: list[dict] = []
    examples: dict[str, list[str]] = {}
    nonempty_dois: set[str] = set()
    doi_to_works: dict[str, list[str]] = defaultdict(list)

    for work in works:
        work_id = str(work.get("id") or "").strip()
        title = str(work.get("title") or "").strip()
        raw_date = work.get("publication_date")
        parsed = parse_publication_date(raw_date)
        if not work_id:
            missing_id += 1
            add_example(examples, "missing_id", f"line_without_id:{missing_id}")
            continue
        if work_id in seen:
            duplicate_ids += 1
            add_example(examples, "duplicate_work_id", work_id)
            continue
        seen.add(work_id)
        date_missing = raw_date is None or (isinstance(raw_date, str) and not raw_date.strip())
        date_bad = not date_missing and parsed is None
        if not title and (date_missing or date_bad):
            missing_both += 1
            add_example(examples, "missing_title_and_date", work_id)
        elif not title:
            missing_title_only += 1
            add_example(examples, "missing_title", work_id)
        elif date_missing:
            missing_date_only += 1
            add_example(examples, "missing_publication_date", work_id)
        elif date_bad:
            unparseable_date += 1
            add_example(examples, "unparseable_publication_date", work_id)
        else:
            valid_ids.append(work_id)
            valid_works.append(work)
        doi = normalize_doi(work.get("doi"))
        if doi:
            nonempty_dois.add(doi)
            doi_to_works[doi].append(work_id)

    shared_groups = {doi: ids for doi, ids in doi_to_works.items() if len(ids) > 1}
    valid_doi_groups: dict[str, list[str]] = defaultdict(list)
    valid_without_doi = 0
    for work in valid_works:
        doi = normalize_doi(work.get("doi"))
        if not doi:
            valid_without_doi += 1
        else:
            valid_doi_groups[doi].append(str(work.get("id")))
    doi_extra_among_valid = sum(len(ids) - 1 for ids in valid_doi_groups.values() if len(ids) > 1)

    optional = Counter()
    date_flags = Counter()
    year_mismatch = 0
    cited_flags = Counter()
    reference_flags = Counter()
    languages: Counter[str] = Counter()
    types: Counter[str] = Counter()
    fields: Counter[str] = Counter()
    english_six = Counter()
    english_six_split = Counter()
    years: list[int] = []

    for work in valid_works:
        work_id = str(work.get("id"))
        parsed = parse_publication_date(work.get("publication_date"))
        assert parsed is not None
        years.append(parsed.year)
        if parsed.year < 1900:
            date_flags["year_before_1900"] += 1
            add_example(examples, "year_before_1900", work_id)
        if parsed > TODAY:
            date_flags["date_after_check_day"] += 1
            add_example(examples, "date_after_check_day", work_id)
        if parsed.month == 1 and parsed.day == 1:
            date_flags["january_first"] += 1
        published_year = work.get("publication_year")
        if isinstance(published_year, int) and not isinstance(published_year, bool) and published_year != parsed.year:
            year_mismatch += 1
            add_example(examples, "publication_year_mismatch", work_id)
        if not has_author(work):
            optional["author"] += 1
        if not has_institution(work):
            optional["institution"] += 1
        if not has_abstract(work):
            optional["abstract"] += 1
        if not field_id_of(work):
            optional["primary_field"] += 1
        languages[str(work.get("language") or "(empty)")] += 1
        types[str(work.get("type") or "(empty)")] += 1
        field_id = field_id_of(work) or "(empty)"
        field_name = field_name_of(work) or "(empty)"
        fields[f"{field_id}:{field_name}"] += 1
        cited = work.get("cited_by_count")
        if cited is None:
            cited_flags["missing"] += 1
        elif isinstance(cited, bool) or not isinstance(cited, int):
            cited_flags["bad_type"] += 1
        elif cited < 0:
            cited_flags["negative"] += 1
            add_example(examples, "negative_cited_by_count", work_id)
        else:
            cited_flags["present"] += 1
        referenced = work.get("referenced_works")
        if referenced is None:
            reference_flags["missing"] += 1
        elif not isinstance(referenced, list):
            reference_flags["bad_type"] += 1
        elif len(referenced) == 0:
            reference_flags["empty_list"] += 1
        else:
            reference_flags["nonempty"] += 1
        if str(work.get("language") or "") == "en" and field_id in SIX_FIELDS:
            english_six[f"{field_id}:{SIX_FIELDS[field_id]}"] += 1
            if parsed.year < 2011:
                english_six_split["train_before_2011"] += 1
            elif parsed.year <= 2019:
                english_six_split["valid_2011_2019"] += 1
            else:
                english_six_split["test_2020_onward"] += 1

    valid_count = len(valid_works)
    identified = len(seen)

    def rate(missing: int) -> float:
        if valid_count == 0:
            return 0.0
        return round(missing / valid_count, 4)

    shared_examples = [
        {"doi": doi, "work_ids": ids[:EXAMPLE_LIMIT], "work_count": len(ids)}
        for doi, ids in sorted(shared_groups.items(), key=lambda item: len(item[1]), reverse=True)[:EXAMPLE_LIMIT]
    ]
    return {
        "rows": len(works),
        "missing_id": missing_id,
        "duplicate_work_ids": duplicate_ids,
        "unique_work_ids": identified,
        "missing_title_only": missing_title_only,
        "missing_publication_date_only": missing_date_only,
        "missing_title_and_date": missing_both,
        "unparseable_publication_date": unparseable_date,
        "excluded_from_valid": missing_title_only + missing_date_only + missing_both + unparseable_date,
        "valid_unique_works": valid_count,
        "valid_rule": "非空作品 ID、非空标题，且 publication_date 能按 YYYY-MM-DD 解析为真实日期。重复作品 ID 只保留第一条。",
        "meets_minimum_1000": valid_count >= 1000,
        "nonempty_unique_dois_among_identified": len(nonempty_dois),
        "doi_values_shared_by_multiple_work_ids": len(shared_groups),
        "valid_works_without_doi": valid_without_doi,
        "extra_valid_works_sharing_a_doi": doi_extra_among_valid,
        "valid_works_if_shared_doi_collapsed": valid_count - doi_extra_among_valid,
        "doi_collapse_note": "正式条数以作品 ID 为准。非空 DOI 只作辅助；空 DOI 不合并。共享 DOI 的作品没有从 1000 条口径里删除。",
        "publication_year_min": min(years) if years else None,
        "publication_year_max": max(years) if years else None,
        "publication_year_mismatch": year_mismatch,
        "date_flags_among_valid": dict(date_flags),
        "optional_missing_among_valid": {
            name: {"missing": optional[name], "missing_rate": rate(optional[name]), "denominator": valid_count}
            for name in ("author", "institution", "abstract", "primary_field")
        },
        "cited_by_count_among_valid": dict(cited_flags),
        "referenced_works_among_valid": dict(reference_flags),
        "languages_among_valid": languages.most_common(),
        "types_among_valid": types.most_common(),
        "fields_among_valid_top15": fields.most_common(15),
        "english_six_field_candidates": sum(english_six.values()),
        "english_six_field_counts": dict(english_six),
        "english_six_field_time_split": dict(english_six_split),
        "shared_doi_examples": shared_examples,
        "examples": examples,
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    self_test()
    log = json.loads(LOG_PATH.read_text(encoding="utf-8"))
    bin_path = ROOT / log["raw_bin"]
    jsonl_path = ROOT / log["jsonl"]
    bin_sha = sha256_file(bin_path)
    jsonl_sha = sha256_file(jsonl_path)
    works = load_works(jsonl_path)
    stats = analyze(works)
    source_ok = (
        bin_path.is_file()
        and bin_sha == log["sha256"]
        and bin_path.stat().st_size == log["bytes_received"]
        and len(works) == log["parsed_complete_json_lines"]
        and stats["meets_minimum_1000"]
    )
    report = {
        "stage": "阶段二正式采集质量检查",
        "checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "adopted_request": {
            "requested_at": log["requested_at"],
            "object_url": log["object_url"],
            "object_key": log["object_key"],
            "range": log["range"],
            "http_status": log["http_status"],
            "content_range": log["content_range"],
            "bytes_received": log["bytes_received"],
            "bin_sha256": log["sha256"],
            "incomplete_tail_lines": log["incomplete_tail_lines"],
            "gzip_crc": log["gzip_crc"],
        },
        "local_files": {
            "raw_bin": log["raw_bin"],
            "jsonl": log["jsonl"],
            "bin_sha256_computed": bin_sha,
            "bin_sha256_matches_log": bin_sha == log["sha256"],
            "jsonl_sha256": jsonl_sha,
            "jsonl_lines": len(works),
            "jsonl_lines_match_log": len(works) == log["parsed_complete_json_lines"],
        },
        "accepted_as_formal_collection": source_ok,
        "statistics": stats,
    }
    SAMPLE.mkdir(parents=True, exist_ok=True)
    report_path = SAMPLE / "quality_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    brief = {
        "accepted_as_formal_collection": source_ok,
        "bin_sha256_matches_log": report["local_files"]["bin_sha256_matches_log"],
        "jsonl_lines": len(works),
        "valid_unique_works": stats["valid_unique_works"],
        "excluded_from_valid": stats["excluded_from_valid"],
        "doi_values_shared_by_multiple_work_ids": stats["doi_values_shared_by_multiple_work_ids"],
        "english_six_field_candidates": stats["english_six_field_candidates"],
        "report": "data/sample/quality_report.json",
    }
    print(json.dumps(brief, ensure_ascii=False, indent=2))
    return 0 if source_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
