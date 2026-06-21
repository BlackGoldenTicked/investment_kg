/* 理念 / 业绩检索：按来源、关键字、类型过滤，点击卡片跳转 focus 投资人。 */
(function () {
  "use strict";

  var TYPE_CN = {
    general_principle: "通用原则", risk_management: "风险管理",
    quality_growth: "品质成长", valuation: "估值", quant_process: "量化流程",
    profile_track_record: "履历记录", case_or_platform_track_record: "案例/平台",
    fund_track_record: "基金业绩", trade_track_record: "交易记录"
  };

  var source = "principles";
  var initialized = false;

  function escapeHtml(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function data() {
    return source === "claims" ? window.KG.claimsIndex : window.KG.principlesIndex;
  }

  function refreshTypeOptions() {
    var types = {};
    data().forEach(function (r) { if (r.type) types[r.type] = true; });
    var opts = ['<option value="">全部类型</option>'];
    Object.keys(types).sort().forEach(function (t) {
      opts.push('<option value="' + escapeHtml(t) + '">' + escapeHtml(TYPE_CN[t] || t) + "</option>");
    });
    document.getElementById("search-type").innerHTML = opts.join("");
  }

  function render() {
    var q = document.getElementById("search-q").value.trim().toLowerCase();
    var type = document.getElementById("search-type").value;
    var rows = data().filter(function (r) {
      if (type && r.type !== type) return false;
      if (!q) return true;
      return (r.text && r.text.toLowerCase().indexOf(q) >= 0) ||
        (r.person && r.person.toLowerCase().indexOf(q) >= 0);
    });

    document.getElementById("search-count").textContent = rows.length + " 条结果";

    var html = rows.slice(0, 400).map(function (r) {
      var badge = source === "claims" && r.evidence
        ? '<span class="badge ev-' + escapeHtml(r.evidence) + '">证据·' + escapeHtml(r.evidence) + "</span>"
        : (r.status ? '<span class="badge">' + escapeHtml(r.status) + "</span>" : "");
      return '<div class="rescard" data-pid="' + escapeHtml(r.pid) + '">' +
        '<div class="head">' +
        '<span class="who">' + escapeHtml(r.person || "—") + "</span>" +
        '<span class="badge">' + escapeHtml(TYPE_CN[r.type] || r.type || "") + "</span>" +
        badge + "</div>" +
        '<div class="txt">' + escapeHtml(r.text) + "</div></div>";
    }).join("");
    document.getElementById("search-results").innerHTML =
      html || '<div class="txt" style="color:var(--text-subtle)">无匹配结果</div>';

    var cards = document.getElementById("search-results").querySelectorAll(".rescard");
    Array.prototype.forEach.call(cards, function (cardEl) {
      cardEl.addEventListener("click", function () {
        var pid = cardEl.getAttribute("data-pid");
        if (pid && window.App && window.App.focusInvestor) window.App.focusInvestor(pid);
      });
    });
  }

  var Search = {
    render: render,
    init: function () {
      if (initialized) return;
      initialized = true;

      var srcSwitch = document.getElementById("search-source");
      srcSwitch.addEventListener("click", function (e) {
        var btn = e.target.closest("button");
        if (!btn) return;
        source = btn.getAttribute("data-source");
        Array.prototype.forEach.call(srcSwitch.querySelectorAll("button"), function (b) {
          b.classList.toggle("active", b === btn);
        });
        refreshTypeOptions();
        render();
      });
      document.getElementById("search-q").addEventListener("input", render);
      document.getElementById("search-type").addEventListener("change", render);

      refreshTypeOptions();
      render();
    }
  };

  window.Search = Search;
})();
