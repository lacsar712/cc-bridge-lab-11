# 桥索台 · cc-bridge-lab

**领域**：其他垂类行业 · Web3 / 区块链  
**题号前缀**：`bridge-*`  
**端口**：8900  
**登录**：admin / 123456

## 主链（与衡尺盘 / 租约台 / 磅切正交）

走廊名册 → 源链锁定装载 → 跨链证明核验 → 目标铸入记账 → 超时回退匣 → 双边贯验

离线样本与夹具驱动，**不接真链节点、不接真钱包密钥、不下真跨链交易**。

## 已定形态：驳回补证命运 = 终驳（写口甲）

- 证明「驳回」即**终驳**：终驳指纹入切流账册 `终驳账册`，再证一律拒回刷。
- 补证入口关闭；可补集合恒空；桥规 `驳回补证命运` 钉死为终驳，不可改。
- 驳回影单列进 `驳回影归档`（旁路），**不并入现行证明联查**。
- 核验写口用 `BEGIN IMMEDIATE` 串行化，双会话并发只成一笔、后到落败，不再互盖态。
- 列表 / 详情 / 卡片面均显示命运；`GET /api/proofs/fate` 提供终驳集合、可补集合、驳回影与跨表对账。
- 回归测试：`tests/test_bridge_rej_{a,b,c}.py`，夹具 `fixtures/驳回后再证.json`。

## 技术栈

- 后端：aiohttp + SQLite
- 前端：多 HTML 真翻页 + 底栏导航（石板底铜金强调）
- 测试：pytest

## 自检

```powershell
python scripts/_baseline_thickness.py cc-bridge-lab
python scripts/_smoke_lab_access.py --dir claude-workspace/cc-bridge-lab
```
