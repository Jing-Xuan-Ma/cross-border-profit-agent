# Cross-Border Profit Agent

面向“中国进货，美国销售”的跨境选品 Agent。项目目标是输入一个 Amazon 商品、ASIN、关键词或中国货源链接后，自动匹配中美商品，估算到岸成本、关税、Amazon 费用、广告和退货损耗，并输出利润、ROI、风险和采购建议。

> 当前阶段：Phase 4 监控基础能力已开始。还不直接自动采购、自动上架或自动联系供应商。

## 核心问题

这个 Agent 要回答：

- 中国采购价是否足够低？
- 美国平台售价是否稳定？
- 物流、关税、清关、FBA、广告、退货后是否还有利润？
- 中美两个商品是否真的是同款或高度相似？
- 是否存在合规、侵权、认证、物流限制等风险？
- 是否值得小批量测试、继续观察或直接放弃？

## MVP 范围

第一版只做“决策辅助”，不做自动下单。

- 输入 Amazon 链接、ASIN、关键词或 1688 链接
- 提取商品标题、图片、规格、重量、尺寸、类目等信息
- 在中国货源侧寻找相似商品，优先支持 1688 或手动上传供应商报价表
- 获取美国市场价格、Review、Rating、BSR、Buy Box 或历史价格数据
- 计算采购成本、国际物流、关税、Amazon Referral Fee、FBA Fee、广告、退货和汇率缓冲
- 输出净利润、利润率、ROI、风险等级、置信度和建议采购量
- 记录分析结果，支持后续价格变化提醒

## 非目标

- 不自动购买库存
- 不自动创建 Amazon Listing
- 不绕过平台风控或反爬限制
- 不把关税和合规判断当作法律意见
- 不对品牌、专利、认证风险做绝对保证

## 用户流程

```text
用户输入 Amazon 链接 / ASIN / 关键词 / 1688 链接
  -> Product Parser 标准化商品信息
  -> Supplier Search 搜索或读取中国货源
  -> Market Price 获取美国售价和市场指标
  -> Product Matcher 判断中美商品相似度
  -> Duty & Compliance 估算 HS Code、关税和合规风险
  -> Cost Calculator 计算完整成本和利润
  -> Decision Agent 输出建议、风险和下一步
```

## Agent 设计

### 1. Product Parser Agent

负责把用户输入变成标准商品对象。

输出字段：

- `title`
- `category`
- `brand`
- `model`
- `material`
- `dimensions`
- `weight`
- `pack_quantity`
- `image_urls`
- `keywords`
- `source_url`

### 2. Supplier Search Agent

负责寻找中国货源。

优先数据源：

- 1688
- 供应商 Excel / CSV 报价表
- 阿里巴巴国际站
- 义乌购

需要输出：

- 采购单价
- MOQ
- 阶梯价格
- 国内运费
- 是否支持贴标/换包装
- 供应商评分和成交信息
- 商品链接和图片

### 3. Market Price Agent

负责美国市场数据。

优先数据源：

- Amazon Selling Partner API
- Keepa API
- Amazon Product Advertising API
- Walmart / eBay / Google Shopping，作为扩展

需要输出：

- 当前售价
- Buy Box 价格
- 历史价格
- BSR
- Review 数量
- Rating
- Coupon 信息
- FBA / FBM
- 竞品数量

### 4. Product Matcher Agent

负责判断中美商品是否同款或高度相似。

匹配维度：

- 标题相似度
- 图片相似度
- 尺寸规格
- 材质
- 颜色
- 包装数量
- 型号
- 品牌/无品牌

输出示例：

```json
{
  "match_score": 0.86,
  "match_level": "high",
  "reason": "尺寸、材质、用途和外观接近，但包装数量需要人工确认。",
  "uncertain_fields": ["pack_quantity"]
}
```

### 5. Duty & Compliance Agent

负责估算关税和合规风险。

能力：

- 根据商品描述推荐候选 HS Code
- 查询美国 HTS 税率
- 估算普通关税和 Section 301 额外关税
- 标记认证要求和高风险品类
- 输出置信度和人工确认项

常见高风险品类：

- 带电产品
- 儿童用品
- 食品接触材料
- 化妆品
- 医疗用品
- 宠物食品
- 液体/粉末
- 磁性产品
- 仿牌或设计侵权风险产品

### 6. Cost Calculator Agent

负责利润测算。

成本公式：

```text
总成本 =
中国采购价
+ 中国国内运费
+ 包装/贴标/质检费用
+ 国际物流费用
+ 保险费用
+ 关税
+ 清关费用
+ 美国本地派送费用
+ Amazon Referral Fee
+ FBA Fulfillment Fee
+ 仓储费
+ 广告成本
+ 退货损耗
+ 汇率损耗
```

利润公式：

```text
净利润 = 美国售价 - 总成本
净利润率 = 净利润 / 美国售价
ROI = 净利润 / 采购总成本
```

默认建议阈值：

- `净利润率 >= 25%`
- `ROI >= 50%`
- 新手类目建议更保守，优先选择 `净利润率 30%+` 的商品

### 7. Decision Agent

负责综合评分和建议。

评分权重建议：

- 利润评分：35%
- 市场需求：25%
- 竞争强度：15%
- 供应链稳定性：10%
- 合规风险：10%
- 物流风险：5%

决策分层：

- `85-100`：重点跟进
- `70-84`：小批量测试
- `50-69`：谨慎观察
- `<50`：不建议做

## Skills / Agent 功能参考

调研到的可借鉴模式：

- Anthropic Claude Code Skills：用 `SKILL.md` 定义可复用流程，适合把“选品分析”“关税检查”“利润复核”“竞品监控”封装成独立 Skill。
- Agent Skills open standard：强调 Skill 由说明文件、示例、脚本和参考资料组成，可跨工具复用，适合沉淀跨境电商分析 SOP。
- OpenAI Agents SDK：适合代码级多 Agent 编排、工具调用、handoff、guardrails、tracing 和 human-in-the-loop 审批。
- Pydantic AI capabilities：适合 Python 项目，强调结构化输出、类型校验、工具依赖注入、可测试性和可观测性。

建议内置 Skills：

- `analyze-product`：输入 Amazon/1688 链接，完成单品利润分析
- `match-supplier`：只做中美商品匹配和相似度解释
- `estimate-duty`：根据商品描述估算 HS Code、关税和合规风险
- `calculate-landed-cost`：只做完整成本核算
- `market-risk-review`：分析竞争、价格历史、Review 门槛和 BSR
- `watch-margin`：监控价格变化并在利润率跌破阈值时提醒
- `supplier-scorecard`：评估供应商报价、MOQ、成交、评分和风险

## 技术栈

推荐后端优先，前端后置。

### MVP 技术栈

- Python 3.12+
- FastAPI：HTTP API
- Pydantic：数据模型和结构化输出校验
- Pydantic AI 或 OpenAI Agents SDK：Agent 编排
- PostgreSQL：核心数据存储
- pgvector：商品文本/图片向量检索
- Redis：缓存和异步任务状态
- Celery 或 RQ：后台采集、价格监控、批量分析
- Playwright：网页自动化，仅用于允许采集或内部测试场景
- SQLAlchemy 或 SQLModel：数据库访问
- Ruff + Pytest：代码质量和测试

### 数据服务

- Keepa API：Amazon 历史价格、BSR、Buy Box、销量辅助判断
- Amazon SP-API：卖家侧价格、费用和 Listing 数据，合规优先
- Amazon Product Advertising API：商品信息补充
- 1688/供应商报价表：采购价格和货源信息
- USITC HTS：美国 HTS 关税查询
- CBP 资料：进口规则和清关参考
- 汇率 API：CNY/USD 汇率和缓冲
- 物流报价表：空运、海运、快船、快递模板

### 后续前端

- Next.js
- Tailwind CSS
- shadcn/ui 或自定义组件
- Recharts / ECharts：利润拆解、价格趋势、敏感性分析

## 数据模型草案

```text
Product
SupplierOffer
MarketListing
ProductMatch
DutyEstimate
CostBreakdown
ProfitAnalysis
RiskAssessment
WatchRule
```

## 输出报告示例

```json
{
  "product": "Silicone Dish Drying Mat",
  "selling_price_usd": 12.99,
  "landed_cost_usd": 4.20,
  "amazon_fees_usd": 4.10,
  "ad_cost_usd": 1.30,
  "return_loss_usd": 0.40,
  "net_profit_usd": 2.99,
  "net_margin": 0.23,
  "roi": 0.71,
  "match_score": 0.86,
  "risk_level": "medium",
  "recommendation": "small_batch_test",
  "manual_checks": [
    "确认包装数量是否一致",
    "确认食品接触材料合规",
    "确认最终 HS Code"
  ]
}
```

## 项目阶段

### Phase 0: 项目定义

- 明确目标用户和应用场景
- 明确 MVP 输入/输出
- 确定利润和风险评分标准
- 确定合法合规的数据源

### Phase 1: 单品分析 MVP

- 建立数据模型
- 支持手动输入 Amazon 和 1688 信息
- 完成成本计算器
- 输出 Markdown/JSON 分析报告
- 加入基础风险规则

### Phase 2: 半自动数据采集

- 接入 Keepa 或 Amazon 合规 API
- 支持供应商报价表上传
- 支持汇率和物流模板
- 支持商品相似度打分

### Phase 3: 多 Agent 编排

- Product Parser
- Supplier Search
- Market Price
- Product Matcher
- Duty & Compliance
- Cost Calculator
- Decision Agent

### Phase 4: 监控和提醒

- 价格变化监控
- 利润率跌破阈值提醒
- 汇率/物流费变化提醒
- 竞品降价提醒

### Phase 5: 批量选品

- 批量导入关键词或商品表
- 自动排序机会清单
- 输出采购测试优先级
- 导出 CSV/Excel 报告

## 合规提醒

本项目输出是商业分析和风险提示，不是法律、税务或清关意见。正式采购前应人工确认：

- HS Code
- 关税和额外税率
- 是否涉及 Section 301
- 产品认证
- 商标、专利、版权和外观设计风险
- Amazon 类目限制和平台政策
- 物流禁运或限制

## 当前实现状态

Phase 1 已开始实施，当前仓库已经包含一个可运行的手动单品分析 MVP：

- 标准库数据模型：`src/cross_border_profit_agent/models.py`
- 到岸成本和利润计算：`src/cross_border_profit_agent/calculator.py`
- 规则型风险评分：`src/cross_border_profit_agent/risk.py`
- 保守商品匹配评分：`src/cross_border_profit_agent/matcher.py`
- HS Code 和关税筛查雏形：`src/cross_border_profit_agent/duty.py`
- JSON 输入解析：`src/cross_border_profit_agent/io.py`
- Markdown 报告输出：`src/cross_border_profit_agent/report.py`
- 命令行入口：`src/cross_border_profit_agent/cli.py`
- 样例输入：`examples/sample_analysis.json`
- 单元测试：`tests/test_calculator.py`

当前版本暂时不依赖外部包，方便在干净机器上直接运行。后续接入 FastAPI、Pydantic、数据库和 Agent SDK 时再启用 `agent` 依赖组。

## 本地运行

PowerShell：

```powershell
$env:PYTHONPATH="D:\cross-border-profit-agent\src"
$env:PYTHONIOENCODING="utf-8"
python -m cross_border_profit_agent.cli "examples\sample_analysis.json"
```

输出 JSON：

```powershell
$env:PYTHONPATH="D:\cross-border-profit-agent\src"
$env:PYTHONIOENCODING="utf-8"
python -m cross_border_profit_agent.cli "examples\sample_analysis.json" --format json
```

监控利润阈值：

```powershell
$env:PYTHONPATH="D:\cross-border-profit-agent\src"
$env:PYTHONIOENCODING="utf-8"
python -m cross_border_profit_agent.cli watch "examples\sample_pipeline_input.json" --format compact
```

管理本地监控规则：

```powershell
$env:PYTHONPATH="D:\cross-border-profit-agent\src"
python -m cross_border_profit_agent.cli watch-rule list --store "examples\watch_rules.json"
python -m cross_border_profit_agent.cli watch-rule add --store "data\watch_rules.json" --product-id "sku-1" --title "Silicone Dish Drying Mat" --min-margin 0.30 --min-roi 0.60
python -m cross_border_profit_agent.cli watch-run --store "examples\watch_rules.json" --format compact
```

运行测试：

```powershell
$env:PYTHONPATH="D:\cross-border-profit-agent\src"
python -m unittest discover -s tests
```

## 本地开发计划

后续实现时建议命令：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Windows PowerShell：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

## GitHub 准备

本仓库已经包含：

- `README.md`：项目说明和技术方案
- `.gitignore`：Python、环境变量、日志和临时数据忽略规则
- `.env.example`：环境变量模板
- `docs/ROADMAP.md`：开发路线图
- `docs/SKILLS_REFERENCE.md`：可借鉴的 Agent/Skills 模式

初始化和推送示例：

```bash
git init
git add README.md .gitignore .env.example docs/
git commit -m "docs: initialize cross-border profit agent"
git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```
