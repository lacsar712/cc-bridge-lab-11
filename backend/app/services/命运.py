"""证明补证命运：终驳账册 & 驳回影归档（写口甲·终驳）。

形态钉死：驳回即终驳。切流账册 `终驳账册` 收录终驳指纹，再证一律拒回刷；
驳回影单列进 `驳回影归档`，不并入现行证明联查；可补集合恒空。
"""
from __future__ import annotations

import hashlib

from app.db import 连接

终驳 = "终驳"
可补 = "可补"


def 指纹(锁定编号: str, 默克尔根: str, 见证摘要: str) -> str:
    raw = f"{锁定编号}|{默克尔根}|{见证摘要}".encode("utf-8")
    return "TF-" + hashlib.sha256(raw).hexdigest()[:24].upper()


def 分类(证明: dict) -> str:
    """证明单只可能落终驳或可补；驳回无标记时按形态默认终驳。"""
    if 证明.get("状态") == "驳回":
        return 证明.get("补证命运") or 终驳
    return 可补 if 证明.get("补证命运") == 可补 else ""


def 断言终驳(证明: dict) -> None:
    got = 分类(证明)
    if got != 终驳:
        raise ValueError(f"驳回证明须为终驳，当前标记为 {got or '空'}")


def 取终驳账(锁定编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute("SELECT * FROM 终驳账册 WHERE 锁定编号=?", (锁定编号,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def 终驳账册() -> list[dict]:
    conn = 连接()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM 终驳账册 ORDER BY 落账于 DESC").fetchall()]
    finally:
        conn.close()


def 驳回影(锁定编号: str) -> dict | None:
    conn = 连接()
    try:
        row = conn.execute(
            "SELECT * FROM 驳回影归档 WHERE 锁定编号=? ORDER BY 归档于 DESC", (锁定编号,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def 驳回影归档() -> list[dict]:
    conn = 连接()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM 驳回影归档 ORDER BY 归档于 DESC").fetchall()]
    finally:
        conn.close()


def 终驳集合() -> list[str]:
    return [r["锁定编号"] for r in 终驳账册()]


def 可补集合() -> list[str]:
    """形态甲：不允许补证，可补集合恒空。"""
    conn = 连接()
    try:
        rows = conn.execute(
            "SELECT 锁定编号 FROM 证明单 WHERE 状态='驳回' AND 补证命运=?", (可补,)
        ).fetchall()
        return [r["锁定编号"] for r in rows]
    finally:
        conn.close()


def 对账() -> list[dict]:
    """跨表双写核对：终驳账册 / 证明单 / 驳回影归档三面必须一致。"""
    问题: list[dict] = []
    conn = 连接()
    try:
        账 = {r["锁定编号"]: dict(r) for r in conn.execute("SELECT * FROM 终驳账册").fetchall()}
        影 = {r["锁定编号"]: dict(r) for r in conn.execute("SELECT * FROM 驳回影归档").fetchall()}
        证明 = {r["编号"]: dict(r) for r in conn.execute("SELECT * FROM 证明单").fetchall()}
    finally:
        conn.close()

    for 锁定编号, 条 in 账.items():
        影条 = 影.get(锁定编号)
        if not 影条:
            问题.append({"锁定编号": 锁定编号, "问题": "终驳账册有账但驳回影归档缺失"})
            continue
        if 影条["补证命运"] != 终驳:
            问题.append({"锁定编号": 锁定编号, "问题": f"终驳影被标成{影条['补证命运']}，应终驳非可补"})
        单 = 证明.get(条["证明编号"]) or 证明.get(影条["证明编号"])
        if not 单:
            问题.append({"锁定编号": 锁定编号, "问题": "终驳账册指向的证明单缺失"})
            continue
        if 单.get("补证命运") != 终驳:
            问题.append({"锁定编号": 锁定编号, "问题": f"证明单命运为{单.get('补证命运') or '空'}，应终驳"})
        if 指纹(锁定编号, 单["默克尔根"], 单["见证摘要"]) != 条["终驳指纹"]:
            问题.append({"锁定编号": 锁定编号, "问题": "终驳指纹与证明单不一致"})

    for 锁定编号, 影条 in 影.items():
        if 锁定编号 not in 账:
            问题.append({"锁定编号": 锁定编号, "问题": "驳回影归档有影但终驳账册无账"})
        if 影条["补证命运"] == 可补:
            问题.append({"锁定编号": 锁定编号, "问题": "驳回影被标成可补，形态甲不允许补证"})

    for 单 in 证明.values():
        if 单["状态"] == "驳回" and 单["锁定编号"] not in 账:
            问题.append({"锁定编号": 单["锁定编号"], "问题": f"驳回证明 {单['编号']} 未落终驳账册"})
    return 问题


def 落终驳(conn, 锁定编号: str, 证明: dict) -> None:
    """在同一事务里写终驳账册 + 驳回影归档。调用方保证 conn 已开启事务。"""
    现 = conn.execute("SELECT 终驳指纹 FROM 终驳账册 WHERE 锁定编号=?", (锁定编号,)).fetchone()
    if 现:
        raise ValueError(f"锁定 {锁定编号} 已终驳，禁止补证回刷")
    印 = 指纹(锁定编号, 证明["默克尔根"], 证明["见证摘要"])
    时 = 证明["核验于"]
    conn.execute(
        "INSERT INTO 终驳账册(锁定编号, 证明编号, 终驳指纹, 核验人, 落账于) VALUES (?,?,?,?,?)",
        (锁定编号, 证明["编号"], 印, 证明["核验人"], 时),
    )
    影号 = "SH-" + 证明["编号"].removeprefix("PF-")
    conn.execute(
        "INSERT INTO 驳回影归档(编号, 锁定编号, 证明编号, 默克尔根, 见证摘要, 补证命运, 归档于) VALUES (?,?,?,?,?,?,?)",
        (影号, 锁定编号, 证明["编号"], 证明["默克尔根"], 证明["见证摘要"], 终驳, 时),
    )
