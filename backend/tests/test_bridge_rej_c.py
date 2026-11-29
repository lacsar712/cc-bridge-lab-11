"""争用失败测：驳回后再证双成功互盖态。

两段：
1) 待证锁定并发核验 → 必须一成一败，证明单只一张（原缺陷：双成功互盖）。
2) 已终驳锁定并发再证 → 两笔皆败，终驳指纹不被覆盖、账册只一条。
"""
import threading

import pytest

from app.services import 锁定 as 锁定服
from app.services import 证明 as 证明服
from app.services import 命运 as 命运服

走廊 = "CR-ETH-BSC"


def _建锁定(哈希尾: str) -> str:
    lock = 锁定服.手工装载({
        "走廊编号": 走廊,
        "源交易哈希": "0xrejb11" + 哈希尾,
        "金额": 3.5,
        "锁定高度": 210301,
    })
    return lock["编号"]


def _并发核验(锁定编号: str, 通过: bool, 人们: tuple[str, str]):
    结果: list[tuple[str, str]] = []
    栅栏 = threading.Barrier(2)

    def 跑(核验人: str):
        栅栏.wait(timeout=5)
        try:
            row = 证明服.核验({
                "锁定编号": 锁定编号,
                "默克尔根": "0x" + "e" * 30,
                "见证摘要": "w" * 40,
                "通过": 通过,
            }, 核验人)
            结果.append((核验人, "成:" + row["编号"]))
        except Exception as exc:  # noqa: BLE001 - 争用失败即断言素材
            结果.append((核验人, "败:" + str(exc)))

    线程 = [threading.Thread(target=跑, args=(人,)) for 人 in 人们]
    for t in 线程:
        t.start()
    for t in 线程:
        t.join(timeout=10)
        assert not t.is_alive()
    return 结果


def test_待证并发核验后到败绩(服务库):
    锁定编号 = _建锁定("dddddddddddddddddddddddddddddd")
    结果 = _并发核验(锁定编号, True, ("乙", "丙"))
    成 = [x for x in 结果 if x[1].startswith("成:")]
    败 = [x for x in 结果 if x[1].startswith("败:")]
    assert len(成) == 1, f"应只成一笔，实际 {结果}"
    assert len(败) == 1, f"应有一笔落败，实际 {结果}"
    rows = 证明服.列表(锁定编号)
    assert [r["状态"] for r in rows] == ["通过"], f"证明单不应互盖：{rows}"
    assert 锁定服.取(锁定编号)["状态"] == "已证"


def test_终驳后并发再证全拒且账不翻(服务库):
    锁定编号 = _建锁定("eeeeeeeeeeeeeeeeeeeeeeeeeeeeee")
    原 = 证明服.核验({
        "锁定编号": 锁定编号,
        "默克尔根": "0x" + "d" * 30,
        "见证摘要": "w" * 40,
        "通过": False,
    }, "甲")
    原账 = 命运服.取终驳账(锁定编号)
    assert 原账 is not None

    结果 = _并发核验(锁定编号, True, ("乙", "丙"))
    assert all(x[1].startswith("败:") for x in 结果), f"终驳后再证应全败：{结果}"
    assert all("终驳" in x[1] for x in 结果), f"败因须点明终驳：{结果}"

    # 终驳账册指纹仍是最初驳回的，未被再证覆盖
    assert 命运服.取终驳账(锁定编号)["终驳指纹"] == 原账["终驳指纹"]
    # 证明单里只有那一张终驳影，绝无互盖的「通过」
    rows = 证明服.列表(锁定编号)
    assert [r["编号"] for r in rows] == [原["编号"]]
    assert 命运服.分类(rows[0]) == "终驳"

    # 复跑仍拒，账册稳定
    with pytest.raises(ValueError):
        证明服.核验({
            "锁定编号": 锁定编号,
            "默克尔根": "0x" + "f" * 30,
            "见证摘要": "w" * 40,
            "通过": True,
        }, "丁")
    assert 命运服.取终驳账(锁定编号)["终驳指纹"] == 原账["终驳指纹"]
