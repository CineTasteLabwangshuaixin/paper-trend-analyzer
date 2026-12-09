"""从本机 JSONL 建立查询索引。以后可换成 MySQL，路由不用改。"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JSONL_NAME = "openalex_works_updated_date_2026-10-01_part_0000_bytes_0-8388607.jsonl"
SIX_FIELDS = {
    "27": "Medicine",
    "22": "Engineering",
    "33": "Social Sciences",
    "31": "Physics and Astronomy",
    "13": "Biochemistry, Genetics and Molecular Biology",
    "25": "Materials Science",
}


def parse_date(value: object):
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def field_of(work: dict) -> tuple[str, str]:
    field = (work.get("primary_topic") or {}).get("field") or {}
    raw = str(field.get("id") or "")
    field_id = raw.rstrip("/").split("/")[-1]
    if not field_id or field_id == raw:
        field_id = ""
    return field_id, str(field.get("display_name") or "")


def author_names(work: dict) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for item in work.get("authorships") or []:
        if not isinstance(item, dict):
            continue
        author = item.get("author") or {}
        name = str(author.get("display_name") or item.get("raw_author_name") or "").strip()
        if name and name not in seen:
            seen.add(name)
            names.append(name)
    return names


def institution_names(work: dict) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()

    def add(item: object) -> None:
        if not isinstance(item, dict):
            return
        name = str(item.get("display_name") or "").strip()
        if name and name not in seen:
            seen.add(name)
            names.append(name)

    for item in work.get("institutions") or []:
        add(item)
    for authorship in work.get("authorships") or []:
        if isinstance(authorship, dict):
            for item in authorship.get("institutions") or []:
                add(item)
    return names


def has_institution(work: dict) -> bool:
    def usable(item: object) -> bool:
        if isinstance(item, dict):
            return bool(str(item.get("id") or "").strip() or str(item.get("display_name") or "").strip())
        return False

    if any(usable(item) for item in work.get("institutions") or []):
        return True
    for authorship in work.get("authorships") or []:
        if isinstance(authorship, dict) and any(usable(item) for item in authorship.get("institutions") or []):
            return True
    return False


def referenced_count(work: dict) -> int | None:
    value = work.get("referenced_works")
    if isinstance(value, list):
        return len(value)
    return None


class Store:
    def __init__(self) -> None:
        self.loaded = False
        self.error = ""
        self.collection: dict = {}
        self.quality_file: dict = {}
        self.reproductions: list[dict] = []
        self.rows: list[dict] = []
        self.parsed_lines = 0
        self.json_errors = 0
        self.duplicate_ids = 0
        self.missing_id = 0
        self.missing_title_only = 0
        self.missing_date_only = 0
        self.missing_both = 0
        self.unparseable_date = 0
        self.missing_author = 0
        self.missing_institution = 0
        self.missing_abstract = 0
        self.missing_field = 0
        self.january_first = 0
        self.year_before_1900 = 0
        self.authors: Counter[str] = Counter()
        self.institutions: Counter[str] = Counter()

    def load(self) -> None:
        self._read_logs()
        path = ROOT / "data" / "jsonl" / JSONL_NAME
        if not path.is_file():
            self.error = f"找不到 {path.relative_to(ROOT)}"
            self.loaded = True
            return
        seen: set[str] = set()
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                self.parsed_lines += 1
                try:
                    work = json.loads(line)
                except json.JSONDecodeError:
                    self.json_errors += 1
                    continue
                self._absorb(work, seen)
        self.loaded = True

    def _read_logs(self) -> None:
        log_path = ROOT / "data" / "sample" / "collection_log.json"
        quality_path = ROOT / "data" / "sample" / "quality_report.json"
        repro_path = ROOT / "data" / "sample" / "reproductions.jsonl"
        if log_path.is_file():
            self.collection = json.loads(log_path.read_text(encoding="utf-8"))
        if quality_path.is_file():
            self.quality_file = json.loads(quality_path.read_text(encoding="utf-8"))
        if repro_path.is_file():
            for line in repro_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self.reproductions.append(json.loads(line))

    def _absorb(self, work: dict, seen: set[str]) -> None:
        work_id = str(work.get("id") or "").strip()
        title = str(work.get("title") or "").strip()
        parsed = parse_date(work.get("publication_date"))
        if not work_id:
            self.missing_id += 1
            return
        if work_id in seen:
            self.duplicate_ids += 1
            return
        seen.add(work_id)
        date_missing = work.get("publication_date") is None or (
            isinstance(work.get("publication_date"), str) and not str(work.get("publication_date")).strip()
        )
        if not title and (date_missing or parsed is None):
            self.missing_both += 1
            return
        if not title:
            self.missing_title_only += 1
            return
        if date_missing:
            self.missing_date_only += 1
            return
        if parsed is None:
            self.unparseable_date += 1
            return
        names = author_names(work)
        institutions = institution_names(work)
        if not names:
            self.missing_author += 1
        else:
            self.authors.update(names)
        if not has_institution(work):
            self.missing_institution += 1
        else:
            self.institutions.update(institutions)
        abstract = work.get("abstract_inverted_index")
        has_abstract = isinstance(abstract, dict) and len(abstract) > 0
        if not has_abstract:
            self.missing_abstract += 1
        field_id, field_name = field_of(work)
        if not field_id:
            self.missing_field += 1
        if parsed.year < 1900:
            self.year_before_1900 += 1
        if parsed.month == 1 and parsed.day == 1:
            self.january_first += 1
        cited = work.get("cited_by_count")
        self.rows.append(
            {
                "work_id": work_id,
                "title": title,
                "publication_date": parsed.isoformat(),
                "publication_year": parsed.year,
                "language": str(work.get("language") or ""),
                "type": str(work.get("type") or ""),
                "field_id": field_id,
                "field_name": field_name,
                "cited_by_count": cited if isinstance(cited, int) and not isinstance(cited, bool) else None,
                "doi": str(work.get("doi") or ""),
                "author_count": len(names),
                "institution_count": len(institutions),
                "authors": names,
                "institutions": institutions,
                "has_abstract": has_abstract,
                "referenced_works_count": referenced_count(work),
            }
        )

    @property
    def valid_count(self) -> int:
        return len(self.rows)

    def missing_block(self) -> dict:
        total = self.valid_count or 1
        items = {
            "author": self.missing_author,
            "institution": self.missing_institution,
            "abstract": self.missing_abstract,
            "primary_field": self.missing_field,
        }
        return {
            key: {"missing": value, "total": self.valid_count, "missing_rate": round(value / total, 4) if self.rows else 0}
            for key, value in items.items()
        }

    def year_counts(self) -> list[dict]:
        counts = Counter(row["publication_year"] for row in self.rows)
        return [{"year": year, "count": counts[year]} for year in sorted(counts)]

    def field_counts(self, *, english_six: bool = False) -> list[dict]:
        counts: Counter[tuple[str, str]] = Counter()
        for row in self.rows:
            if english_six and not (row["language"] == "en" and row["field_id"] in SIX_FIELDS):
                continue
            if not row["field_id"]:
                continue
            counts[(row["field_id"], row["field_name"])] += 1
        ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0][0]))
        return [
            {"field_id": field_id, "field_name": name, "count": count, "selected_six": field_id in SIX_FIELDS}
            for (field_id, name), count in ranked
        ]

    def year_field_series(self) -> dict:
        years = sorted({row["publication_year"] for row in self.rows if row["language"] == "en" and row["field_id"] in SIX_FIELDS})
        index = {year: position for position, year in enumerate(years)}
        series = []
        for field_id, name in SIX_FIELDS.items():
            counts = [0] * len(years)
            for row in self.rows:
                if row["language"] == "en" and row["field_id"] == field_id and row["publication_year"] in index:
                    counts[index[row["publication_year"]]] += 1
            series.append({"field_id": field_id, "field_name": name, "counts": counts})
        return {"years": years, "series": series}

    def language_counts(self) -> list[dict]:
        counts = Counter(row["language"] or "(empty)" for row in self.rows)
        return [{"language": key, "count": value} for key, value in counts.most_common()]

    def type_counts(self) -> list[dict]:
        counts = Counter(row["type"] or "(empty)" for row in self.rows)
        return [{"type": key, "count": value} for key, value in counts.most_common()]

    def top_names(self, counter: Counter[str], limit: int) -> list[dict]:
        return [{"name": name, "works": count} for name, count in counter.most_common(limit)]

    def query_works(self, *, q: str, year: int | None, field_id: str, language: str, six_only: bool, page: int, page_size: int) -> dict:
        needle = q.casefold().strip()
        matched = []
        for row in self.rows:
            if needle and needle not in row["title"].casefold():
                continue
            if year is not None and row["publication_year"] != year:
                continue
            if field_id and row["field_id"] != field_id:
                continue
            if language and row["language"] != language:
                continue
            if six_only and not (row["language"] == "en" and row["field_id"] in SIX_FIELDS):
                continue
            matched.append(row)
        matched.sort(key=lambda row: (row["publication_date"], row["work_id"]), reverse=True)
        start = (page - 1) * page_size
        items = [self.public_row(row) for row in matched[start : start + page_size]]
        return {"items": items, "page": page, "page_size": page_size, "total": len(matched)}

    def public_row(self, row: dict) -> dict:
        return {key: value for key, value in row.items() if key not in {"authors", "institutions"}}

    def find(self, work_id: str) -> dict | None:
        for row in self.rows:
            if row["work_id"] == work_id:
                detail = dict(row)
                detail["authors"] = row["authors"][:40]
                detail["institutions"] = row["institutions"][:40]
                detail["authors_truncated"] = row["author_count"] > 40
                detail["institutions_truncated"] = row["institution_count"] > 40
                return detail
        return None

    def filters(self) -> dict:
        years = sorted({row["publication_year"] for row in self.rows}, reverse=True)
        languages = sorted({row["language"] for row in self.rows if row["language"]})
        return {"years": years, "languages": languages, "fields": self.field_counts()}


store = Store()
