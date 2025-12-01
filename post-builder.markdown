---
layout: page
title: Post Builder
permalink: /post-builder/
description: Compose new Terminal Transmission posts and export ready-to-upload Markdown.
robots: noindex
---

<div class="terminal-grid builder" id="post-builder">
  <header class="builder-header">
    <p class="prompt">&gt; ./generate_post --interactive</p>
    <h1>{{ page.title }}</h1>
    <p>
      Fill in the fields, preview the generated Markdown, and download a `_posts/`-ready file with
      YAML front matter (keywords included).
    </p>
    <ul class="builder-steps">
      <li>1. Set metadata + keywords</li>
      <li>2. Write the body copy</li>
      <li>3. Export `.markdown`</li>
    </ul>
  </header>

  <div class="builder-grid">
    <section class="builder-panel">
      <form id="post-builder-form" class="builder-form" autocomplete="off">
        <div class="builder-field">
          <label for="pb-title">Title</label>
          <input id="pb-title" type="text" required placeholder="Midnight Packet Dive" />
          <small>Displayed in feeds and SEO cards.</small>
        </div>

        <div class="builder-field">
          <label for="pb-date">Date (UTC)</label>
          <input id="pb-date" type="datetime-local" required />
          <small>Used for filenames & front matter.</small>
        </div>

        <div class="builder-field">
          <label for="pb-categories-input">Categories</label>
          <div class="builder-token-input" data-field="categories">
            <div class="token-list" id="pb-categories-list"></div>
            <input id="pb-categories-input" type="text" placeholder="protocols" />
          </div>
          <small>Press Enter to add. Click × to remove.</small>
        </div>

        <div class="builder-field">
          <label for="pb-description">Description</label>
          <input id="pb-description" type="text" maxlength="160" placeholder="Short SEO summary" />
          <small>Used for meta description tags.</small>
        </div>

        <div class="builder-field">
          <label for="pb-keywords-input">Keywords</label>
          <div class="builder-token-input" data-field="keywords">
            <div class="token-list" id="pb-keywords-list"></div>
            <input id="pb-keywords-input" type="text" placeholder="tls" />
          </div>
          <small>Press Enter to add. Overrides default keywords.</small>
        </div>

        <div class="builder-field">
          <label for="pb-body">Body Markdown</label>
          <textarea id="pb-body" rows="10" placeholder="## Incident timeline&#92;n&#92;n- item 1"></textarea>
        </div>

        <div class="builder-field">
          <label for="pb-slug">Custom slug</label>
          <input id="pb-slug" type="text" placeholder="midnight-packet-dive" />
          <small>Optional. Auto-generated from title if blank.</small>
        </div>

        <div class="builder-actions">
          <button class="btn" type="button" id="pb-generate">Generate preview</button>
          <button class="btn secondary" type="button" id="pb-copy" disabled>Copy Markdown</button>
          <button class="btn secondary" type="button" id="pb-download" disabled>Download .markdown</button>
        </div>
      </form>
    </section>

    <section class="builder-panel builder-preview">
      <div class="builder-status" id="pb-status">Awaiting input…</div>
      <pre id="pb-output" aria-live="polite"># Fill in the form to preview the generated Markdown.</pre>
    </section>
  </div>
</div>

<script>
  (function () {
    const form = document.getElementById('post-builder-form');
    const titleInput = document.getElementById('pb-title');
    const dateInput = document.getElementById('pb-date');
    const categoriesInput = document.getElementById('pb-categories-input');
    const categoriesList = document.getElementById('pb-categories-list');
    const descriptionInput = document.getElementById('pb-description');
    const keywordsInput = document.getElementById('pb-keywords-input');
    const keywordsList = document.getElementById('pb-keywords-list');
    const bodyInput = document.getElementById('pb-body');
    const slugInput = document.getElementById('pb-slug');
    const output = document.getElementById('pb-output');
    const downloadBtn = document.getElementById('pb-download');
    const copyBtn = document.getElementById('pb-copy');
    const generateBtn = document.getElementById('pb-generate');
    const statusMsg = document.getElementById('pb-status');
    const cookieName = 'tt_post_draft';
    const cookieDays = 7;
    const maxCookieSize = 3800; // cookie storage limit guard
    let suppressDirty = false;

    const now = new Date();
    const pad = (value) => String(value).padStart(2, '0');
    const localISO = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
    dateInput.value = localISO;

    let latestContent = '';
    let latestFilename = 'new-post.markdown';
      let isDirty = false;
    const tokenState = {
      categories: [],
      keywords: [],
    };

    const slugify = (value) =>
      value
        .toLowerCase()
        .trim()
        .replace(/[^a-z0-9\s-]/g, '')
        .replace(/\s+/g, '-')
        .replace(/-+/g, '-');

    const formatDate = (value) => {
      const date = value ? new Date(value) : new Date();
      if (Number.isNaN(date.getTime())) return `${new Date().toISOString().split('.')[0]} +0000`;
      return `${date.toISOString().split('.')[0]} +0000`;
    };

    const setStatus = (message, tone = 'muted') => {
      statusMsg.textContent = message;
      statusMsg.dataset.tone = tone;
    };

    const setCookie = (name, value, days) => {
      const expires = new Date(Date.now() + days * 864e5).toUTCString();
      document.cookie = `${name}=${encodeURIComponent(value)}; expires=${expires}; path=/; SameSite=Lax`;
    };

    const getCookie = (name) => {
      const cookieString = `; ${document.cookie}`;
      const parts = cookieString.split(`; ${name}=`);
      if (parts.length === 2) {
        return decodeURIComponent(parts.pop().split(';').shift());
      }
      return null;
    };

    const collectDraftData = () => ({
      title: titleInput.value,
      date: dateInput.value,
      description: descriptionInput.value,
      body: bodyInput.value,
      slug: slugInput.value,
      categories: tokenState.categories,
      keywords: tokenState.keywords,
    });

    const saveDraft = () => {
      try {
        const payload = JSON.stringify(collectDraftData());
        if (payload.length > maxCookieSize) {
          setStatus('Draft too large to autosave. Download soon to avoid loss.', 'warn');
          return;
        }
        setCookie(cookieName, payload, cookieDays);
      } catch (error) {
        console.warn('Unable to save draft cookie', error);
      }
    };

    const markDirty = () => {
      if (suppressDirty) return;
      downloadBtn.disabled = true;
      copyBtn.disabled = true;
        isDirty = true;
      saveDraft();
      setStatus('Draft updated. Hit “Generate preview” to refresh export.', 'warn');
    };

    const renderTokens = (type) => {
      const container = type === 'categories' ? categoriesList : keywordsList;
      container.innerHTML = '';
      tokenState[type].forEach((token) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'token-chip';
        chip.dataset.type = type;
        chip.dataset.token = token;
        chip.innerHTML = `${token}<span aria-label="Remove">×</span>`;
        container.appendChild(chip);
      });
    };

    const addToken = (type, rawValue) => {
      if (!rawValue.trim()) return;
      const values = rawValue
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean)
        .map((item) => item.replace(/"/g, ''));
      if (!values.length) return;
      tokenState[type] = [...new Set([...tokenState[type], ...values])];
      renderTokens(type);
      markDirty();
    };

    const removeToken = (type, token) => {
      tokenState[type] = tokenState[type].filter((item) => item !== token);
      renderTokens(type);
      markDirty();
    };

    const buildMarkdown = () => {
      const title = titleInput.value.trim();
      const dateValue = formatDate(dateInput.value);
      const description = descriptionInput.value.trim();
      const categories = tokenState.categories;
      const keywords = tokenState.keywords;
      const body = bodyInput.value.trim() || 'Content goes here.';
      const slug = slugInput.value.trim() || slugify(title || 'untitled-transmission');

      const postDate = new Date(dateInput.value || Date.now());
      const yyyy = postDate.getUTCFullYear();
      const mm = pad(postDate.getUTCMonth() + 1);
      const dd = pad(postDate.getUTCDate());
      const safeSlug = slug || 'post';
      latestFilename = `${yyyy}-${mm}-${dd}-${safeSlug}.markdown`;

      let frontMatter = '---\n';
      frontMatter += 'layout: post\n';
      frontMatter += `title:  "${title || 'Untitled Transmission'}"\n`;
      frontMatter += `date:   ${dateValue}\n`;
      if (categories.length) {
        frontMatter += 'categories:\n';
        categories.forEach((cat) => {
          frontMatter += `  - ${cat}\n`;
        });
      } else {
        frontMatter += 'categories: []\n';
      }
      if (description) {
        frontMatter += `description: ${JSON.stringify(description)}\n`;
      }
      if (keywords && keywords.length) {
        frontMatter += 'keywords:\n';
        keywords.forEach((keyword) => {
          frontMatter += `  - ${keyword}\n`;
        });
      }
      frontMatter += '---\n';

      latestContent = `${frontMatter}\n${body}\n`;
      output.textContent = latestContent;
      downloadBtn.disabled = false;
      copyBtn.disabled = false;
        isDirty = false;
      saveDraft();
      setStatus(`Preview ready · ${latestFilename}`, 'ready');
    };

    generateBtn.addEventListener('click', (event) => {
      event.preventDefault();
      buildMarkdown();
    });

    const handleTokenInput = (type, event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        addToken(type, event.target.value);
        event.target.value = '';
      }
    };

    categoriesInput.addEventListener('keydown', (event) => handleTokenInput('categories', event));
    keywordsInput.addEventListener('keydown', (event) => handleTokenInput('keywords', event));

    [categoriesList, keywordsList].forEach((listEl) => {
      listEl.addEventListener('click', (event) => {
        const button = event.target.closest('button');
        if (!button) return;
        const { type, token } = button.dataset;
        removeToken(type, token);
      });
    });

    form.addEventListener('input', (event) => {
      const isTokenInput = event.target === categoriesInput || event.target === keywordsInput;
      if (!isTokenInput) {
        markDirty();
      }
    });

    copyBtn.addEventListener('click', async () => {
      if (!latestContent) return;
      try {
        await navigator.clipboard.writeText(latestContent);
        setStatus('Markdown copied to clipboard.', 'success');
      } catch (error) {
        setStatus('Clipboard is unavailable in this browser.', 'warn');
      }
    });

    downloadBtn.addEventListener('click', () => {
      if (!latestContent) return;
      const blob = new Blob([latestContent], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = latestFilename;
      document.body.appendChild(anchor);
      anchor.click();
      document.body.removeChild(anchor);
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setStatus(`Downloaded ${latestFilename}`, 'success');
    });

    const restoreDraft = () => {
      const raw = getCookie(cookieName);
      if (!raw) return;
      try {
        const data = JSON.parse(raw);
        suppressDirty = true;
        titleInput.value = data.title || '';
        dateInput.value = data.date || localISO;
        descriptionInput.value = data.description || '';
        bodyInput.value = data.body || '';
        slugInput.value = data.slug || '';
        tokenState.categories = Array.isArray(data.categories) ? data.categories : [];
        tokenState.keywords = Array.isArray(data.keywords) ? data.keywords : [];
        renderTokens('categories');
        renderTokens('keywords');
        suppressDirty = false;
        downloadBtn.disabled = true;
        copyBtn.disabled = true;
        setStatus('Draft restored from cookies. Generate preview to continue.', 'ready');
      } catch (error) {
        console.warn('Unable to parse draft cookie', error);
      }
    };

    restoreDraft();

      window.addEventListener('beforeunload', (event) => {
        if (!isDirty) return;
        event.preventDefault();
        event.returnValue = '';
      });

  })();
</script>
