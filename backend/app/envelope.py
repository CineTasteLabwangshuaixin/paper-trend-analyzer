"""统一响应外壳。后续把 producer 从 direct_count 换成 mysql 或 spark 时，页面仍读 data。"""

SAMPLE_SCOPE = (
    "OpenAlex works，对象 data/jsonl/works/updated_date=2026-10-01/part_0000.gz，"
    "Range bytes=0-8388607。统计只描述这次前缀。"
)


def envelope(data, *, producer: str, status: str = "ready", note: str = ""):
    return {
        "data": data,
        "meta": {
            "project_id": "p05_papers",
            "producer": producer,
            "status": status,
            "ready": status == "ready",
            "sample_scope": SAMPLE_SCOPE,
            "note": note,
        },
    }
