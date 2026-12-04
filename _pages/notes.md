---
layout: page
title: Notes
permalink: /notes/
description: "Music through the lens of physics, AI, and math — in search of a theory of everything."
nav: true
nav_order: 5
categories:
  - { key: signal-processing, label: Signal processing }
  - { key: astro, label: Astro }
  - { key: physics, label: Physics }
  - { key: ai, label: AI/ML }
  - { key: theory, label: Theory }
---

<style>
  .notes-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 20px;
  }
  @media (max-width: 576px) {
    .notes-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  .note-card {
    display: block;
    color: var(--global-text-color);
    text-decoration: none;
  }
  .note-card:hover {
    color: var(--global-theme-color);
    text-decoration: none;
  }
  .note-card figure {
    margin: 0;
  }
  .note-card img {
    aspect-ratio: 4 / 5;
    object-fit: contain;
  }
  .note-filters {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 1.25rem;
  }
  /* .note-filters and .note-card set display, which beats the browser's own [hidden] rule. */
  .note-filters[hidden] {
    display: none;
  }
  .note-card[hidden] {
    display: none;
  }
  .note-filter {
    padding: 3px 12px;
    border: 1px solid var(--global-divider-color);
    border-radius: 999px;
    background: var(--global-bg-color);
    color: var(--global-text-color);
    font-size: 0.85em;
    line-height: 1.5;
    cursor: pointer;
    transition: all 120ms ease;
  }
  .note-filter:not([aria-pressed="true"]):hover {
    border-color: var(--global-theme-color);
    color: var(--global-theme-color);
  }
  .note-filter[aria-pressed="true"] {
    background: var(--global-theme-color);
    border-color: var(--global-theme-color);
    color: var(--global-bg-color);
  }
  .note-filter-count {
    opacity: 0.6;
    margin-left: 2px;
  }
  .note-card-fallback {
    display: flex;
    align-items: center;
    justify-content: center;
    aspect-ratio: 4 / 5;
    padding: 1rem;
    text-align: center;
    border: 1px solid var(--global-divider-color);
    border-radius: 0.25rem;
  }
</style>

{% assign notes = site.notes | sort: 'order', 'last' %}

<div class="note-filters" hidden>
  <button type="button" class="note-filter" data-filter="all" aria-pressed="true">All <span class="note-filter-count">{{ notes.size }}</span></button>
  {% for c in page.categories %}
    {% assign n = site.notes | where: "category", c.key | size %}
    <button type="button" class="note-filter" data-filter="{{ c.key }}" aria-pressed="false">{{ c.label }} <span class="note-filter-count">{{ n }}</span></button>
  {% endfor %}
</div>

<div class="notes-grid">
  {% for note in notes %}
    <a class="note-card" data-category="{{ note.category | join: ' ' }}" href="{{ note.url | relative_url }}">
      {% if note.slides.size > 0 %}
        {% assign cover = note.slides.first %}
        {% include figure.liquid path=cover.path alt=cover.alt sizes="(min-width: 768px) 30vw, 48vw" class="img-fluid rounded z-depth-1" %}
      {% else %}
        <div class="note-card-fallback">{{ note.title }}</div>
      {% endif %}
    </a>
  {% endfor %}
</div>

<script>
  (function () {
    var bar = document.querySelector('.note-filters');
    if (!bar) return;
    var pills = Array.prototype.slice.call(bar.querySelectorAll('.note-filter'));
    var cards = document.querySelectorAll('.note-card');
    var keys = pills.map(function (p) { return p.dataset.filter; });

    function applyFilter(key) {
      if (keys.indexOf(key) === -1) key = 'all';
      cards.forEach(function (card) {
        card.hidden = key !== 'all' && card.dataset.category.split(' ').indexOf(key) === -1;
      });
      pills.forEach(function (p) {
        p.setAttribute('aria-pressed', String(p.dataset.filter === key));
      });
      history.replaceState(null, '', key === 'all' ? location.pathname : '#' + key);
    }

    pills.forEach(function (p) {
      p.addEventListener('click', function () { applyFilter(p.dataset.filter); });
    });
    window.addEventListener('hashchange', function () { applyFilter(location.hash.slice(1)); });
    applyFilter(location.hash.slice(1));
    bar.hidden = false;
  })();
</script>
