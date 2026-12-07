# 科研论文采集与学术趋势分析系统

项目标识：`p05_papers`  
仓库：<https://github.com/CineTasteLabwangshuaixin/paper-trend-analyzer>

本仓库从阶段一开始。当前内容是立项设计，以及 2026-12-07 对 OpenAlex works 快照做的一次 HTTP Range 预跑。该次请求返回 206，取得 8 MiB 前缀，解析出 3,822 条完整 JSON 记录。正式采集入库、Spark、Kafka 回放、模型训练和 Web 页面还没有做。

## 阶段一交付

| 文件 | 内容 |
| --- | --- |
| [docs/01-项目任务书.md](docs/01-项目任务书.md) | 需求、数据边界、模型规则、分工和阶段范围 |
| [docs/02-系统架构.md](docs/02-系统架构.md) | Lambda 数据流、HDFS 目录、Kafka 消息和接口 |
| [docs/03-数据库设计.md](docs/03-数据库设计.md) | `p05_papers_db` 的表和装载规则 |
| [docs/04-数据源预跑.md](docs/04-数据源预跑.md) | 本次 Range 请求的状态、校验和解析数量 |
| [sql/01-schema.sql](sql/01-schema.sql) | MySQL 8.4 建表脚本 |
| [crawler/range_preview.py](crawler/range_preview.py) | 可重复运行的预跑程序 |
| [data/sample/collection_log.json](data/sample/collection_log.json) | 预跑日志 |
| [data/sample/preview_records.jsonl](data/sample/preview_records.jsonl) | 前 20 条字段样例 |

## 数据源

匿名读取 OpenAlex 公开快照：

`https://openalex.s3.amazonaws.com/data/jsonl/works/updated_date=2026-10-01/part_0000.gz`

阶段一请求 `bytes=0-8388607`。程序只接受 HTTP 206，并把响应字节原样保存为 `.bin`，再流式解压出完整 JSON 行。`updated_date` 是记录更新日期，趋势和模型划分使用 `publication_date`。元数据许可是 CC0。本项目不下载论文全文或 PDF。

原始 `.bin` 和完整 JSONL 在本地 `data/raw/`、`data/jsonl/`，不进入 Git。

## 重跑预跑

在仓库根目录执行：

```powershell
python -m pip install -r requirements.txt
python crawler/range_preview.py
```

脚本使用 Python 3。成功时退出码为 0，并覆盖 `data/sample/collection_log.json`。

## 接下来不提交的内容

课程发放的 Docker 离线包、总说明和项目建议书留在本机项目目录，已写进 `.gitignore`。数据库密码只放在 `.env`，模板见 `.env.example`。
