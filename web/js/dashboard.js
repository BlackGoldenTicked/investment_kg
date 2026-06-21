/* 数据质量看板：从 KG.dashboard 渲染概览数字与极简条形图。 */
(function () {
  "use strict";

  var TIER_CN = { strong: "强覆盖", usable: "可用", thin: "稀疏" };
  var ACTION_CN = {
    verify_performance_source: "核实业绩来源",
    fill_profile_gaps: "补全资料",
    collect_quote_or_principle: "收集理念"
  };

  function escapeHtml(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function bars(pairs, accentKey) {
    var max = pairs.reduce(function (m, p) { return Math.max(m, p[1]); }, 1);
    return pairs.map(function (p) {
      var pct = (p[1] / max * 100).toFixed(1);
      var accent = accentKey && p[0] === accentKey ? " accent" : "";
      return '<div class="bar-row">' +
        '<div class="bl">' + escapeHtml(p[0]) + "</div>" +
        '<div class="bar-track"><div class="bar-fill' + accent + '" style="width:' + pct + '%"></div></div>' +
        '<div class="bv">' + p[1] + "</div></div>";
    }).join("");
  }

  function card(title, inner) {
    return '<div class="chart-card"><h3>' + escapeHtml(title) + "</h3>" + inner + "</div>";
  }

  var Dashboard = {
    rendered: false,
    render: function () {
      if (this.rendered) return;
      var d = window.KG.dashboard;

      var totals = [
        ["investors", "投资人"], ["resources", "资源"], ["edges", "关系"],
        ["principles", "投资理念"], ["claims", "业绩主张"]
      ].map(function (t) {
        return '<div class="stat"><div class="num">' + d.totals[t[0]] +
          '</div><div class="lbl">' + t[1] + "</div></div>";
      }).join("");
      document.getElementById("dash-totals").innerHTML = totals;

      var tierPairs = Object.keys(d.coverageTiers).map(function (k) {
        return [TIER_CN[k] || k, d.coverageTiers[k]];
      });
      var prioPairs = Object.keys(d.followupPriorities).sort().map(function (k) {
        return [k, d.followupPriorities[k]];
      });
      var actionPairs = Object.keys(d.followupActions).map(function (k) {
        return [ACTION_CN[k] || k, d.followupActions[k]];
      }).sort(function (a, b) { return b[1] - a[1]; });
      var histPairs = d.completenessHistogram.map(function (h) { return [String(h[0]) + " 分", h[1]]; });

      var charts =
        card("覆盖度分层", bars(tierPairs, "强覆盖")) +
        card("类别分布", bars(d.categories)) +
        card("完备度评分分布", bars(histPairs)) +
        card("跟进任务优先级", bars(prioPairs, "P1")) +
        card("跟进动作类型", bars(actionPairs)) +
        card("资源类型 Top 12", bars(d.resourceTypes));
      document.getElementById("dash-charts").innerHTML = charts;

      this.rendered = true;
    }
  };

  window.Dashboard = Dashboard;
})();
