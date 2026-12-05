---
layout: page
title: Notes
permalink: /notes/
description: "Music through the lens of physics, math, and AI — in search of a theory of everything."
nav: true
nav_order: 5
music_filters:
  - { key: production, label: Production }
  - { key: theory, label: Theory }
lenses:
  - { key: signal-processing, label: Signal processing }
  - { key: astro, label: Astro }
  - { key: physics, label: Physics }
  - { key: math, label: Math }
  - { key: ai, label: AI/ML }
og_image: https://utsav-akhaury.github.io/assets/img/og/notes.jpg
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
    display: block;
    margin-bottom: 1.25rem;
  }
  /* Two rows: a label column, then pills that wrap under the first pill, not under the label. */
  .note-filter-row {
    display: grid;
    grid-template-columns: 3.5em 1fr;
    align-items: start;
    gap: 8px;
    margin-bottom: 8px;
  }
  .note-filter-label {
    padding-top: 4px;
    font-size: 0.85em;
    color: var(--global-text-color-light);
  }
  .note-filter-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .note-empty {
    display: block;
    color: var(--global-text-color-light);
  }
  /* These set display, which beats the browser's own [hidden] rule. */
  .note-filters[hidden] {
    display: none;
  }
  .note-card[hidden] {
    display: none;
  }
  .note-empty[hidden] {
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
  .note-card {
    position: relative;
  }
  /* Labels sit on the cover's bottom edge and fade in on hover (devices with a mouse only). */
  .note-card-tags {
    position: absolute;
    left: 8px;
    bottom: 8px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    pointer-events: none;
    opacity: 0;
    transition: opacity 150ms ease;
  }
  .note-card-tag {
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(0, 0, 0, 0.7);
    color: #fff;
    font-size: 0.75em;
    line-height: 1.5;
  }
  @media (hover: hover) {
    .note-card {
      transition: transform 150ms ease;
    }
    .note-card:hover,
    .note-card:focus-visible {
      transform: translateY(-4px);
    }
    .note-card:hover .note-card-tags,
    .note-card:focus-visible .note-card-tags {
      opacity: 1;
    }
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
  <div class="note-filter-row">
    <span class="note-filter-label" id="note-filter-music">Music</span>
    <div class="note-filter-pills" role="group" aria-labelledby="note-filter-music">
      {% for f in page.music_filters %}
        {% assign n = site.notes | where: "music", f.key | size %}
        <button type="button" class="note-filter" data-group="music" data-filter="{{ f.key }}" aria-pressed="false">{{ f.label }} <span class="note-filter-count">{{ n }}</span></button>
      {% endfor %}
    </div>
  </div>
  <div class="note-filter-row">
    <span class="note-filter-label" id="note-filter-lens">Lens</span>
    <div class="note-filter-pills" role="group" aria-labelledby="note-filter-lens">
      {% for f in page.lenses %}
        {% assign n = site.notes | where: "category", f.key | size %}
        <button type="button" class="note-filter" data-group="lens" data-filter="{{ f.key }}" aria-pressed="false">{{ f.label }} <span class="note-filter-count">{{ n }}</span></button>
      {% endfor %}
    </div>
  </div>
</div>

<div class="notes-grid">
  {% for note in notes %}
    <a class="note-card" data-music="{{ note.music }}" data-category="{{ note.category | join: ' ' }}" href="{{ note.url | relative_url }}">
      {% if note.slides.size > 0 %}
        {% assign cover = note.slides.first %}
        {% include figure.liquid path=cover.path alt=cover.alt sizes="(min-width: 768px) 30vw, 48vw" class="img-fluid rounded z-depth-1" %}
      {% else %}
        <div class="note-card-fallback">{{ note.title }}</div>
      {% endif %}
      {% assign note_lenses = note.category | join: ' ' | split: ' ' %}
      <span class="note-card-tags" aria-hidden="true">
        {%- for f in page.music_filters -%}
          {%- if note.music == f.key -%}<span class="note-card-tag">{{ f.label }}</span>{%- endif -%}
        {%- endfor -%}
        {%- for f in page.lenses -%}
          {%- if note_lenses contains f.key -%}<span class="note-card-tag">{{ f.label }}</span>{%- endif -%}
        {%- endfor -%}
      </span>
    </a>
  {% endfor %}
</div>

<p class="note-empty" hidden>No notes match both. Try another pill.</p>

<script>
  (function () {
    var bar = document.querySelector('.note-filters');
    if (!bar) return;
    var pills = Array.prototype.slice.call(bar.querySelectorAll('.note-filter'));
    var cards = document.querySelectorAll('.note-card');
    var empty = document.querySelector('.note-empty');
    var state = { music: 'all', lens: 'all' };

    function groupOf(key) {
      for (var i = 0; i < pills.length; i++) {
        if (pills[i].dataset.filter === key) return pills[i].dataset.group;
      }
      return null;
    }

    function applyFilters() {
      var shown = 0;
      cards.forEach(function (card) {
        var musicOk = state.music === 'all' || card.dataset.music === state.music;
        var lensOk = state.lens === 'all' || card.dataset.category.split(' ').indexOf(state.lens) !== -1;
        card.hidden = !(musicOk && lensOk);
        if (!card.hidden) shown++;
      });
      pills.forEach(function (p) {
        p.setAttribute('aria-pressed', String(state[p.dataset.group] === p.dataset.filter));
      });
      if (empty) empty.hidden = shown !== 0;
      var keys = [state.music, state.lens].filter(function (k) { return k !== 'all'; });
      history.replaceState(null, '', keys.length ? '#' + keys.join('+') : location.pathname + location.search);
    }

    function readHash() {
      state = { music: 'all', lens: 'all' };
      location.hash.slice(1).split('+').forEach(function (key) {
        var group = groupOf(key);
        if (group) state[group] = key;
      });
      applyFilters();
    }

    pills.forEach(function (p) {
      p.addEventListener('click', function () {
        // Tapping the selected pill again clears that row.
        var group = p.dataset.group;
        state[group] = state[group] === p.dataset.filter ? 'all' : p.dataset.filter;
        applyFilters();
      });
    });
    window.addEventListener('hashchange', readHash);
    readHash();
    bar.hidden = false;
  })();
</script>
