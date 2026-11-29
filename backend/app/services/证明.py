"""跨链证明核验（写口甲·终驳：驳回即终驳，再证拒回刷）。"""
from __future__ import annotations

import uuid

from app.db import 连接
from app.services import 命运 as 命运服
from app.services import 校验 as 校
from app.services.时间 import 此刻


def 列表(锁定编号: str | None = None) -> list[dict]:
    conn = 连接()
    try:
        if 锁定编号:
            rows = conn.execute(
                "SELECT * FROM 证明单 WHERE 锁定编号=? ORDER BY 核验于 DESC", (锁定编号,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM 证明单 ORDER BY 核验于 DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def 取(编号: str) -> dict:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 证明单 WHERE 编号=?", (编号,)).fetchone()
        if not row:
            raise ValueError(f"证明单不存在：{编号}")
        return dict(row)
    finally:
        conn.close()


def 核验(payload: dict, 核验人: str) -> dict:
    锁定编号 = str(payload.get("锁定编号", "")).strip()
    # 先做无库校验，尽早挡格式错。
    根 = 校.检查哈希(str(payload.get("默克尔根", "")), "默克尔根")
    见证 = 校.检查见证(str(payload.get("见证摘要", "")))
    通过 = bool(payload.get("通过", True))
    备注 = str(payload.get("备注", "")).strip()
    编号 = "PF-" + uuid.uuid4().hex[:8].upper()
    状态 = "通过" if 通过 else "驳回"
    补证命运 = "" if 通过 else 命运服.终驳
    锁定新状态 = "已证" if 通过 else "驳回"
    人 = 核验人 or "值班"
    时 = 此刻()
    conn = 连接()
    try:
        # 串行化再证：先拿写锁，进锁后再读锁定状态与终驳账，避免双会话同过互盖态。
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT 状态 FROM 锁定收据 WHERE 编号=?", (锁定编号,)).fetchone()
        if not row:
            raise ValueError(f"锁定收据不存在：{锁定编号}")
        if conn.execute("SELECT 1 FROM 终驳账册 WHERE 锁定编号=?", (锁定编号,)).fetchone():
            raise ValueError(f"锁定 {锁定编号} 已终驳，禁止补证或再证回刷")
        校.断言锁定可证(row["状态"])
        exist = conn.execute(
            "SELECT 编号 FROM 证明单 WHERE 锁定编号=? AND 状态='通过'", (锁定编号,)
        ).fetchone()
        if exist and 通过:
            raise ValueError("该锁定已有通过证明，勿重复核验")
        conn.execute(
            "INSERT INTO 证明单(编号, 锁定编号, 默克尔根, 见证摘要, 核验人, 状态, 补证命运, 核验于, 备注) VALUES (?,?,?,?,?,?,?,?,?)",
            (编号, 锁定编号, 根, 见证, 人, 状态, 补证命运, 时, 备注),
        )
        conn.execute("UPDATE 锁定收据 SET 状态=? WHERE 编号=?", (锁定新状态, 锁定编号))
        if not 通过:
            命运服.落终驳(conn, 锁定编号, {
                "编号": 编号,
                "默克尔根": 根,
                "见证摘要": 见证,
                "核验人": 人,
                "核验于": 时,
            })
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return 取(编号)
