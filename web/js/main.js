/* 视图编排：三层下钻（概览 ⇄ 山峰 ⇄ 个人）+ 群山/看板/检索 切换。
   统一的 setChrome 管理所有浮层显隐，杜绝相互遮盖。 */
(function () {
  "use strict";

  if (!window.KG || !window.KG.nodes) {
    console.error("[main] window.KG 数据未加载，无法初始化。");
    return;
  }

  var currentView = "terrain";
  var panelOpen = false;

  function el(id) { return document.getElementById(id); }
  function setDisp(id, show) { var n = el(id); if (n) n.style.display = show ? "" : "none"; }
  function setShow(id, show) { var n = el(id); if (n) n.classList.toggle("show", show); }

  // 单一真相源：根据 视图 / 地形模式 / 弹窗状态 决定每个浮层显隐。
  function setChrome() {
    var inTerrain = currentView === "terrain";
    var peak = window.Terrain.getMode() === "peak";

    setDisp("map", inTerrain);
    setDisp("title", !(inTerrain && peak));
    setDisp("hint", inTerrain && !panelOpen);
    // 搜索框在概览和单山里都常驻：单山人数多时同样需要定位某个人。
    setDisp("search", inTerrain && !panelOpen);
    // 风格列表在概览和单山里都常驻，便于直接切换山峰。
    setDisp("sidebar", inTerrain && !panelOpen);
    setShow("peak-bar", inTerrain && peak);
    setShow("peak-rank", inTerrain && peak && !panelOpen);

    el("view-dashboard").classList.toggle("active", currentView === "dashboard");
    el("view-search").classList.toggle("active", currentView === "search");

    if (inTerrain) window.Overview.render();   // 刷新列表高亮当前山峰
  }

  function showView(view) {
    currentView = view;
    if (view === "terrain") {
      if (window.Terrain.getMode() === "peak") window.Terrain.exitPeak();
    } else {
      window.Terrain.reset();   // 关闭弹窗与高亮
    }
    panelOpen = false;
    Array.prototype.forEach.call(el("view-switch").querySelectorAll("button"), function (b) {
      b.classList.toggle("active", b.getAttribute("data-view") === view);
    });
    setChrome();
    if (view === "dashboard") window.Dashboard.render();
    if (view === "search") window.Search.init();
  }

  window.App = {
    focusInvestor: function (id) {
      showView("terrain");
      window.requestAnimationFrame(function () { window.Terrain.focus(id); });
    },
    showView: showView,
    // 下钻/返回时布局重算、信标已清空 → 同步清空搜索框，避免残留旧关键字。
    onTerrainMode: function () { el("q").value = ""; setChrome(); },
    onPanel: function (open) { panelOpen = open; setChrome(); }
  };

  // --- 初始化 ---
  window.Terrain.init();
  window.Overview.render();
  setChrome();

  el("view-switch").addEventListener("click", function (e) {
    var btn = e.target.closest("button");
    if (btn) showView(btn.getAttribute("data-view"));
  });

  el("peak-back").addEventListener("click", function () { window.Terrain.exitPeak(); });

  // Logo / 标题：点击或回车回到群山概览（退出单山、看板、检索）。
  function backToOverview() { showView("terrain"); }
  var titleEl = el("title");
  titleEl.addEventListener("click", backToOverview);
  titleEl.addEventListener("keydown", function (e) {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); backToOverview(); }
  });

  el("q").addEventListener("input", function (e) {
    if (currentView !== "terrain") showView("terrain");
    window.Terrain.search(e.target.value);
  });
})();
