---
layout: page
title: Homelab Panel
permalink: /admin/panel/
description: Quick jumps to internal dashboards and consoles.
robots: noindex
frame: false
sitemap: false
---

{% assign links = site.admin.homelab_links %}
<section class="terminal-grid admin-panel">
  <header>
    <p class="prompt">&gt; ssh homelab --dashboard</p>
    <h1>{{ page.title }}</h1>
    <p>Launch the tools that keep the racks alive. Links open in a new tab.</p>
  </header>

  {% if links and links.size > 0 %}
  <div class="homelab-grid">
    {% for link in links %}
    {% assign idx = forloop.index %}
    {% assign remote_url = link.remote_url | default: link.url %}
    {% assign local_url = link.local_url %}
    <article class="homelab-card">
      <p class="admin-card-label">{% if idx < 10 %}0{% endif %}{{ idx }}</p>
      <h2>{{ link.label }}</h2>
      <p>{{ link.description }}</p>
      <div class="homelab-actions">
        {% if remote_url %}
        <a class="btn" href="{{ remote_url }}" target="_blank" rel="noopener noreferrer">remote</a>
        {% endif %}
        {% if local_url %}
        <a class="btn secondary" href="{{ local_url }}" target="_blank" rel="noopener noreferrer">local</a>
        {% endif %}
      </div>
    </article>
    {% endfor %}
  </div>
  {% else %}
  <p class="alert">No homelab links configured. Update <code>_config.yml</code> under <code>admin.homelab_links</code>.</p>
  {% endif %}
</section>
