# STATUS / 提交材料清单（2026-12-23 晚）

## 已完成（本地零付费，未注册/未绑钱包/未提交/未公开仓）
- 原型 OrbitRecon：core.py + app.py，Python 标准库零依赖
- 脏表导入（中英表头别名、千分位/货币符号清洗、负数拦截、重复单号拦截）
- 匹配：memo/reference 精确 → 地址+资产兜底；分类 MATCHED/UNDERPAID/OVERPAID/MISSING/ASSET_MISMATCH/ADDRESS_MISMATCH；异常 POSSIBLE_DUPLICATE/UNMATCHED_PAYMENT/INPUT_ERROR
- 输出：output/reconciliation.xlsx（3 sheet）+ reconciliation.csv + exceptions.csv + summary.json（证据 SHA-256）
- Horizon 只读拉取代码已实现（--horizon-account，testnet/mainnet），未对真实账号运行
- 英文 README（含 AI 披露、诚实标注 mock）、竞品避让 COMPETITORS.md

## 实测报告（2026-12-23 本地实跑）
- 单元测试 5/5 通过（脏表清洗、状态分类、异常检出、xlsx 合法、证据哈希稳定）
- demo 全流程：6 笔预期 → MATCHED 4 / UNDERPAID 1 / MISSING 1，异常 6 条（含疑似重复、无 memo 兜底匹配成功、负数行拦截）
- xlsx 内部 XML 逐个解析校验通过
- 未实测：真实 Horizon 拉取、真实 testnet 付款（需先建测试账号，见下）

## 未接真实 Stellar 的部分（诚实标注）
- samples/payments_horizon_like.json 是离线 demo 数据，tx hash 全是假的，地址是占位符
- 没有 contract ID、没有真实 tx hash——按官网要求，现在提交不合格

## 接测试网需要什么（零成本）
1. 生成 Stellar testnet keypair（本地生成，私钥只存本地，绝不进聊天/仓库）
2. Friendbot 免费注资 10,000 测试 XLM（https://friendbot.stellar.org/?addr=<公钥>，仅测试网，测试币无价值）
3. 用测试账号发 3–5 笔带 memo 的测试付款（可用官方 SDK/CLI 或 Stellar Laboratory 网页签测试网交易）
4. `python3 app.py --horizon-account <公钥> --network testnet` 拉真实付款对账，把 tx hash 写进提交
全程零费用、不需要主网资金、不需要绑用户 TokenPocket。

## 还差用户批准的步骤（硬停项）
1. 注册 DoraHacks 账号（登录方式/验证码配合）并 Register 本场
2. 公开 GitHub 代码仓（README 已备好，推送前再扫一遍无私钥无个人信息）
3. 生成 testnet 测试账号并 Friendbot 注资（新钱包类动作，需批准；与用户真实资产无关）
4. 提交 BUIDL（项目名/简介/仓库链接/tx hash；demo video 可选）
5. 若获奖：Didit 证件+自拍 KYC、14 天内 W-8BEN 税表、XLM 收款地址（进用户自己账号，如 TokenPocket 支持 XLM 的地址）——全部用户本人操作
   （KYC/税表为第三方汇总口径，未经官网原文复核，提交前核 Official Rules）

## 时间线
截止北京时间 2026-12-30 04:00。建议内部截止 12-28 晚：12-24 注册+公开仓，12-25–26 测试网真付款+对账证据，12-27 润色 README/可选 demo 视频，12-28 提交留缓冲。

## 2026-12-24 更新（用户授权全程操作）
- DoraHacks 已注册并报名 Stellar Hacks（2026-12-23 晚）
- Stellar testnet 证据已完成：Friendbot 注资、4 笔带 memo 测试付款、Horizon 拉取对账 MATCHED 4 / MISSING 1，tx hash 见 TESTNET_EVIDENCE.json 与 README
- 待：公开 GitHub 仓、提交 BUIDL
