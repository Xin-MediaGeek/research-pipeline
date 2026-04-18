# 研究可行性评估流水线 V3

基于 Streamlit 构建的多步骤学术研究可行性评估工具。输入研究方向后，流水线将自动筛选文献、提取证据并生成结构化可行性报告。

[English README](README.md)

---

## 运行要求

- Python 3.9 或更高版本
- [DeepSeek API Key](https://platform.deepseek.com/)（有免费额度）

---

## 快速开始（下载 ZIP）

不熟悉 Git 的用户可以直接下载压缩包使用，无需安装 Git。

**第一步 — 下载项目**

点击本页面右上角绿色 **Code** 按钮 → **Download ZIP** → 解压到任意文件夹。

**第二步 — 安装 Python**

前往 [python.org](https://www.python.org/downloads/) 下载并安装 Python 3.9+。
安装时请勾选 **"Add Python to PATH"**（添加到系统路径）。

**第三步 — 在项目文件夹中打开命令行**

进入解压后的文件夹，点击地址栏，输入 `cmd`，按回车。

**第四步 — 安装依赖**

```bash
pip install -r requirements.txt
```

**第五步 — 配置 API Key**

在项目文件夹中找到 `.env.example` 文件，复制一份并改名为 `.env`，用记事本打开，填入你的 DeepSeek API Key：

```
DEEPSEEK_API_KEY=你的Key填在这里
```

**第六步 — 启动应用**

```bash
streamlit run app.py
```

浏览器会自动打开，访问地址为 `http://localhost:8501`。

---

## 通过 Git 安装（适合开发者）

```bash
git clone https://github.com/Xin-MediaGeek/research-pipeline.git
cd research-pipeline
pip install -r requirements.txt
cp .env.example .env   # 然后填入你的 API Key
streamlit run app.py
```

---

## 流水线模块

| 模块 | 功能 |
|------|------|
| M0 | 定义研究方向、逻辑层级与各层断言 |
| M1 | 创建素材目录结构（`./素材箱/`） |
| M2 | 将 PDF/文档整理到对应方面文件夹 |
| M2.5 | 自动提取文献元数据（标题、作者、年份、DOI） |
| M3 | 生成 Obsidian Vault 骨架 |
| M4 | 筛选摘要 → 提取证据 → 人工评分证据强度 |
| M5 | 生成各层逻辑评估报告 + 全逻辑链综合报告 |
| M6 | 生成 Obsidian Canvas 知识图谱 |

---

## API Key 说明

| Key | 是否必须 | 用途 |
|-----|----------|------|
| `DEEPSEEK_API_KEY` | **必须** | M0–M4 的所有 LLM 调用（筛选、提取） |
| `ANTHROPIC_API_KEY` | **必须** | M5 报告生成专用——缺少此 Key 时 M5 步骤将直接报错 |

> **说明：** M5 独占 Anthropic，是整个流水线中成本最高的步骤，其他所有模块均只使用 DeepSeek，不会触碰 Anthropic Key。

---

## 高级配置

编辑 `config.yaml` 可调整：
- LLM 模型（`workhorse` 用于筛选，`reasoning` 用于提取，`m5_report` 为 Anthropic 报告专用）
- Obsidian 笔记库路径（`paths.vault`）
- Git 自动提交开关
