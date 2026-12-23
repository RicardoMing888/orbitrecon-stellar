# 竞品简查与避让（2026-12-23 晚，公开搜索）

## 赛场规模
- Stellar Hacks: Full Orbit，开放主题，$10,000 XLM 前10名（3000/2000/1250/1000/750/6–10名各400），截止 2026-12-29 20:00 UTC = 北京时间 12-30 04:00。来源：https://dorahacks.io/hackathon/stellar-hacks-full-orbit/detail
- 第三方帖子称检查时约 533 builds / 1,403 hackers（未经官网复核，仅作量级参考）。评分：Working product 30 / Innovation 25 / Market fit 25 / Code quality 20；必须公开开源仓 + Stellar testnet/mainnet 真实运行证据（contract ID 或 tx hash）+ 清晰运行说明；demo video 可选。

## 对账方向已有竞品（不能硬撞）
1. **Stardex**（https://stardex.onrender.com/）：发票级对账，每张发票独立 reference/muxed 地址，监听收款自动匹配，CSV 导出，Rust+Postgres+TS 自托管，只读不持钥。
2. **LedgerParity**（https://ledgerparity.github.io/）：应用账本 vs Stellar 付款精确比对 CLI（Go），同 sender/recipient/asset/amount/时间窗才算匹配，证据包可重放。
3. **Stellar Finance OS**（https://github.com/Stellar-Finance-OS/Stellar-Finance-OS-API）：企业应收应付全套，发票+匹配+审批+QuickBooks/Xero 导出，testnet 开发中。
4. 已见 Full Orbit 提交里有 agent 支付护栏类（orbitreceipt：支付意图策略判定+哈希回执）、x402 支付类（StellarZeroLab）——agent payments 是热门道，别挤。

## 我们的避让定位
不做发票系统、不做企业财务 OS、不做 agent 护栏。只做一件事并做透：
**脏 Excel/CSV 付款表（中英表头、千分位、货币符号、负数行）→ 与 Stellar 付款匹配 → Excel 对账工作簿 + 异常清单（少付/多付/缺失/疑似重复/无 memo 兜底匹配）**。
差异点：面向"已经有脏表、月底要关账"的财务人员；零依赖单命令；输出就是他们用的 xlsx；证据哈希封存。贴合用户数据清洗本行。

## 诚实胜率
533 个 build 量级、前10名，纯对账工具进前10概率约 5–15%，最可能 $0，中奖大概率 $400 档。决定性短板：没有真实 testnet tx hash 就不符合"runs on Stellar"硬要求——这是提交前必须补的第一件事（零成本，见 STATUS.md）。
