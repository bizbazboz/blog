---
layout: page
title: Admin Console
permalink: /admin/
description: Quick links to authoring tools and homelab shortcuts.
robots: noindex
frame: false
sitemap: false
---

<section class="terminal-grid admin-console">
  <header class="admin-console-header">
    <p class="prompt">&gt; sudo ./admin</p>
    <h1>{{ page.title }}</h1>
    <p class="admin-console-description">
      Launch internal tooling, convert assets, or hop over to the homelab control panel.
      Bookmark this page if you need the hidden shortcuts.
    </p>
  </header>

  <div class="admin-links">
    <article class="admin-card">
      <p class="admin-card-label">writer</p>
      <h2>Post Builder</h2>
      <p>Create new posts, banner images, and front matter from one interface.</p>
      <a class="btn" href="{{ '/admin/post-builder/' | relative_url }}">open builder</a>
    </article>

    <article class="admin-card">
      <p class="admin-card-label">utility</p>
      <h2>Image ⇢ Markdown</h2>
      <p>Convert local images to base64 Markdown snippets for quick embeds.</p>
      <a class="btn" href="{{ '/admin/image-to-base64/' | relative_url }}">launch tool</a>
    </article>

    <article class="admin-card">
      <p class="admin-card-label">markup</p>
      <h2>Codeblock Builder</h2>
      <p>Paste code, pick a language, and copy a ready-to-drop &#123;% highlight %&#125; snippet.</p>
      <a class="btn" href="{{ '/admin/codeblock-maker/' | relative_url }}">craft block</a>
    </article>

    <article class="admin-card">
      <p class="admin-card-label">ops</p>
      <h2>Homelab Panel</h2>
      <p>Jump to dashboards and consoles that keep the stack humming.</p>
      <a class="btn" href="{{ '/admin/panel/' | relative_url }}">view links</a>
    </article>
  </div>
</section>
