---
layout: page
title: Notes
permalink: /notes/
description: "Analogies between music, math, physics, and AI — in search of a theory of everything."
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

<div class="notes-grid">
  {% for note in notes %}
    <a class="note-card" href="{{ note.url | relative_url }}">
      {% if note.slides.size > 0 %}
        {% assign cover = note.slides.first %}
        {% include figure.liquid path=cover.path alt=cover.alt sizes="(min-width: 768px) 30vw, 48vw" class="img-fluid rounded z-depth-1" %}
      {% else %}
        <div class="note-card-fallback">{{ note.title }}</div>
      {% endif %}
    </a>
  {% endfor %}
</div>
