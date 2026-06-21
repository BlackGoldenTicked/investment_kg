/* 单山视图：面包屑/返回 + 右侧按权重排序的人物榜。点行 focus 个人。 */
(function () {
  "use strict";

  var CATEGORY_CN = {
    master: "宗师", fund_manager: "基金经理", venture: "风险投资",
    private_equity: "私募股权", trader: "交易员", macro: "全球宏观",
    quant: "量化系统", allocator: "资产配置", fixed_income: "固定收益",
    real_assets: "实物资产", retail_or_independent: "个人投资者"
  };
  var TIER_CN = { strong: "强覆盖", usable: "可用", thin: "稀疏" };

  function escapeHtml(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function weightBar(value, max) {
    var pct = max > 0 ? (value / max * 100).toFixed(1) : 0;
    var color = window.Terrain.weightColor(value);
    return '<div class="wbar"><div class="wfill" style="width:' + pct +
      "%;background:" + color + '"></div></div>';
  }

  var PeakView = {
    show: function (group) {
      if (!group) return;
      document.getElementById("peak-name").textContent = group.name;
      document.getElementById("peak-count").textContent =
        group.count + " 人 · 总影响力 " + group.totalWeight;

      var maxW = group.nodes.length ? group.nodes[0].weight : 1;
      var rows = group.nodes.map(function (n, i) {
        var sub = [n.region, TIER_CN[n.tier] || n.tier]
          .filter(function (s) { return s && s !== "未知"; }).join(" · ");
        return '<div class="rank-row" data-id="' + escapeHtml(n.id) + '">' +
          '<span class="rk">' + (i + 1) + "</span>" +
          '<div class="rk-main"><div class="rk-head"><span class="rkn">' + escapeHtml(n.cn) +
          '</span><span class="rkw">' + n.weight + "</span></div>" +
          weightBar(n.weight, maxW) +
          '<div class="rk-sub">' + escapeHtml(sub) + "</div></div></div>";
      }).join("");
      var list = document.getElementById("peak-rank-list");
      list.innerHTML = rows;
      Array.prototype.forEach.call(list.querySelectorAll(".rank-row"), function (row) {
        row.addEventListener("click", function () {
          window.Terrain.focus(row.getAttribute("data-id"));
        });
      });
    },
    hide: function () {}
  };

  window.PeakView = PeakView;
})();
