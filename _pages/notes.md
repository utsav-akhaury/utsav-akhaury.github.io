---
layout: page
title: Notes
permalink: /notes/
description: "Analogies between music, physics, tech, and AI, as swipeable slides. Notes by Utsav Akhaury, in search of a theory of everything."
hide_description: true
nav: true
nav_order: 5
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
    color: var(--global-text-color);
    text-decoration: none;
  }
  .note-card:hover {
    color: var(--global-theme-color);
    text-decoration: none;
  }
  .note-card figure {
    margin: 0 0 0.5rem;
  }
  .note-card img {
    aspect-ratio: 4 / 5;
    object-fit: contain;
  }
  .note-card-title {
    font-weight: 500;
    line-height: 1.3;
  }
  .note-card-date {
    font-size: 0.875rem;
    color: var(--global-text-color-light);
  }
</style>

{% assign notes = site.notes | sort: 'date' %}

<div class="notes-grid">
  {% for note in notes %}
    <a class="note-card" href="{{ note.url | relative_url }}">
      {% if note.slides.size > 0 %}
        {% assign cover = note.slides.first %}
        {% include figure.liquid path=cover.path alt=cover.alt sizes="(min-width: 768px) 30vw, 48vw" class="img-fluid rounded z-depth-1" %}
      {% endif %}
      <div class="note-card-title">{{ note.title }}</div>
      <div class="note-card-date">{{ note.date | date: '%b %Y' }}</div>
    </a>
  {% endfor %}
</div>
