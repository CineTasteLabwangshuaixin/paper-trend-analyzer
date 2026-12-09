# 科研论文采集与学术趋势分析系统

项目标识：`p05_papers`  
仓库：<https://github.com/CineTasteLabwangshuaixin/paper-trend-analyzer>

阶段一完成了立项设计。阶段二把 2026-12-07 的 OpenAlex Range 响应采纳为正式采集：HTTP 206，8 MiB 前缀，3,822 条完整 JSON，其中 **3,732** 条有效唯一作品。HDFS、Spark、Kafka 回放、模型训练和 Web 页面还没有做。

## 阶段一

| 文件 | 内容 |
| --- | --- |
| [docs/01-项目任务书.md](docs/01-项目任务书.md) | 需求、数据边界、模型规则、分工和阶段范围 |
| [docs/02-系统架构.md](docs/02-系统架构.md) | Lambda 数据流、HDFS 目录、Kafka 消息和接口 |
| [docs/03-数据库设计.md](docs/03-数据库设计.md) | `p05_papers_db` 的表和装载规则 |
| [docs/04-数据源预跑.md](docs/04-数据源预跑.md) | 2026-12-07 那次 Range 请求的原始记录 |
| [sql/01-schema.sql](sql/01-schema.sql) | MySQL 8.4 建表脚本 |

## 阶段二

| 文件 | 内容 |
| --- | --- |
| [docs/05-数据采集与质量检查.md](docs/05-数据采集与质量检查.md) | 字段、去重规则、缺失率和异常日期 |
| [crawler/range_preview.py](crawler/range_preview.py) | Range 采集程序 |
| [crawler/quality_check.py](crawler/quality_check.py) | 核对本地文件并重算质量统计 |
| [data/sample/collection_log.json](data/sample/collection_log.json) | 请求日志 |
| [data/sample/quality_report.json](data/sample/quality_report.json) | 质量检查结果 |
| [data/sample/preview_records.jsonl](data/sample/preview_records.jsonl) | 前 20 条字段样例 |

## 数据源

匿名读取 OpenAlex 公开快照：

`https://openalex.s3.amazonaws.com/data/jsonl/works/updated_date=2026-10-01/part_0000.gz`

采集范围是 `bytes=0-8388607`。程序只接受 HTTP 206，并把响应字节原样保存为 `.bin`，再流式解压出完整 JSON 行。`updated_date` 是记录更新日期，趋势和模型划分使用 `publication_date`。元数据许可是 CC0。本项目不下载论文全文或 PDF。

原始 `.bin` 和完整 JSONL 在本地 `data/raw/`、`data/jsonl/`，不进入 Git。`.bin` 的 SHA-256 是 `12c541206ae41bf2e4dae2586b480ef9ee5d89cfa130d71a1082e765a24f50a2`。

## 网页

接口读本机 JSONL，地址 `http://127.0.0.1:18000`。页面地址 `http://127.0.0.1:18080`。模型和回放接口已留好外壳，训练和 Kafka 接入后仍使用同样的路径。

```powershell
python -m pip install -r requirements.txt
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 18000
```

另开一个终端：

```powershell
cd frontend
npm install
npm run dev
```

## 命令

在仓库根目录执行：

```powershell
python -m pip install -r requirements.txt
python crawler/collect.py
```

`collect.py` 每次都重新请求 `bytes=0-8388607`，解压并计数。SHA-256 必须等于 `12c541206ae41bf2e4dae2586b480ef9ee5d89cfa130d71a1082e765a24f50a2` 才算复现成功。网络失败或字节变化时，已保存的正式文件不会被覆盖。成功记录追加在 `data/sample/reproductions.jsonl`。

`python crawler/quality_check.py` 只核对本机文件，不访问网络。

## 不提交的内容

课程发放的 Docker 离线包、总说明和项目建议书留在本机项目目录，已写进 `.gitignore`。数据库密码只放在 `.env`，模板见 `.env.example`。
