/* 投资人详情面板：富信息渲染，关系 chip 可跳转，支持维基百科跳转。统一中文。 */
(function () {
  "use strict";

  var CATEGORY_CN = {
    master: "宗师", fund_manager: "基金经理", venture: "风险投资",
    private_equity: "私募股权", trader: "交易员", macro: "全球宏观",
    quant: "量化系统", allocator: "资产配置", fixed_income: "固定收益",
    real_assets: "实物资产", retail_or_independent: "个人投资者"
  };
  var STYLE_CN = {
    value: "价值投资", quality: "品质成长", growth: "成长创投", trader: "趋势交易",
    macro: "全球宏观", quant: "量化系统", index: "指数配置", activist: "事件维权"
  };
  var TIER_CN = { strong: "强覆盖", usable: "可用", thin: "稀疏" };
  var CONF_CN = { high: "高可信", medium: "中可信", low: "低可信" };
  var PTYPE_CN = {
    general_principle: "通用原则", risk_management: "风险管理",
    quality_growth: "品质成长", valuation: "估值", quant_process: "量化流程"
  };
  var EVID_CN = { medium: "中", low: "低", weak: "弱" };
  var RESTYPE_CN = {
    encyclopedia_profile: "百科", official_website: "官网", wikidata_profile: "维基数据",
    seed_profile_source: "资料", official_profile: "官方简介", bio: "生平",
    profile_source: "资料", filing: "监管文件", book: "著作", ranking: "榜单",
    boundary_profile_source: "资料", profile: "简介", article: "文章",
    news_profile: "新闻", interview: "访谈", award: "奖项", blog: "博客",
    letters: "信件", fund_profile: "基金", podcast: "播客", official_filing: "监管文件",
    official_bio: "官方生平", press_release: "新闻稿", official_report: "报告",
    official_history: "历史", video: "视频", paper: "论文"
  };
  var TAG_CN = {
    value: "价值", quality: "品质", growth: "成长", "deep value": "深度价值",
    macro: "宏观", "global macro": "全球宏观", quant: "量化", quantitative: "量化",
    momentum: "动量", "long-term compounding": "长期复利", contrarian: "逆向",
    activist: "激进维权", distressed: "困境投资", "index": "指数", indexing: "指数化",
    arbitrage: "套利", "risk management": "风险管理", concentrated: "集中持仓",
    diversified: "分散", "venture capital": "风险投资", "private equity": "私募股权",
    "emerging markets": "新兴市场", "fixed income": "固定收益", "insurance float": "保险浮存金",
    reflexivity: "反身性", currencies: "外汇", "trend following": "趋势跟踪",
    "buy and hold": "买入持有", dividends: "股息", technology: "科技", biotech: "生物科技"
  };

  function el(id) { return document.getElementById(id); }

  function escapeHtml(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function tagCn(t) { return TAG_CN[String(t).toLowerCase()] || t; }
  function resTypeCn(t) { return RESTYPE_CN[t] || t || "链接"; }

  function metaHtml(node) {
    var parts = [];
    if (node.region && node.region !== "未知") parts.push(escapeHtml(node.region));
    if (node.org) parts.push(escapeHtml(node.org));
    if (node.birth) parts.push(escapeHtml(node.birth));
    if (CONF_CN[node.confidence]) parts.push(escapeHtml(CONF_CN[node.confidence]));
    if (TIER_CN[node.tier]) parts.push(escapeHtml(TIER_CN[node.tier]));
    var color = window.Terrain && window.Terrain.weightColor ? window.Terrain.weightColor(node.weight) : "#fbbf24";
    var badge = '<b class="wbadge" style="color:' + color + ';border-color:' + color + '">影响力 ' + node.weight + "</b>";
    return badge + '<span class="meta-rest">' + parts.join(" · ") + "</span>";
  }

  // 每个数据维度一个带色区块（左色条 + 同色标题），提升可读与维度区分。
  function section(klass, label, inner) {
    if (!inner) return "";
    return '<section class="psec ' + klass + '"><div class="section-label">' +
      escapeHtml(label) + "</div>" + inner + "</section>";
  }

  function tagsHtml(tags) {
    if (!tags || !tags.length) return "";
    var chips = tags.map(function (t) {
      return '<span class="chip">' + escapeHtml(tagCn(t)) + "</span>";
    });
    return section("sec-tags", "风格标签", '<div class="rel">' + chips.join("") + "</div>");
  }

  function principlesHtml(principles) {
    if (!principles || !principles.length) return "";
    var items = principles.map(function (p) {
      return '<div class="pitem"><span class="ptype">' + escapeHtml(PTYPE_CN[p.type] || p.type || "") +
        "</span><span class=\"ptext\">" + escapeHtml(p.text) + "</span></div>";
    });
    return section("sec-principle", "投资理念", '<div class="plist">' + items.join("") + "</div>");
  }

  function claimsHtml(claims) {
    if (!claims || !claims.length) return "";
    var items = claims.map(function (c) {
      var ev = c.evidence ? "证据·" + (EVID_CN[c.evidence] || c.evidence) : "";
      return '<div class="pitem"><span class="ptype">' + escapeHtml(ev) +
        "</span><span class=\"ptext\">" + escapeHtml(c.text) + "</span></div>";
    });
    return section("sec-claim", "业绩主张", '<div class="plist">' + items.join("") + "</div>");
  }

  function resourcesHtml(resources) {
    if (!resources || !resources.length) return "";
    var chips = resources.slice(0, 24).map(function (r) {
      return '<a class="reschip" href="' + escapeHtml(r.url) + '" target="_blank" rel="noopener">' +
        escapeHtml(r.title || r.url) +
        '<span class="rt">' + escapeHtml(resTypeCn(r.type)) + "</span></a>";
    });
    return section("sec-resource", "资源链接 (" + resources.length + ")",
      '<div class="reslist">' + chips.join("") + "</div>");
  }

  function relationsHtml(relations) {
    if (!relations || !relations.length) return "";
    var chips = relations.map(function (rel) {
      return '<span class="rchip" data-rel-id="' + escapeHtml(rel.id) + '">' +
        escapeHtml(rel.cn) + " · " + escapeHtml(rel.label) + "</span>";
    });
    return section("sec-relation", "关系脉络", '<div class="rel">' + chips.join("") + "</div>");
  }

  function searchUrls(node) {
    var ytKey = encodeURIComponent((node.en || node.cn || "") + " investor");
    var biliKey = encodeURIComponent(node.cn || node.en || "");
    return {
      youtube: "https://www.youtube.com/results?search_query=" + ytKey,
      bili: "https://search.bilibili.com/all?keyword=" + biliKey
    };
  }

  function renderGraph(node, relations) {
    var svg = d3.select("#p-graph-svg");
    svg.selectAll("*").remove();
    var Wd = 520, Hd = 440, cx = Wd / 2, cy = Hd / 2;
    svg.attr("viewBox", "0 0 " + Wd + " " + Hd);

    var people = (relations || []).map(function (r) {
      return { type: "person", id: r.id, label: r.cn, sub: r.label };
    });
    var orgs = (node.orgs || []).map(function (o) {
      return { type: "org", label: o.name, sub: o.rel };
    });
    var items = people.concat(orgs).slice(0, 11);

    if (!items.length) {
      svg.append("text").attr("x", cx).attr("y", cy).attr("text-anchor", "middle")
        .attr("class", "gi-label").text("暂无关系数据");
      return;
    }

    var R = Math.min(165, 110 + items.length * 6);
    items.forEach(function (it, i) {
      // 从正上方顺时针均匀分布；奇偶交错半径，减少标签横向重叠。
      var ang = -Math.PI / 2 + i / items.length * 2 * Math.PI;
      var r = R - (i % 2) * 34;
      it.ang = ang; it.x = cx + Math.cos(ang) * r; it.y = cy + Math.sin(ang) * r;
    });

    var g = svg.append("g");
    g.selectAll("line").data(items).join("line")
      .attr("x1", cx).attr("y1", cy).attr("x2", function (d) { return d.x; }).attr("y2", function (d) { return d.y; })
      .attr("stroke", function (d) { return d.type === "person" ? "#a78bfa" : "#38bdf8"; })
      .attr("stroke-opacity", 0.32).attr("stroke-width", 1);

    var centerColor = window.Terrain.weightColor(node.weight);
    g.append("circle").attr("cx", cx).attr("cy", cy).attr("r", 13)
      .attr("fill", centerColor).attr("stroke", "#0a0a0c").attr("stroke-width", 2);
    g.append("text").attr("x", cx).attr("y", cy + 30).attr("text-anchor", "middle")
      .attr("class", "gc-center").text(node.cn);

    var ng = g.selectAll("g.gi").data(items).join("g").attr("class", "gi")
      .attr("transform", function (d) { return "translate(" + d.x + "," + d.y + ")"; })
      .style("cursor", function (d) { return d.type === "person" ? "pointer" : "default"; })
      .on("click", function (e, d) {
        if (d.type === "person" && window.App) window.App.focusInvestor(d.id);
      });
    ng.each(function (d) {
      var s = d3.select(this);
      if (d.type === "person") s.append("circle").attr("r", 6.5).attr("fill", "#a78bfa");
      else s.append("rect").attr("x", -5.5).attr("y", -5.5).attr("width", 11).attr("height", 11)
        .attr("fill", "#38bdf8").attr("transform", "rotate(45)");
    });
    // 名称 + 关系类型（机构关系如“执掌”），名字尽量完整显示。
    ng.append("text")
      .attr("x", function (d) { return Math.cos(d.ang) >= 0 ? 11 : -11; })
      .attr("text-anchor", function (d) { return Math.cos(d.ang) >= 0 ? "start" : "end"; })
      .attr("dy", "-0.05em").attr("class", "gi-label")
      .text(function (d) { return d.label.length > 11 ? d.label.slice(0, 11) + "…" : d.label; });
    ng.append("text")
      .attr("x", function (d) { return Math.cos(d.ang) >= 0 ? 11 : -11; })
      .attr("text-anchor", function (d) { return Math.cos(d.ang) >= 0 ? "start" : "end"; })
      .attr("dy", "1.15em").attr("class", "gi-sub")
      .text(function (d) { return d.sub || ""; });
  }

  // 确定性伪随机，保证同一投资人每次绘制的星点一致。
  function makeRng(seed) {
    var s = seed % 2147483647; if (s <= 0) s += 2147483646;
    return function () { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
  }
  function seedOf(str) {
    var h = 2166136261; str = String(str || "x");
    for (var i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = (h * 16777619) >>> 0; }
    return h % 2147483647 || 1;
  }

  // 面板背景艺术层：金色雕版肖像（约画面 2/4–3/4 处）+ 金色星轨、放射线与星点。
  // 全部在同一像素坐标系内绘制，肖像与金线天然对齐；左侧渐变遮罩保证文字清晰。
  function renderPanelArt(node) {
    var p = el("panel");
    var svg = d3.select("#p-bg");
    svg.selectAll("*").remove();
    var W = p.clientWidth, H = p.clientHeight;
    if (!W || !H) return;
    svg.attr("viewBox", "0 0 " + W + " " + H).attr("preserveAspectRatio", "none");

    var GOLD = "#c8973a", GOLD_HI = "#f2cf76";
    var fx = W * 0.64, fy = H * 0.36;          // 肖像/星轨焦点（脸部）
    var rng = makeRng(seedOf(node.cn));
    var ph = Math.min(H * 0.98, W * 0.58);
    var px = fx - ph * 0.56;
    var py = fy - ph * 0.25;

    var defs = svg.append("defs");
    var glow = defs.append("radialGradient").attr("id", "p-portrait-glow")
      .attr("cx", "60%").attr("cy", "38%").attr("r", "64%");
    glow.append("stop").attr("offset", "0%").attr("stop-color", GOLD_HI).attr("stop-opacity", 0.18);
    glow.append("stop").attr("offset", "45%").attr("stop-color", GOLD).attr("stop-opacity", 0.08);
    glow.append("stop").attr("offset", "100%").attr("stop-color", GOLD).attr("stop-opacity", 0);

    var feather = defs.append("radialGradient").attr("id", "p-portrait-feather")
      .attr("cx", "55%").attr("cy", "42%").attr("r", "58%");
    feather.append("stop").attr("offset", "0%").attr("stop-color", "white").attr("stop-opacity", 1);
    feather.append("stop").attr("offset", "64%").attr("stop-color", "white").attr("stop-opacity", 0.96);
    feather.append("stop").attr("offset", "82%").attr("stop-color", "white").attr("stop-opacity", 0.42);
    feather.append("stop").attr("offset", "100%").attr("stop-color", "white").attr("stop-opacity", 0);
    defs.append("mask").attr("id", "p-portrait-mask")
      .append("rect").attr("x", px).attr("y", py).attr("width", ph).attr("height", ph)
      .attr("fill", "url(#p-portrait-feather)");

    // 左侧暗幕：保护文字，同时让肖像和星轨在中部逐渐显现。
    var mask = defs.append("linearGradient").attr("id", "p-bg-mask")
      .attr("x1", "0").attr("y1", "0").attr("x2", "1").attr("y2", "0");
    mask.append("stop").attr("offset", "0%").attr("stop-color", "#07080a").attr("stop-opacity", 0.98);
    mask.append("stop").attr("offset", "30%").attr("stop-color", "#07080a").attr("stop-opacity", 0.9);
    mask.append("stop").attr("offset", "52%").attr("stop-color", "#07080a").attr("stop-opacity", 0.38);
    mask.append("stop").attr("offset", "78%").attr("stop-color", "#07080a").attr("stop-opacity", 0);

    var bottomShade = defs.append("linearGradient").attr("id", "p-bottom-shade")
      .attr("x1", "0").attr("y1", "1").attr("x2", "0").attr("y2", "0");
    bottomShade.append("stop").attr("offset", "0%").attr("stop-color", "#07080a").attr("stop-opacity", 0.42);
    bottomShade.append("stop").attr("offset", "52%").attr("stop-color", "#07080a").attr("stop-opacity", 0.12);
    bottomShade.append("stop").attr("offset", "100%").attr("stop-color", "#07080a").attr("stop-opacity", 0);

    var root = svg.append("g").attr("opacity", 0);
    root.transition().duration(650).attr("opacity", 1);

    root.append("rect").attr("x", W * 0.34).attr("y", 0).attr("width", W * 0.66).attr("height", H)
      .attr("fill", "url(#p-portrait-glow)");

    // 1) 肖像：羽化边缘并用 screen 融入暗底，避免方图边界和黑底压住星轨。
    var img = root.append("image")
      .attr("x", px).attr("y", py).attr("width", ph).attr("height", ph)
      .attr("preserveAspectRatio", "xMidYMid slice")
      .attr("mask", "url(#p-portrait-mask)")
      .attr("opacity", 0.86)
      .style("mix-blend-mode", "screen")
      .attr("href", "images/" + encodeURIComponent(node.cn) + ".png");
    img.node().addEventListener("error", function () { img.remove(); });

    // 2) 同心星轨（以焦点为圆心的金色细圆）。
    var arcs = root.append("g");
    [0.24, 0.36, 0.5, 0.66, 0.84, 1.05, 1.3, 1.6].forEach(function (k, i) {
      arcs.append("circle").attr("cx", fx).attr("cy", fy).attr("r", H * k)
        .attr("fill", "none").attr("stroke", i % 3 === 0 ? GOLD_HI : GOLD)
        .attr("stroke-opacity", 0.06 + (i % 3 === 0 ? 0.16 : 0.08))
        .attr("stroke-width", i % 3 === 0 ? 1.1 : 0.7);
    });

    // 3) 底部放射线（自下方汇聚点向上扇形发散）。
    var cvx = W * 0.56, cvy = H * 1.02, rays = root.append("g");
    for (var a = 0; a < 22; a++) {
      var ang = -Math.PI / 2 + (a / 21 - 0.5) * Math.PI * 1.25;
      var len = H * (1.0 + rng() * 0.5);
      rays.append("line").attr("x1", cvx).attr("y1", cvy)
        .attr("x2", cvx + Math.cos(ang) * len).attr("y2", cvy + Math.sin(ang) * len)
        .attr("stroke", GOLD).attr("stroke-opacity", 0.05 + rng() * 0.08).attr("stroke-width", 0.6);
    }

    // 4) 金色星点（集中在右侧，部分贴着星轨分布）。
    var dots = root.append("g");
    for (var d = 0; d < 70; d++) {
      var onArc = rng() < 0.5;
      var dx, dy;
      if (onArc) {
        var rr = H * (0.24 + rng() * 1.2), th = rng() * Math.PI * 2;
        dx = fx + Math.cos(th) * rr; dy = fy + Math.sin(th) * rr;
      } else {
        dx = W * (0.4 + rng() * 0.6); dy = H * rng();
      }
      if (dx < W * 0.34) continue;             // 左侧文字区不放星点
      dots.append("circle").attr("cx", dx).attr("cy", dy)
        .attr("r", 0.5 + rng() * 1.6)
        .attr("fill", rng() < 0.15 ? "#fff" : GOLD_HI)
        .attr("fill-opacity", 0.22 + rng() * 0.55);
    }

    // 5) 柔和暗幕：保护左侧文字区，并淡化底部边缘。
    root.append("rect").attr("x", 0).attr("y", 0).attr("width", W).attr("height", H)
      .attr("fill", "url(#p-bg-mask)");
    root.append("rect").attr("x", 0).attr("y", 0).attr("width", W).attr("height", H)
      .attr("fill", "url(#p-bottom-shade)");
  }

  var Panel = {
    show: function (node, relations) {
      var color = window.Terrain.weightColor(node.weight);
      var p = el("panel");
      p.style.borderColor = color;
      p.style.boxShadow = "0 -8px 40px #000000cc, 0 0 24px " + color + "33";
      Panel._node = node;

      el("p-cn").textContent = node.cn;
      el("p-en").textContent = node.en || "";
      el("p-tag").textContent = STYLE_CN[node.gStyle] || CATEGORY_CN[node.gCat] || node.gCat;
      el("p-meta").innerHTML = metaHtml(node);

      var wiki = el("p-wiki");
      if (node.wiki) { wiki.href = node.wiki; wiki.style.display = ""; }
      else { wiki.style.display = "none"; }
      var urls = searchUrls(node);
      el("p-youtube").href = urls.youtube;
      el("p-bili").href = urls.bili;

      var cn = (window.KG_CN && window.KG_CN[node.id]) || {};

      var quoteEl = el("p-quote");
      if (node.quote) { quoteEl.textContent = "「" + node.quote + "」"; quoteEl.style.display = "block"; }
      else { quoteEl.style.display = "none"; }
      var quoteCnEl = el("p-quote-cn");
      if (cn.q) { quoteCnEl.textContent = "「" + cn.q + "」"; quoteCnEl.style.display = "block"; }
      else { quoteCnEl.style.display = "none"; }

      el("p-desc").textContent = node.d || "";
      var descCnEl = el("p-desc-cn");
      if (cn.d) { descCnEl.textContent = "中文：" + cn.d; descCnEl.style.display = "block"; }
      else { descCnEl.style.display = "none"; }

      var sections = tagsHtml(node.tags) +
        principlesHtml(node.principles) +
        claimsHtml(node.claims) +
        resourcesHtml(node.resources) +
        relationsHtml(relations);
      el("p-sections").innerHTML = sections;

      renderGraph(node, relations);

      Array.prototype.forEach.call(el("p-sections").querySelectorAll(".rchip[data-rel-id]"), function (chip) {
        chip.addEventListener("click", function (e) {
          e.stopPropagation();
          if (window.App && window.App.focusInvestor) window.App.focusInvestor(chip.getAttribute("data-rel-id"));
        });
      });

      el("panel").classList.add("show");
      el("panel").scrollTop = 0;
      // 内容布局完成后再绘制背景艺术层，确保读取到正确的面板高度。
      renderPanelArt(node);
      if (window.App && window.App.onPanel) window.App.onPanel(true);
    },

    hide: function () {
      el("panel").classList.remove("show");
      Panel._node = null;
      d3.select("#p-bg").selectAll("*").remove();
      if (window.App && window.App.onPanel) window.App.onPanel(false);
    }
  };

  // 面板尺寸随窗口变化时重绘背景艺术层（防抖）。
  var resizeTimer = null;
  window.addEventListener("resize", function () {
    if (!Panel._node) return;
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      if (Panel._node) renderPanelArt(Panel._node);
    }, 160);
  });

  var close = el("p-close");
  if (close) close.addEventListener("click", function (e) {
    e.stopPropagation();
    Panel.hide();
    if (window.Terrain) window.Terrain.reset();
  });

  window.Panel = Panel;
})();
