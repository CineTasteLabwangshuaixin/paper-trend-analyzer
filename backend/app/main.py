"""论文趋势系统的 HTTP 接口。

已接通的接口直接计数本机 JSONL。模型和回放接口保持同一外壳，等后续阶段填入结果。
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .envelope import envelope
from .store import store

ROUTE_STATUS = {
    "/api/health": ("ready", "process"),
    "/api/system/info": ("ready", "process"),
    "/api/overview": ("ready", "direct_count"),
    "/api/collection/logs": ("ready", "direct_count"),
    "/api/works": ("ready", "direct_count"),
    "/api/works/filters": ("ready", "direct_count"),
    "/api/works/item": ("ready", "direct_count"),
    "/api/statistics/years": ("ready", "direct_count"),
    "/api/statistics/fields": ("ready", "direct_count"),
    "/api/statistics/year-fields": ("ready", "direct_count"),
    "/api/statistics/missing": ("ready", "direct_count"),
    "/api/statistics/languages": ("ready", "direct_count"),
    "/api/statistics/types": ("ready", "direct_count"),
    "/api/authors": ("ready", "direct_count"),
    "/api/institutions": ("ready", "direct_count"),
    "/api/statistics/realtime": ("reserved", "spark_streaming"),
    "/api/model/metrics": ("reserved", "model"),
    "/api/model/predict": ("reserved", "model"),
    "/api/collection/refresh": ("reserved", "collector"),
}

MODEL_SLOTS = [
    {
        "model_name": "majority_class",
        "display_name": "多数类基线",
        "role": "required",
        "ready": False,
        "macro_f1": None,
        "accuracy": None,
        "recall": None,
        "confusion": None,
        "notes": "始终预测训练集里数量最多的学科。",
    },
    {
        "model_name": "tfidf_multinomial_nb",
        "display_name": "TF-IDF + 朴素贝叶斯",
        "role": "required",
        "ready": False,
        "macro_f1": None,
        "accuracy": None,
        "recall": None,
        "confusion": None,
        "notes": "只使用英文标题。词表只在训练集上拟合。",
    },
    {
        "model_name": "tfidf_logistic_regression",
        "display_name": "TF-IDF + 逻辑回归",
        "role": "choice",
        "ready": False,
        "macro_f1": None,
        "accuracy": None,
        "recall": None,
        "confusion": None,
        "notes": "与线性 SVM 二选一。当前未训练。",
    },
    {
        "model_name": "tfidf_linear_svc",
        "display_name": "TF-IDF + 线性 SVM",
        "role": "choice",
        "ready": False,
        "macro_f1": None,
        "accuracy": None,
        "recall": None,
        "confusion": None,
        "notes": "与逻辑回归二选一。当前未训练。",
    },
]


class PredictRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    model_name: str = "tfidf_logistic_regression"


@asynccontextmanager
async def lifespan(app: FastAPI):
    store.load()
    yield


app = FastAPI(title="科研论文采集与学术趋势", version="0.2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:18080", "http://localhost:18080"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def ready_note(extra: str = "") -> str:
    base = "数字由已保存的 JSONL 直接计数，还不是 Spark 批处理结果。"
    return f"{base}{extra}" if not extra else f"{base} {extra}"


@app.get("/api/health", summary="进程是否可响应")
def health():
    return envelope({"loaded": store.loaded, "error": store.error, "valid_works": store.valid_count}, producer="process")


@app.get("/api/system/info", summary="项目标识与接口清单")
def system_info():
    endpoints = []
    for route in app.routes:
        path = getattr(route, "path", "")
        methods = set(getattr(route, "methods", set())) - {"HEAD", "OPTIONS"}
        if not path.startswith("/api") or not methods:
            continue
        status, producer = ROUTE_STATUS.get(path, ("unspecified", "unknown"))
        endpoints.append(
            {
                "method": sorted(methods)[0],
                "path": path,
                "summary": getattr(route, "summary", "") or "",
                "status": status,
                "producer": producer,
            }
        )
    endpoints.sort(key=lambda item: (item["path"], item["method"]))
    return envelope(
        {
            "project_id": "p05_papers",
            "name": "科研论文采集与学术趋势分析系统",
            "data_loaded": store.loaded and not store.error,
            "load_error": store.error,
            "endpoints": endpoints,
        },
        producer="process",
        note="status=reserved 的接口外壳已固定，后续阶段只替换 data。",
    )


@app.get("/api/overview", summary="首页核心数量")
def overview():
    years = store.year_counts()
    fields = store.field_counts()
    six = store.field_counts(english_six=True)
    return envelope(
        {
            "valid_works": store.valid_count,
            "parsed_lines": store.parsed_lines,
            "json_errors": store.json_errors,
            "duplicate_ids": store.duplicate_ids,
            "excluded": store.missing_title_only + store.missing_date_only + store.missing_both + store.unparseable_date + store.missing_id,
            "english_six": sum(item["count"] for item in six),
            "year_min": years[0]["year"] if years else None,
            "year_max": years[-1]["year"] if years else None,
            "january_first": store.january_first,
            "year_before_1900": store.year_before_1900,
            "missing": store.missing_block(),
            "years": years,
            "fields": fields[:10],
            "english_six_fields": six,
        },
        producer="direct_count",
        note=ready_note("1 月 1 日多表示只精确到年份。"),
    )


@app.get("/api/collection/logs", summary="采集请求与去重结果")
def collection_logs():
    return envelope(
        {
            "request": store.collection,
            "quality_checked_at": store.quality_file.get("checked_at"),
            "jsonl_sha256": (store.quality_file.get("local_files") or {}).get("jsonl_sha256"),
            "live_counts": {
                "parsed_lines": store.parsed_lines,
                "valid_works": store.valid_count,
                "duplicate_ids": store.duplicate_ids,
                "missing_id": store.missing_id,
                "missing_title_only": store.missing_title_only,
                "missing_publication_date_only": store.missing_date_only,
                "missing_title_and_date": store.missing_both,
                "unparseable_publication_date": store.unparseable_date,
            },
            "reproductions": store.reproductions[-8:],
        },
        producer="direct_count",
        note="原始 .bin 与完整 JSONL 留在本机，不通过接口下载。",
    )


@app.post("/api/collection/refresh", summary="预留：由服务触发一次复现采集")
def collection_refresh():
    return envelope(
        {"accepted": False, "command": "python crawler/collect.py"},
        producer="collector",
        status="reserved",
        note="复现采集目前由命令行执行。这个接口留作以后接入，避免页面误触发覆盖。",
    )


@app.get("/api/works/filters", summary="作品筛选可选项")
def work_filters():
    return envelope(store.filters(), producer="direct_count")


@app.get("/api/works/item", summary="单条作品")
def work_item(work_id: str = Query(min_length=1)):
    found = store.find(work_id)
    if found is None:
        return envelope(None, producer="direct_count", status="not_found", note="没有这件作品，或它不是有效记录。")
    return envelope(found, producer="direct_count")


@app.get("/api/works", summary="分页查询作品")
def works(
    q: str = "",
    year: int | None = None,
    field_id: str = "",
    language: str = "",
    six_only: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
):
    return envelope(
        store.query_works(q=q, year=year, field_id=field_id, language=language, six_only=six_only, page=page, page_size=page_size),
        producer="direct_count",
    )


@app.get("/api/statistics/years", summary="按发表年计数")
def statistics_years():
    return envelope(store.year_counts(), producer="direct_count", note=ready_note())


@app.get("/api/statistics/fields", summary="按主学科计数")
def statistics_fields(english_six: bool = False):
    return envelope(store.field_counts(english_six=english_six), producer="direct_count", note=ready_note())


@app.get("/api/statistics/year-fields", summary="六个选定学科的英文标题逐年计数")
def statistics_year_fields():
    return envelope(
        store.year_field_series(),
        producer="direct_count",
        note=ready_note("只含 language=en 且主学科属于六个选定 field 的记录。"),
    )


@app.get("/api/statistics/missing", summary="作者、机构、摘要、主学科缺失")
def statistics_missing():
    return envelope(store.missing_block(), producer="direct_count", note="缺失保持为空，不按标题补全。")


@app.get("/api/statistics/languages", summary="语言分布")
def statistics_languages():
    return envelope(store.language_counts(), producer="direct_count", note=ready_note())


@app.get("/api/statistics/types", summary="作品类型分布")
def statistics_types():
    return envelope(store.type_counts(), producer="direct_count", note=ready_note())


@app.get("/api/authors", summary="作者出现次数")
def authors(limit: int = Query(15, ge=1, le=50)):
    missing = store.missing_block()["author"]
    return envelope(
        {"items": store.top_names(store.authors, limit), "missing": missing},
        producer="direct_count",
        note="同一作品内的同名作者只计一次。这是样本内的出现次数，不是全库排名。",
    )


@app.get("/api/institutions", summary="机构出现次数")
def institutions(limit: int = Query(15, ge=1, le=50)):
    missing = store.missing_block()["institution"]
    return envelope(
        {"items": store.top_names(store.institutions, limit), "missing": missing},
        producer="direct_count",
        note="按机构显示名计数。没有名称的机构不进榜，但仍计入缺失判断里的“有机构”。",
    )


@app.get("/api/statistics/realtime", summary="预留：历史快照回放的窗口计数")
def realtime():
    return envelope(
        {"replay_label": "历史快照回放", "windows": []},
        producer="spark_streaming",
        status="reserved",
        note="Kafka 与 Spark Structured Streaming 尚未运行。有窗口结果后，data.windows 会填入 run_id、window_start、field_name、record_count。",
    )


@app.get("/api/model/metrics", summary="预留：模型评价指标")
def model_metrics():
    return envelope(
        {"models": MODEL_SLOTS, "split": {"train": "2011 年以前", "valid": "2011–2019", "test": "2020 年及以后"}},
        producer="model",
        status="reserved",
        note="输入只有英文标题。分数在训练完成后写入 macro_f1、recall 和 confusion。",
    )


@app.post("/api/model/predict", summary="预留：用标题预测六个学科之一")
def model_predict(body: PredictRequest):
    known = {item["model_name"] for item in MODEL_SLOTS}
    if body.model_name not in known:
        return envelope(
            None,
            producer="model",
            status="not_found",
            note="未知的 model_name。可选 majority_class、tfidf_multinomial_nb、tfidf_logistic_regression、tfidf_linear_svc。",
        )
    return envelope(
        {"title": body.title, "model_name": body.model_name, "predicted_field_id": None, "predicted_field_name": None},
        producer="model",
        status="reserved",
        note="模型尚未训练，所以不返回学科。训练完成后，同一请求体会带上 predicted_field_id 和 predicted_field_name。",
    )
