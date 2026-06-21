/* 概览侧栏：左侧投资风格山峰列表（权重对比，点击下钻）。 */
(function () {
  "use strict";

  function escapeHtml(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  function weightBar(value, max) {
    var pct = max > 0 ? (value / max * 100).toFixed(1) : 0;
    return '<div class="wbar"><div class="wfill" style="width:' + pct + '%"></div></div>';
  }

  var Overview = {
    render: function () {
      var groups = window.Terrain.getGroups();
      var active = window.Terrain.getActiveGroup();
      var maxW = groups.reduce(function (m, g) { return Math.max(m, g.totalWeight); }, 1);
      var rows = groups.map(function (g) {
        var cls = "peak-row" + (g.key === active ? " active" : "");
        var dot = '<span class="pdot" style="background:' + window.Terrain.schoolColor(g.key) + '"></span>';
        return '<div class="' + cls + '" data-key="' + escapeHtml(g.key) + '">' +
          '<div class="peak-row-head"><span class="pn">' + dot + escapeHtml(g.name) + "</span>" +
          '<span class="pc">' + g.count + " 人</span></div>" +
          weightBar(g.totalWeight, maxW) + "</div>";
      }).join("");
      var el = document.getElementById("peak-list");
      el.innerHTML = rows;
      Array.prototype.forEach.call(el.querySelectorAll(".peak-row"), function (row) {
        row.addEventListener("click", function () {
          window.Terrain.enterPeak(row.getAttribute("data-key"));
        });
      });
    }
  };

  window.Overview = Overview;
})();
