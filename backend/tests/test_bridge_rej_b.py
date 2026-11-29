"""失败测乙：校验把终驳影误标可补绿。

缺陷期望：驳回影单列归档、命运恒为终驳；可补集合恒空；任何把终驳影改成
「可补」的粉饰都必须被跨表对账点破，不能假绿。
"""
import pytest

from app.services import 命运 as 命运服
from app.services import 锁定 as 锁定服
from app.services import 证明 as 证明服

走廊 = "CR-ETH-BSC"


def _驳回一单() -> tuple[dict, dict]:
    lock = 锁定服.手工装载({
        "走廊编号": 走廊,
        "源交易哈希": "0xrejb11bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
        "金额": 4.25,
        "锁定高度": 210201,
    })
    proof = 证明服.核验({
        "锁定编号": lock["编号"],
        "默克尔根": "0x" + "c" * 30,
        "见证摘要": "w" * 40,
        "通过": False,
    }, "甲")
    return lock, proof


def test_终驳影不得误标可补(服务库):
    lock, proof = _驳回一单()
    锁定编号 = lock["编号"]

    # 一、分类面：驳回证明只能是终驳
    assert 命运服.分类(proof) == "终驳"
    命运服.断言终驳(proof)

    # 二、即使有人硬塞「可补」，断言必须拒绝（防假绿）
    with pytest.raises(ValueError):
        命运服.断言终驳({"状态": "驳回", "补证命运": "可补"})

    # 三、驳回影单列归档，命运可见且为终驳
    影 = 命运服.驳回影(锁定编号)
    assert 影 is not None
    assert 影["补证命运"] == "终驳"
    assert 影["证明编号"] == proof["编号"]

    # 四、两集合互斥：可补恒空，终驳含此单
    assert 命运服.可补集合() == []
    assert 锁定编号 in 命运服.终驳集合()

    # 五、初始对账干净
    assert 命运服.对账() == []

    # 六、粉饰：把影命运改成可补，对账必须报出，不许绿
    conn = 服务库.连接()
    try:
        conn.execute(
            "UPDATE 驳回影归档 SET 补证命运='可补' WHERE 锁定编号=?", (锁定编号,)
        )
        conn.commit()
    finally:
        conn.close()
    问题 = 命运服.对账()
    assert 问题, "终驳影被改成可补后对账仍为空，属假绿"
    assert any("可补" in str(x.get("问题", "")) for x in 问题)

    # 七、切流账册的终驳指纹与证明单一致，可拒回刷
    账 = 命运服.取终驳账(锁定编号)
    assert 账 is not None
    assert 账["终驳指纹"] == 命运服.指纹(锁定编号, proof["默克尔根"], proof["见证摘要"])

    # 八、有人把锁定状态粉饰回「待证」以绕过状态闸，终驳账册仍须挡住再证
    conn = 服务库.连接()
    try:
        conn.execute("UPDATE 锁定收据 SET 状态='待证' WHERE 编号=?", (锁定编号,))
        conn.commit()
    finally:
        conn.close()
    with pytest.raises(ValueError) as exc:
        证明服.核验({
            "锁定编号": 锁定编号,
            "默克尔根": "0x" + "9" * 30,
            "见证摘要": "w" * 40,
            "通过": True,
        }, "乙")
    assert "终驳" in str(exc.value)
