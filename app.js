// Simple-only listing; visual styling remains in style.css.
// GitHub catalog is optional: links always work even if collection fails.
(function () {
  "use strict";

  const data = window.GALLERY_DATA || { categories: [], apps: [] };
  const categories = [...(data.categories || [])].sort((a, b) => a.order - b.order);
  const byCategory = new Map(categories.map(category => [
    category.id,
    (data.apps || []).filter(app => app.category === category.id).sort((a, b) => a.order - b.order)
  ]));
  const simpleLinkGroups = document.getElementById("simple-link-groups");

  function buildSimpleGallery() {
    if (!simpleLinkGroups) return;
    simpleLinkGroups.replaceChildren();
    categories.forEach(category => {
      const section = document.createElement("section");
      section.className = "simple-section";
      const heading = document.createElement("h2");
      heading.className = "simple-section-title";
      heading.textContent = `ー${category.label}ー`;
      section.append(heading);

      const links = document.createElement("div");
      links.className = "simple-links";
      const apps = byCategory.get(category.id) || [];
      apps.forEach(app => {
        const link = document.createElement("a");
        link.className = "simple-app-link";
        if (app.id === "forest-school-express") link.classList.add("simple-app-featured");
        link.href = app.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.setAttribute("aria-label", `${app.title}を新しいタブで開く`);

        const icon = document.createElement("span");
        icon.className = "simple-link-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = app.icon;

        const detail = document.createElement("span");
        detail.className = "simple-link-detail";
        const title = document.createElement("span");
        title.className = "simple-link-title";
        title.textContent = app.title;
        detail.append(title);
        // Only display the detailed description for the featured application.
        if (app.id === "forest-school-express") {
          const description = document.createElement("span");
          description.className = "simple-link-description";
          description.textContent = app.description;
          detail.append(description);
        }
        const metadata = document.createElement("span");
        metadata.className = "simple-link-metadata";
        metadata.dataset.repo = app.repo || "";
        metadata.hidden = true;
        detail.append(metadata);
        const studyStats = document.createElement("span");
        studyStats.className = "simple-link-study-stats";
        studyStats.dataset.repo = app.repo || "";
        studyStats.hidden = true;
        detail.append(studyStats);

        const arrow = document.createElement("span");
        arrow.className = "simple-link-arrow";
        arrow.setAttribute("aria-hidden", "true");
        arrow.textContent = "↗";
        link.append(icon, detail, arrow);
        links.append(link);
      });
      section.append(links);
      simpleLinkGroups.append(section);
    });
  }

  function formatJapanDate(value) {
    if (!value) return null;
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return null;
    return new Intl.DateTimeFormat("ja-JP", {
      timeZone: "Asia/Tokyo", year: "numeric", month: "2-digit", day: "2-digit"
    }).format(date);
  }

  function applyCatalog(catalog) {
    if (!catalog || !Array.isArray(catalog.apps)) throw new Error("Invalid catalog format");
    const apps = new Map(catalog.apps.map(item => [item.repo, item]));
    document.querySelectorAll(".simple-link-metadata[data-repo]").forEach(metadata => {
      const item = apps.get(metadata.dataset.repo);
      if (!item) return;
      const codeDate = formatJapanDate(item.codeUpdatedAt);
      const dataDate = formatJapanDate(item.dataUpdatedAt);
      const labels = [];
      if (codeDate) labels.push(`コード更新 ${codeDate}`);
      if (dataDate) labels.push(`データ変更 ${dataDate}`);
      if (!labels.length) {
        metadata.textContent = "更新情報：取得できません";
        metadata.classList.add("simple-link-metadata-warning");
      } else {
        if (item.status !== "ok") labels.push("一部未取得");
        metadata.textContent = labels.join(" · ");
      }
      metadata.hidden = false;
    });
    document.querySelectorAll(".simple-link-study-stats[data-repo]").forEach(stats => {
      const item = apps.get(stats.dataset.repo);
      if (!item || !Number.isSafeInteger(item.questionCount) || item.questionCount < 1) return;
      const count = new Intl.NumberFormat("ja-JP").format(item.questionCount);
      stats.textContent = `${count}問収録${item.coverage ? " · " + item.coverage : ""}`;
      stats.hidden = false;
    });
    const collected = formatJapanDate(catalog.collectedAt);
    const footnote = document.getElementById("catalog-last-checked");
    if (footnote && collected) {
      footnote.textContent = `GitHub更新情報の取得日：${collected}（JST） · 表示日はコミット日であり、教材内容の鮮度や公開日とは異なります。`;
      footnote.hidden = false;
    }
  }

  if (!categories.length || !(data.apps || []).length) {
    if (simpleLinkGroups) {
      const message = document.createElement("p");
      message.textContent = "表示できるアプリが apps.js に登録されていません。";
      simpleLinkGroups.replaceChildren(message);
    }
    return;
  }

  buildSimpleGallery();
  // GitHub Actions-generated commits made with GITHUB_TOKEN may not trigger
  // a GitHub Pages rebuild. Read the raw repository catalog first, then fall
  // back to the Pages-served copy when cross-origin fetch is unavailable.
  const rawCatalog = "https://raw.githubusercontent.com/eikoeigoenglish-star/rin-webapp-gallery/main/data/catalog.json";
  function loadCatalog(url) {
    return fetch(url, { cache: "no-store" }).then(response => {
      if (!response.ok) throw new Error(`Catalog HTTP ${response.status}`);
      return response.json();
    });
  }
  loadCatalog(rawCatalog)
    .catch(() => loadCatalog("./data/catalog.json"))
    .then(applyCatalog)
    .catch(() => {
      const footnote = document.getElementById("catalog-last-checked");
      if (footnote) {
        footnote.textContent = "GitHub更新情報は現在取得できません。各アプリへのリンクは利用できます。";
        footnote.hidden = false;
      }
    });
}());
