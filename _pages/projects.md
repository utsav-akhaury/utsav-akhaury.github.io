---
layout: page
title: Projects
permalink: /projects/
description: Research, open-source, and engineering projects spanning my PhD, internships, and side projects.
nav: true
nav_order: 3
horizontal: false
display_categories:
  - PhD
  - Research internships
  - Open source
  - Side projects
---

<style>
  .project-category-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 1.25rem;
  }
  .project-category-pills[hidden],
  .project-category-card[hidden] {
    display: none;
  }
  .project-category-pill {
    padding: 3px 12px;
    border: 1px solid var(--global-divider-color);
    border-radius: 999px;
    background: var(--global-bg-color);
    color: var(--global-text-color);
    font-size: 0.85em;
    line-height: 1.5;
    cursor: pointer;
    text-decoration: none;
    transition: all 120ms ease;
  }
  .project-category-pill:not([aria-pressed="true"]):hover,
  .project-category-pill:not([aria-pressed="true"]):focus-visible {
    border-color: var(--global-theme-color);
    color: var(--global-theme-color);
    text-decoration: none;
  }
  .project-category-pill[aria-pressed="true"] {
    background: var(--global-theme-color);
    border-color: var(--global-theme-color);
    color: var(--global-bg-color);
  }
  .project-category-count {
    opacity: 0.6;
    margin-left: 2px;
  }
  /* Same 16:9 frame on every card. Figures keep their full content (contain);
     a project can set img_fit / img_bg in its front matter. */
  .projects .card-img-top {
    aspect-ratio: 16 / 9;
    object-fit: var(--thumb-fit, contain);
    background: var(--thumb-bg, #fff);
  }
  .projects .card .card-title {
    margin-top: 0;
    margin-bottom: 0.5rem;
    font-size: 1.3rem;
    line-height: 1.3;
  }
  .projects .card .card-text {
    padding: 0.4rem 0;
  }
</style>

<!-- pages/projects.md -->
<div class="projects">
{% if site.enable_project_categories and page.display_categories %}
  <nav class="project-category-pills" aria-label="Filter projects by category" hidden>
  {% for category in page.display_categories %}
    {% assign category_slug = category | slugify %}
    {% assign category_count = site.projects | where: "category", category | size %}
    <button type="button" class="project-category-pill" data-filter="{{ category_slug }}" aria-pressed="false">
      {{ category }} <span class="project-category-count">{{ category_count }}</span>
    </button>
  {% endfor %}
  </nav>
{% endif %}
{% assign sorted_projects = site.projects | sort: "importance" %}
<div class="row row-cols-1 row-cols-md-3">
{% for project in sorted_projects %}
    {% include projects.liquid %}
{% endfor %}
</div>
</div>

<script>
  (function () {
    var bar = document.querySelector(".project-category-pills");
    if (!bar) return;
    var pills = Array.prototype.slice.call(bar.querySelectorAll(".project-category-pill"));
    var cards = document.querySelectorAll(".project-category-card");
    var state = "all";

    function applyFilters() {
      cards.forEach(function (card) {
        card.hidden = state !== "all" && card.dataset.projectCategory !== state;
      });
      pills.forEach(function (pill) {
        pill.setAttribute("aria-pressed", String(state === pill.dataset.filter));
      });
      history.replaceState(null, "", state === "all" ? location.pathname + location.search : "#" + state);
    }

    function readHash() {
      var key = location.hash.slice(1);
      state = pills.some(function (pill) {
        return pill.dataset.filter === key;
      })
        ? key
        : "all";
      applyFilters();
    }

    pills.forEach(function (pill) {
      pill.addEventListener("click", function () {
        state = state === pill.dataset.filter ? "all" : pill.dataset.filter;
        applyFilters();
      });
    });
    window.addEventListener("hashchange", readHash);
    readHash();
    bar.hidden = false;
  })();
</script>
