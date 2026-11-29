"""失败测甲：终驳锁定仍再证通过且无命运标记。

缺陷期望：驳回即终驳，证明单须落「补证命运=终驳」，且再次核验被终驳账册拒绝。
当前先红：证明单无补证命运列、核验只按锁定状态挡、无终驳账册/驳回影归档可读。
"""
import pytest

FIXTURE = "驳回后再证.json"
走廊 = "CR-ETH-BSC"


async def _登录(client):
    res = await client.post("/api/login", json={"账号": "admin", "密码": "123456"})
    assert res.status == 200, await res.text()


async def _装载(client):
    res = await client.post("/api/locks/fixture", json={"走廊编号": 走廊, "夹具名": FIXTURE})
    assert res.status == 200, await res.text()
    data = await res.json()
    assert data["成功"] == 1
    编号 = data["新建"][0]
    return 编号


async def _驳回(client, 锁定编号):
    res = await client.post("/api/proofs/verify", json={
        "锁定编号": 锁定编号,
        "默克尔根": "0x" + "a" * 30,
        "见证摘要": "w" * 40,
        "通过": False,
    })
    assert res.status == 200, await res.text()
    return await res.json()


@pytest.mark.asyncio
async def test_驳回落终驳命运并拒回刷(app_client):
    client = await app_client()
    try:
        await _登录(client)
        锁定编号 = await _装载(client)
        proof = await _驳回(client, 锁定编号)

        # 一、证明单必须写出补证命运=终驳（当前无此字段 → 红）
        assert proof["状态"] == "驳回"
        assert proof["补证命运"] == "终驳"

        # 二、再证被终驳账册拒绝，消息须点明终驳（当前仅按状态挡，无终驳语义 → 红）
        res = await client.post("/api/proofs/verify", json={
            "锁定编号": 锁定编号,
            "默克尔根": "0x" + "b" * 30,
            "见证摘要": "w" * 40,
            "通过": True,
        })
        assert res.status == 400, await res.text()
        err = (await res.json())["错误"]
        assert "终驳" in err

        # 三、锁定锁定在驳回态，排除出待证/可补集合
        locks = (await (await client.get("/api/locks")).json())["列表"]
        row = next(x for x in locks if x["编号"] == 锁定编号)
        assert row["状态"] == "驳回"
        assert row.get("补证命运") == "终驳"

        # 四、命运接口：终驳集合含它，可补集合为空（当前无此接口 → 红）
        fate = await (await client.get("/api/proofs/fate")).json()
        assert 锁定编号 in fate["终驳"]
        assert 锁定编号 not in fate["可补"]

        # 五、切流账册收录终驳指纹（拒回刷凭据）
        assert any(x["锁定编号"] == 锁定编号 for x in fate["终驳账册"])

        # 六、驳回影单列归档，且不并入现行证明联查（现行联查只有这张驳回单）
        assert any(x["锁定编号"] == 锁定编号 for x in fate["驳回影归档"])
        live = [x for x in (await (await client.get("/api/proofs")).json())["列表"] if x["锁定编号"] == 锁定编号]
        assert len(live) == 1 and live[0]["编号"] == proof["编号"]
    finally:
        await client.close()
