// Simple-only listing; visual styling remains in style.css.
(function () {
  "use strict";

  const data = window.GALLERY_DATA || { categories: [], apps: [] };
  const categories = [...(data.categories || [])].sort((a, b) => a.order - b.order);
  const byCategory = new Map(categories.map(category => [
    category.id,
    (data.apps || [])
      .filter(app => app.category === category.id)
      .sort((a, b) => a.order - b.order)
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
        link.href = app.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.setAttribute("aria-label", `${app.title}を新しいタブで開く`);

        const icon = document.createElement("span");
        icon.className = "simple-link-icon";
        icon.setAttribute("aria-hidden", "true");
        icon.textContent = app.icon;

        const title = document.createElement("span");
        title.className = "simple-link-title";
        title.textContent = app.title;

        const arrow = document.createElement("span");
        arrow.className = "simple-link-arrow";
        arrow.setAttribute("aria-hidden", "true");
        arrow.textContent = "↗";

        link.append(icon, title, arrow);
        links.append(link);
      });
      section.append(links);
      simpleLinkGroups.append(section);
    });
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
}());
