import { api, badge, esc, mountShell } from "../api.js";

async function refresh() {
  const locks = (await api("/api/locks")).列表.filter((x) => x.状态 === "待证");
  document.getElementById("待证").innerHTML = locks.map((r) => `
    <tr>
      <td><button class="次" data-id="${esc(r.编号)}">选用</button> ${esc(r.编号)}</td>
      <td>${esc(r.走廊编号)}</td>
      <td>${esc(r.金额)} ${esc(r.资产符号)}</td>
      <td class="mono">${esc(r.源交易哈希)}</td>
    </tr>`).join("") || "<tr><td colspan=4>没有待证锁定</td></tr>";
  const proofs = (await api("/api/proofs")).列表;
  document.getElementById("tb").innerHTML = proofs.map((r) => `
    <tr>
      <td>${esc(r.编号)}</td><td>${esc(r.锁定编号)}</td>
      <td class="mono">${esc(r.默克尔根)}</td>
      <td>${badge(r.状态, window.__状态色)}</td>
      <td>${r.状态 === "驳回" ? badge("终驳", window.__状态色) : "—"}</td>
      <td>${esc(r.核验人)}</td><td>${esc(r.核验于)}</td>
    </tr>`).join("") || "<tr><td colspan=7>暂无</td></tr>";

  const fate = await api("/api/proofs/fate");
  document.getElementById("影").innerHTML = (fate.驳回影归档 || []).map((r) => `
    <tr>
      <td>${esc(r.编号)}</td><td>${esc(r.锁定编号)}</td><td>${esc(r.证明编号)}</td>
      <td>${badge(r.补证命运, window.__状态色)}</td><td class="mono">${esc(r.默克尔根)}</td><td>${esc(r.归档于)}</td>
    </tr>`).join("") || "<tr><td colspan=6>暂无驳回影</td></tr>";
  document.getElementById("命运汇总").textContent =
    `终驳 ${fate.终驳.length} 条 · 可补 ${fate.可补.length} 条 · 对账 ${fate.对账.length ? "有落差 " + fate.对账.length : "干净"}`;
}

async function main() {
  await mountShell("证明");
  document.getElementById("main").innerHTML = `
    <div class="panel">
      <h2>核验证明</h2>
      <div class="row">
        <label>锁定编号<input id="锁定编号" /></label>
        <label>默克尔根<input id="根" class="mono" style="min-width:260px" placeholder="0x..." /></label>
        <label>见证摘要<input id="见证" style="min-width:260px" placeholder="至少32字符" /></label>
        <label>结论<select id="通过"><option value="1">通过</option><option value="0">驳回（终驳）</option></select></label>
        <button id="go">提交核验</button>
      </div>
      <p class="提示">形态已定：驳回即终驳，现场封补证入口；驳回影单列归档，不并入本页证明联查。</p>
      <p class="提示" id="msg"></p>
    </div>
    <div class="panel"><h2>待证锁定</h2>
      <table><thead><tr><th>锁定</th><th>走廊</th><th>金额</th><th>源哈希</th></tr></thead><tbody id="待证"></tbody></table>
    </div>
    <div class="panel"><h2>证明单</h2>
      <table><thead><tr><th>编号</th><th>锁定</th><th>默克尔根</th><th>状态</th><th>命运</th><th>核验人</th><th>时间</th></tr></thead><tbody id="tb"></tbody></table>
    </div>
    <div class="panel"><h2>驳回影归档（旁路，不入联查）</h2>
      <p class="提示" id="命运汇总"></p>
      <table><thead><tr><th>影号</th><th>锁定</th><th>证明单</th><th>补证命运</th><th>默克尔根</th><th>归档于</th></tr></thead><tbody id="影"></tbody></table>
    </div>`;
  document.getElementById("待证").onclick = (ev) => {
    const btn = ev.target.closest("button[data-id]");
    if (btn) 锁定编号.value = btn.dataset.id;
  };
  document.getElementById("go").onclick = async () => {
    try {
      if (通过.value === "0") {
        const ok = confirm("驳回即终驳，锁定封死不可补证。确认驳回？");
        if (!ok) return;
      }
      const r = await api("/api/proofs/verify", { method: "POST", body: {
        锁定编号: 锁定编号.value, 默克尔根: 根.value, 见证摘要: 见证.value, 通过: 通过.value === "1",
      }});
      msg.textContent = r.状态 === "驳回" ? `已终驳：${r.编号}（补证命运 ${r.补证命运}）` : "核验已写入";
      await refresh();
    } catch (e) { msg.textContent = e.message; }
  };
  await refresh();
}
main().catch((e) => { document.getElementById("main").textContent = e.message; });
