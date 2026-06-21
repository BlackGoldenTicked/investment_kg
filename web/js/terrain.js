/* 群山地形图：力导向布局 + KDE 等高线 + 尘埃 + 关系连线 + 节点。
   支持两层下钻：overview（多山峰概览）⇄ peak（单门派放大山）。
   节点大小与山体密度均由复合影响力 weight 驱动，形成权重对比。 */
(function () {
  "use strict";

  var W = 2000, H = 2000, PAD = 150;
  var GOLDEN = Math.PI * (3 - Math.sqrt(5));
  var OVERVIEW_TOP_N = 30;        // 概览每个山峰纳入密度场的人数（丰富山体纹理）
  var OVERVIEW_LABEL_N = 6;       // 概览每个山峰显示标签的人数
  var PEAK_LABEL_MAX = 28;        // 单山视图最多显示的山顶标签数（其余在侧榜）
  var LINK_COLOR = { 1: "#fbbf24", 2: "#94a3b8", 3: "#64748b" };
  var LINK_DASH = { 1: "none", 2: "6,4", 3: "2,3" };
  var REL_DIR = {
    1: { out: "师承", in: "传授" },
    2: { out: "合作", in: "合作" },
    3: { out: "影响", in: "受影响" }
  };

  var nodes, links, neighbors, byId;
  var svg, gWrap, zoom, contoursG, dustG, linkLayer, nodeG, peaksG, highlightG, link;
  var mode = "overview";          // overview | peak
  var activeGroup = null;
  var peakLabelIds = new Set();
  var overviewTopIds = new Set();
  var overviewLabelIds = new Set();
  var locked = false;

  var PEAK_SPREAD = 1.0;           // 概览山峰位置（原始布局，密度场彼此连通成片）

  // 每个门派一个专属低饱和色，用于区分不同山峰（等高线 + 侧栏色点）。
  var SCHOOL_COLORS = {
    value: "#e0a96d", quality: "#7dd3a8", growth: "#7cc4f0", trader: "#e58a8a",
    macro: "#b39ddb", quant: "#86cfc2", index: "#cbb892", activist: "#e2a0cd"
  };
  function schoolColor(key) { return SCHOOL_COLORS[key] || "#9fb0c4"; }

  // 影响力权重 → 颜色（暖金=高，冷灰=低）。
  var WEIGHT_BANDS = [
    { min: 55, color: "#fbbf24" },   // 顶级
    { min: 45, color: "#f6c453" },   // 很高
    { min: 35, color: "#e9d8a6" },   // 较高
    { min: 25, color: "#aebccb" },   // 中等
    { min: 0, color: "#788393" }     // 一般
  ];
  function weightColor(w) {
    for (var i = 0; i < WEIGHT_BANDS.length; i++) {
      if (w >= WEIGHT_BANDS[i].min) return WEIGHT_BANDS[i].color;
    }
    return "#788393";
  }

  function peakTable() { return window.KG.peaksByStyle; }
  function groupOf(n) { return n.gStyle; }
  function groupName(key) { var p = peakTable()[key]; return (p && p.name) || key; }
  function isVisible(n) {
    return mode === "overview" ? overviewTopIds.has(n.id) : groupOf(n) === activeGroup;
  }
  function visibleNodes() { return mode === "overview" ? nodes : nodes.filter(isVisible); }

  // --- 分组（按当前聚类模式），供概览侧栏与单山侧榜复用 ---
  function getGroups() {
    var peaks = peakTable();
    var map = {};
    nodes.forEach(function (n) { var g = groupOf(n); (map[g] = map[g] || []).push(n); });
    return Object.keys(map).map(function (g) {
      var arr = map[g].slice().sort(function (a, b) { return b.weight - a.weight; });
      return {
        key: g,
        name: (peaks[g] && peaks[g].name) || g,
        nodes: arr,
        count: arr.length,
        totalWeight: arr.reduce(function (s, n) { return s + n.weight; }, 0),
        topWeight: arr.length ? arr[0].weight : 0
      };
    }).sort(function (a, b) { return b.totalWeight - a.totalWeight; });
  }

  // === 布局 ===
  // 权重高→靠山心、低→靠山脚；角度随机 + 半径强扰动 → 不规则点云，
  // 使密度场不对称，等高线呈现参考图那种蜿蜒有机的地形（而非正圆）。
  function placeCluster(arr, cx, cy, spread) {
    var ws = arr.map(function (n) { return n.weight; });
    var max = Math.max.apply(null, ws), min = Math.min.apply(null, ws);
    var span = (max - min) || 1;
    arr.forEach(function (n) {
      var norm = (n.weight - min) / span;                       // 1 高 .. 0 低
      var base = spread * (0.05 + 0.95 * Math.pow(1 - norm, 0.7));
      var ang = Math.random() * 2 * Math.PI;                    // 随机角度
      var rad = base * (0.55 + Math.random() * 0.7);            // 半径强扰动
      n.tx = cx + Math.cos(ang) * rad;
      n.ty = cy + Math.sin(ang) * rad;
      n.x = n.tx; n.y = n.ty;
    });
  }

  // 山峰位置以画布中心为基准向外扩散，拉大山峰间距。
  function peakXY(p) {
    return {
      x: (0.5 + (p.x - 0.5) * PEAK_SPREAD) * W,
      y: (0.5 + (p.y - 0.5) * PEAK_SPREAD) * H
    };
  }

  function layoutOverview() {
    var peaks = peakTable();
    var groups = {};
    nodes.forEach(function (n) { var g = groupOf(n); (groups[g] = groups[g] || []).push(n); });
    overviewTopIds = new Set();
    overviewLabelIds = new Set();
    var laidOut = [];
    Object.keys(groups).forEach(function (g) {
      var arr = groups[g].slice().sort(function (a, b) { return b.weight - a.weight; });
      var top = arr.slice(0, OVERVIEW_TOP_N);
      var p = peaks[g] || { x: 0.5, y: 0.5 };
      var c = peakXY(p);
      top.forEach(function (n, i) {
        overviewTopIds.add(n.id);
        if (i < OVERVIEW_LABEL_N) overviewLabelIds.add(n.id);
      });
      var spread = 70 + Math.sqrt(top.length) * 34;
      placeCluster(top, c.x, c.y, spread);
      laidOut = laidOut.concat(top);
      // 其余成员停在山心（概览隐藏，下钻时重新布局）。
      arr.slice(OVERVIEW_TOP_N).forEach(function (n) {
        n.tx = c.x; n.ty = c.y; n.x = n.tx; n.y = n.ty;
      });
    });
    // 适度聚拢 + 较小碰撞 → 每座山节点密集成形，呈现单山般的细节起伏。
    relax(0.18, -24, function (d) { return d.r * 0.85 + 12; }, 300, laidOut);
  }

  function layoutPeak() {
    var arr = nodes.filter(isVisible).sort(function (a, b) { return b.weight - a.weight; });
    // 权重高居山心、低在山脚；更大的山脚展开 → 山顶尖、山腰山脚分明。
    var spread = Math.min(860, 210 + Math.sqrt(arr.length) * 60);
    placeCluster(arr, 0.5 * W, 0.46 * H, spread);
    relax(0.14, -50, function (d) { return d.r * 0.85 + 14; }, 320, arr);
    // 标记本山显示标签的 top-N
    peakLabelIds = new Set(arr.slice(0, PEAK_LABEL_MAX).map(function (n) { return n.id; }));
  }

  function relax(posStrength, charge, collideR, ticks, subset) {
    var simNodes = subset || nodes;
    var sim = d3.forceSimulation(simNodes)
      .force("x", d3.forceX(function (d) { return d.tx; }).strength(posStrength))
      .force("y", d3.forceY(function (d) { return d.ty; }).strength(posStrength))
      .force("charge", d3.forceManyBody().strength(charge))
      .force("collide", d3.forceCollide().radius(collideR).strength(0.85))
      .stop();
    for (var i = 0; i < ticks; i++) sim.tick();
    simNodes.forEach(function (n) {
      n.x = Math.max(PAD, Math.min(W - PAD, n.x));
      n.y = Math.max(PAD, Math.min(H - PAD, n.y));
    });
  }

  function computeLayout() {
    if (mode === "peak") layoutPeak(); else layoutOverview();
  }

  // === KDE 密度场（权重驱动山体高度） ===
  // 网格四周留白边距 M，使所有等高线都在内部自然闭合，不会被裁成方框边界。
  var FIELD_MARGIN = 360;
  function buildContours(list, bwBase) {
    var base = bwBase != null ? bwBase : (mode === "peak" ? 56 : 142);
    var cell = 8, M = FIELD_MARGIN;
    var gw = Math.ceil((W + 2 * M) / cell), gh = Math.ceil((H + 2 * M) / cell);
    var dens = new Float64Array(gw * gh);
    list.forEach(function (n) {
      var bw = n.r * 1.4 + base;
      var w = n.weight || n.r, cx = (n.x + M) / cell, cy = (n.y + M) / cell, br = bw / cell;
      var x0 = Math.max(0, Math.floor(cx - br * 3)), x1 = Math.min(gw - 1, Math.ceil(cx + br * 3));
      var y0 = Math.max(0, Math.floor(cy - br * 3)), y1 = Math.min(gh - 1, Math.ceil(cy + br * 3));
      for (var gy = y0; gy <= y1; gy++) for (var gx = x0; gx <= x1; gx++) {
        var dx = gx - cx, dy = gy - cy, d2 = (dx * dx + dy * dy) / (br * br);
        dens[gy * gw + gx] += w * Math.exp(-d2 * 0.5);
      }
    });
    var sm = new Float64Array(gw * gh);
    for (var y = 0; y < gh; y++) for (var x = 0; x < gw; x++) {
      var s = 0, c = 0;
      for (var j = -1; j <= 1; j++) for (var i = -1; i <= 1; i++) {
        var xx = x + i, yy = y + j;
        if (xx >= 0 && xx < gw && yy >= 0 && yy < gh) { s += dens[yy * gw + xx]; c++; }
      }
      sm[y * gw + x] = s / c;
    }
    var maxD = 0;
    for (var k = 0; k < sm.length; k++) if (sm[k] > maxD) maxD = sm[k];
    var thresholds = d3.range(0.012, 1.0, 0.02).map(function (t) { return t * maxD; });
    var contours = d3.contours().size([gw, gh]).smooth(true).thresholds(thresholds)(sm);
    return { cell: cell, m: M, gw: gw, gh: gh, sm: sm, maxD: maxD || 1, contours: contours };
  }

  function renderField(fadeIn) {
    function drawContours(f, minOp, maxOp, widthScale) {
      var cN = f.contours.length || 1;
      contoursG.append("g").selectAll("path").data(f.contours).join("path")
        .attr("d", d3.geoPath(d3.geoIdentity().scale(f.cell).translate([-f.m, -f.m])))
        .attr("fill", "none").attr("stroke", "#c8d0dc")
        .attr("stroke-width", function (d, i) { return 0.4 + i / cN * widthScale; })
        .attr("stroke-opacity", 0)
        .transition().duration(fadeIn ? 700 : 0)
        .attr("stroke-opacity", function (d, i) { return minOp + Math.pow(i / cN, 1.4) * (maxOp - minOp); });
    }

    contoursG.selectAll("*").remove();
    var vis = visibleNodes();
    // 单一合并密度场 + 不规则点云 → 蜿蜒有机、彼此连通的等高地形。
    var fm = buildContours(vis, mode === "peak" ? 70 : 96);
    drawContours(fm, 0.13, 0.5, 0.7);
    var dust = [];
    for (var i = 0; i < 3000; i++) {
      var x = Math.random() * W, y = Math.random() * H;
      var gx = Math.floor((x + fm.m) / fm.cell), gy = Math.floor((y + fm.m) / fm.cell);
      var p = fm.sm[gy * fm.gw + gx] / fm.maxD;
      if (Math.random() < p * 0.9 + 0.02) dust.push([x, y, p]);
    }
    dustG.selectAll("circle").remove();
    dustG.selectAll("circle").data(dust).join("circle")
      .attr("cx", function (d) { return d[0]; }).attr("cy", function (d) { return d[1]; })
      .attr("r", function (d) { return 0.6 + d[2] * 1.4; })
      .attr("fill", "#ffffff").attr("fill-opacity", 0)
      .transition().duration(fadeIn ? 700 : 0)
      .attr("fill-opacity", function (d) { return 0.06 + d[2] * 0.28; });
  }

  function renderPeaks(animate) {
    // overview：显示全部山峰名（可点击下钻）；peak 模式：清空（山名在面包屑里）。
    var data = mode === "peak" ? [] : Object.keys(peakTable()).map(function (key) {
      var p = peakTable()[key];
      var c = peakXY(p);
      return { key: key, name: p.name, x: c.x, y: c.y, color: schoolColor(key) };
    });
    var sel = peaksG.selectAll("text").data(data, function (d) { return d.key; });
    sel.exit().transition().duration(400).style("opacity", 0).remove();
    var enter = sel.enter().append("text")
      .attr("text-anchor", "middle").style("cursor", "pointer")
      .style("font-size", "27px").style("font-weight", "300").style("letter-spacing", "6px")
      .style("opacity", 0)
      .on("click", function (e, d) { e.stopPropagation(); enterPeak(d.key); });
    enter.merge(sel)
      .text(function (d) { return d.name; })
      .style("fill", function (d) { return d.color; })
      .transition().duration(animate ? 700 : 0)
      .attr("x", function (d) { return d.x; }).attr("y", function (d) { return d.y - 52; })
      .style("opacity", 0.4);
  }

  function positionNodes(animate) {
    var t = animate ? nodeG.transition().duration(800).ease(d3.easeCubicInOut) : nodeG;
    t.attr("transform", function (d) { return "translate(" + d.x + "," + d.y + ")"; });
    var lt = animate ? link.transition().duration(800).ease(d3.easeCubicInOut) : link;
    lt.attr("x1", function (d) { return d.source.x; }).attr("y1", function (d) { return d.source.y; })
      .attr("x2", function (d) { return d.target.x; }).attr("y2", function (d) { return d.target.y; });
  }

  function buildNodeMarkers() {
    nodeG = gWrap.append("g").attr("class", "nodes").selectAll("g").data(nodes).join("g")
      .attr("transform", function (d) { return "translate(" + d.x + "," + d.y + ")"; })
      .style("cursor", "pointer")
      .on("click", function (e, d) { e.stopPropagation(); focus(d); })
      .on("mouseover", function (e, d) { if (!locked && isVisible(d)) hover(d); })
      .on("mouseout", function () { if (!locked) clearHover(); });

    nodeG.each(function (d) {
      var g = d3.select(this);
      var color = weightColor(d.weight);
      if (d.r >= 18) {
        var s = d.r * 0.55;
        g.append("path").attr("class", "marker")
          .attr("d", "M0," + (-s) + " L" + (s * 0.92) + "," + (s * 0.6) + " L" + (-s * 0.92) + "," + (s * 0.6) + " Z")
          .attr("fill", color).attr("fill-opacity", 0.95);
      } else {
        g.append("circle").attr("class", "marker").attr("r", Math.max(1.4, d.r * 0.13))
          .attr("fill", color).attr("fill-opacity", 0.3 + d.r * 0.01);
      }
    });
    nodeG.append("text").attr("class", "nlabel")
      .attr("y", function (d) { return d.r >= 18 ? d.r * 0.6 + 18 : 13; })
      .text(function (d) { return d.cn; }).attr("text-anchor", "middle")
      .style("font-size", function (d) { return d.r >= 22 ? "19px" : d.r >= 18 ? "16px" : "12px"; })
      .style("fill", "#e8eaed").style("opacity", 0);
  }

  // === 可见性与标签 ===
  function labelOpacity(d) {
    if (mode === "peak") return peakLabelIds.has(d.id) ? 0.95 : 0;
    return overviewLabelIds.has(d.id) ? 0.95 : 0;
  }
  function applyVisibility() {
    nodeG.style("opacity", function (n) { return isVisible(n) ? 1 : 0; })
      .style("pointer-events", function (n) { return isVisible(n) ? "all" : "none"; });
    nodeG.selectAll(".nlabel").style("opacity", labelOpacity);
  }

  function refresh(animate) {
    computeLayout();
    renderField(animate);
    renderPeaks(animate);
    positionNodes(animate);
    applyVisibility();
  }

  function defaultTransform() {
    // 概览放大 1.25 倍居中；单山放大 1.5 倍并以山体中心(0.5,0.46)对准视口中心。
    if (mode === "peak") {
      var k = 1.5, mcx = 0.5 * W, mcy = 0.46 * H;
      return d3.zoomIdentity.translate(W / 2 - k * mcx, H / 2 - k * mcy).scale(k);
    }
    return d3.zoomIdentity.translate(-W * 0.075, -H * 0.075).scale(1.15);
  }
  function resetZoom(animate) {
    if (!zoom) return;
    if (animate === false) svg.call(zoom.transform, defaultTransform());
    else svg.transition().duration(600).call(zoom.transform, defaultTransform());
  }

  // === 搜索信标：金色脉冲环，标出命中者的精确位置（低权重小点也能一眼找到） ===
  var BEACON_MAX = 24;            // 命中过多时只标前 N 个，避免满屏信标
  var BEACON_ZOOM_MAX = 12;       // 命中数 ≤ N 时镜头自动飞向命中区域

  function clearBeacons() {
    if (highlightG) highlightG.selectAll("*").remove();
  }

  // 把命中节点转成信标数据（新对象，不改动节点本身）。
  // 概览中不可见的命中者停在山心，多个同山命中沿黄金角散开避免重叠；
  // 这类隐藏命中额外显示姓名（其节点标签处于隐藏状态）。
  function beaconData(matches) {
    var hiddenCount = {};
    return matches.slice(0, BEACON_MAX).map(function (n) {
      if (isVisible(n)) return { id: n.id, cn: n.cn, x: n.x, y: n.y, named: false };
      var g = groupOf(n);
      var i = hiddenCount[g] = (hiddenCount[g] || 0) + 1;
      var ang = i * GOLDEN, rad = 30 * Math.sqrt(i);
      return {
        id: n.id, cn: n.cn, named: true,
        x: n.x + Math.cos(ang) * rad,
        y: n.y + Math.sin(ang) * rad
      };
    });
  }

  function drawBeacons(list) {
    clearBeacons();
    var g = highlightG.selectAll("g").data(list).join("g")
      .attr("class", "beacon")
      .attr("transform", function (d) { return "translate(" + d.x + "," + d.y + ")"; })
      .style("cursor", "pointer")
      .on("click", function (e, d) { e.stopPropagation(); focusById(d.id); });
    g.append("circle").attr("class", "beacon-pulse").attr("r", 30);
    g.append("circle").attr("class", "beacon-ring").attr("r", 12);
    g.append("circle").attr("class", "beacon-dot").attr("r", 3);
    g.filter(function (d) { return d.named; })
      .append("text").attr("y", -42).text(function (d) { return d.cn; });
  }

  // 镜头飞向一组坐标的包围盒中心；anchorY 控制目标点落在视口的垂直位置
  // （详情面板占据底部时，把人物锚定在偏上方）。
  function zoomTo(list, opts) {
    if (!zoom || !list.length) return;
    var o = opts || {};
    var x0 = d3.min(list, function (n) { return n.x; }), x1 = d3.max(list, function (n) { return n.x; });
    var y0 = d3.min(list, function (n) { return n.y; }), y1 = d3.max(list, function (n) { return n.y; });
    var cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    var fit = Math.min(W / (x1 - x0 + 420), H / (y1 - y0 + 420)) * 0.9;
    var k = Math.max(0.9, Math.min(o.maxK || 2.4, fit));
    var ay = o.anchorY != null ? o.anchorY : 0.5;
    var t = d3.zoomIdentity.translate(W / 2 - k * cx, H * ay - k * cy).scale(k);
    svg.transition().duration(o.duration || 750).call(zoom.transform, t);
  }

  // === 交互 ===
  function hover(d) {
    var keep = neighbors[d.id] || new Set(); keep.add(d.id);
    nodeG.style("opacity", function (n) { return isVisible(n) ? (keep.has(n.id) ? 1 : 0.18) : 0; });
    nodeG.selectAll(".nlabel").style("opacity", function (n) {
      if (!isVisible(n)) return 0;
      return keep.has(n.id) ? 0.95 : labelOpacity(n) * 0.4;
    });
  }
  function clearHover() {
    nodeG.style("opacity", function (n) { return isVisible(n) ? 1 : 0; });
    nodeG.selectAll(".nlabel").style("opacity", labelOpacity);
  }

  function relationsFor(d) {
    return links.filter(function (l) {
      return l.source.id === d.id || l.target.id === d.id;
    }).map(function (l) {
      var outgoing = l.source.id === d.id;
      var other = outgoing ? l.target : l.source;
      var dir = REL_DIR[l.type][outgoing ? "out" : "in"];
      if (l.via) dir += " · " + l.via;
      return { id: other.id, cn: other.cn, label: dir };
    });
  }

  function focus(d) {
    locked = true;
    clearBeacons();
    var keep = neighbors[d.id] || new Set(); keep.add(d.id);
    nodeG.style("opacity", function (n) {
      if (mode === "peak" && !isVisible(n)) return 0;
      return keep.has(n.id) ? 1 : 0.12;
    });
    nodeG.selectAll(".nlabel").style("opacity", function (n) { return keep.has(n.id) ? 1 : 0; });
    link.attr("stroke-opacity", function (l) { return (l.source.id === d.id || l.target.id === d.id) ? 0.55 : 0; })
      .attr("stroke", function (l) { return LINK_COLOR[l.type]; })
      .attr("stroke-dasharray", function (l) { return LINK_DASH[l.type]; });
    window.Panel.show(d, relationsFor(d));
  }

  function reset() {
    locked = false;
    clearHover();
    clearBeacons();
    link.attr("stroke-opacity", 0);
    window.Panel.hide();
  }

  // 检索/信标跳转入口：必要时先下钻到所属山峰，再聚焦并用信标 + 镜头标出此人。
  function focusById(id) {
    var d = byId[id];
    if (!d) return;
    if (!isVisible(d)) enterPeak(groupOf(d));
    focus(d);
    drawBeacons([{ id: d.id, cn: d.cn, x: d.x, y: d.y, named: false }]);
    zoomTo([d], { anchorY: 0.38, maxK: mode === "peak" ? 2.2 : 2.0, duration: 900 });
  }

  function enterPeak(groupKey) {
    mode = "peak";
    activeGroup = groupKey;
    reset();
    resetZoom();
    refresh(true);
    if (window.PeakView) window.PeakView.show(getGroups().filter(function (g) { return g.key === groupKey; })[0]);
    if (window.App && window.App.onTerrainMode) window.App.onTerrainMode();
  }

  function exitPeak() {
    mode = "overview";
    activeGroup = null;
    reset();
    resetZoom();
    refresh(true);
    if (window.PeakView) window.PeakView.hide();
    if (window.App && window.App.onTerrainMode) window.App.onTerrainMode();
  }

  var Terrain = {
    init: function () {
      nodes = window.KG.nodes;
      byId = {};
      nodes.forEach(function (n) { byId[n.id] = n; });
      links = window.KG.links.reduce(function (acc, l) {
        var s = byId[l.source], t = byId[l.target];
        if (s && t) acc.push({ source: s, target: t, type: l.type, via: l.via });
        return acc;
      }, []);

      svg = d3.select("#map").attr("viewBox", "0 0 " + W + " " + H);
      gWrap = svg.append("g");
      zoom = d3.zoom().scaleExtent([0.4, 6]).on("zoom", function (e) { gWrap.attr("transform", e.transform); });
      svg.call(zoom);
      svg.on("click", reset);

      computeLayout();

      neighbors = {};
      links.forEach(function (l) {
        (neighbors[l.source.id] = neighbors[l.source.id] || new Set()).add(l.target.id);
        (neighbors[l.target.id] = neighbors[l.target.id] || new Set()).add(l.source.id);
      });

      contoursG = gWrap.append("g").attr("class", "contours");
      dustG = gWrap.append("g").attr("class", "dust");
      linkLayer = gWrap.append("g").attr("class", "links");
      link = linkLayer.selectAll("line").data(links).join("line")
        .attr("x1", function (d) { return d.source.x; }).attr("y1", function (d) { return d.source.y; })
        .attr("x2", function (d) { return d.target.x; }).attr("y2", function (d) { return d.target.y; })
        .attr("stroke", "#fbbf24").attr("stroke-width", 1).attr("stroke-opacity", 0);
      peaksG = gWrap.append("g").attr("class", "peaks");

      renderField(false);
      buildNodeMarkers();
      highlightG = gWrap.append("g").attr("class", "beacons");   // 信标层置于节点之上
      renderPeaks(false);
      applyVisibility();
      resetZoom(false);
    },

    enterPeak: enterPeak,
    exitPeak: exitPeak,
    getMode: function () { return mode; },
    getActiveGroup: function () { return activeGroup; },
    getGroups: getGroups,
    weightColor: weightColor,
    schoolColor: schoolColor,

    focus: focusById,

    reset: reset,

    search: function (query) {
      var v = (query || "").trim().toLowerCase();
      if (!v) { reset(); resetZoom(); return; }
      function match(n) {
        return n.cn.toLowerCase().indexOf(v) >= 0 ||
          (n.en && n.en.toLowerCase().indexOf(v) >= 0) ||
          (n.org && n.org.toLowerCase().indexOf(v) >= 0);
      }
      // 全量匹配（含概览中隐藏的低权重人物）；单山模式只匹配本山成员。
      var hits = nodes.filter(function (n) {
        return match(n) && (mode !== "peak" || groupOf(n) === activeGroup);
      });
      nodeG.style("opacity", function (n) { return !isVisible(n) ? 0 : (match(n) ? 1 : 0.08); });
      nodeG.selectAll(".nlabel").style("opacity", function (n) { return isVisible(n) && match(n) ? 1 : 0; });
      var beacons = beaconData(hits);
      drawBeacons(beacons);
      // 命中少 → 镜头飞向命中区域；命中多或无 → 回到默认视角看全局信标。
      if (beacons.length && beacons.length <= BEACON_ZOOM_MAX) zoomTo(beacons);
      else resetZoom();
    }
  };

  window.Terrain = Terrain;
})();
