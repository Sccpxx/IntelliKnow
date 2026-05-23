# 智域 (IntelliKnow) 后端结构文档

## 目录结构

```
backend/
├── app/                            # 应用主目录
│   ├── __init__.py
│   ├── main.py                     # FastAPI 应用入口
│   ├── config.py                   # 全局配置 (pydantic-settings)
│   │
│   ├── api/                        # API 层 —— 仅定义路由和参数校验
│   │   └── v1/
│   │       ├── router.py           # 聚合子路由，挂载到 /api/v1
│   │       ├── categories.py       # /api/v1/categories
│   │       ├── documents.py        # /api/v1/documents
│   │       └── qa.py              # /api/v1/qa
│   │
│   ├── modules/                    # 业务逻辑层 —— 核心实现
│   │   ├── document/               # 知识资产管理模块
│   │   │   ├── service.py          # 上传/删除全流程编排
│   │   │   ├── parser.py           # PDF / Markdown / Word 文本提取
│   │   │   ├── chunker.py          # LangChain 文本分块
│   │   │   ├── embedder.py         # bge-small-zh 向量化
│   │   │   └── repository.py       # 文档元数据持久化
│   │   └── qa/                     # 智能问答模块
│   │       ├── service.py          # 问答全流程编排
│   │       ├── retriever.py        # ChromaDB 向量检索 + 标签过滤
│   │       ├── prompt.py           # Prompt 模板
│   │       └── llm_client.py       # DeepSeek API 流式调用
│   │
│   ├── models/                     # ORM 模型层
│   │   ├── base.py                 # SQLAlchemy DeclarativeBase
│   │   ├── category.py             # 分类表
│   │   └── document.py             # 文档表
│   │
│   ├── schemas/                    # Pydantic 请求/响应模型
│   │   ├── category.py             # 分类 Schema
│   │   ├── document.py             # 文档 Schema
│   │   └── qa.py                  # 问答 Schema
│   │
│   └── db/                         # 数据库连接层
│       ├── session.py              # SQLite 异步引擎 & 会话工厂
│       └── vector_store.py         # ChromaDB 客户端 & Collection 管理
│
├── data/                           # 运行时数据（不入 git）
│   ├── chroma/                     # ChromaDB 持久化目录
│   └── uploads/                    # 上传文件存储
│
├── requirements.txt                # Python 依赖
├── Dockerfile                      # Docker 镜像构建
├── docker-compose.yml             # 一键部署编排
├── .env.example                   # 环境变量模板
└── .gitignore                     # Git 忽略规则
```

## 分层架构

```
┌─────────────────────────────────────────┐
│                API 层 (api/)              │  ← 路由定义、参数校验、响应格式化
├─────────────────────────────────────────┤
│            业务逻辑层 (modules/)          │  ← 核心业务编排、算法实现
├─────────────────────────────────────────┤
│    Schema 层 (schemas/)  │  Model 层 (models/)  │  ← 数据结构定义
├─────────────────────────────────────────┤
│              数据访问层 (db/)             │  ← SQLite 会话、ChromaDB 客户端
└─────────────────────────────────────────┘
```

## 数据模型

### SQLite: categories (分类表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK AUTO | 自增主键 |
| name | VARCHAR(50) | UNIQUE NOT NULL | 分类名称 |
| description | TEXT | | 分类描述 |
| created_at | DATETIME | DEFAULT NOW | 创建时间 |
| updated_at | DATETIME | DEFAULT NOW | 更新时间 |

### SQLite: documents (文档表)

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK AUTO | 自增主键 |
| filename | VARCHAR(255) | NOT NULL | 原始文件名 |
| title | VARCHAR(255) | NOT NULL | 文档标题 |
| file_path | VARCHAR(500) | NOT NULL | 存储路径 |
| file_size | INTEGER | DEFAULT 0 | 文件大小(字节) |
| file_type | VARCHAR(10) | NOT NULL | pdf / md / docx |
| category_id | INTEGER | FK → categories.id | 所属分类 |
| status | VARCHAR(20) | DEFAULT pending | pending / processing / done / error |
| chunk_count | INTEGER | DEFAULT 0 | 分块数量 |
| created_at | DATETIME | DEFAULT NOW | 上传时间 |
| updated_at | DATETIME | DEFAULT NOW | 更新时间 |

### ChromaDB: document_chunks (向量集合)

| 字段 | 说明 |
|------|------|
| id | 唯一标识 |
| embedding | 512 维余弦归一化向量 |
| document | 文本块内容 |
| metadata.document_id | 关联 documents 表 ID |
| metadata.category_id | 关联分类 ID |
| metadata.category_name | 分类名称 |
| metadata.chunk_index | 块序号 |

## API 端点

### 文档管理

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/v1/documents/upload` | 上传文档 |
| `GET` | `/api/v1/documents` | 文档列表（分页、按分类筛选） |
| `GET` | `/api/v1/documents/{id}` | 文档详情 |
| `DELETE` | `/api/v1/documents/{id}` | 删除文档 |

### 分类管理

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/v1/categories` | 分类列表 |
| `POST` | `/api/v1/categories` | 创建分类 |
| `PUT` | `/api/v1/categories/{id}` | 更新分类 |
| `DELETE` | `/api/v1/categories/{id}` | 删除分类 |

### 智能问答

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/v1/qa/ask` | 提问（流式响应） |
| `POST` | `/api/v1/qa/search` | 检索相关块（不含 LLM） |

## 核心业务流程

### 文档上传流程

```
上传文件 → 保存磁盘 → 创建元数据(status=pending)
    → 解析文本(PDF/MD/DOCX) → 更新状态(status=processing)
    → LangChain 分块(500字/块, 50字重叠)
    → bge-small-zh 向量化(512维)
    → 存入 ChromaDB(绑定 document_id + category_id)
    → 更新状态(status=done)
```

### 智能问答流程

```
用户提问 + 分类筛选条件 → 问题向量化
    → ChromaDB 向量检索(带 metadata 过滤, Top-K=3)
    → 拼接 System Prompt + Context + Question
    → DeepSeek API 流式生成
    → FastAPI StreamingResponse → 打字机效果推送到前端
```
