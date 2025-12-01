---
layout: page
title: Post Builder
permalink: /post-builder/
description: Compose new Terminal Transmission posts and export ready-to-upload Markdown.
robots: noindex
frame: false
---

<link rel="stylesheet" href="https://unpkg.com/easymde/dist/easymde.min.css" />

<div class="terminal-grid builder" id="post-builder">
  <header class="builder-header">
    <p class="prompt">&gt; ./generate-post --interactive</p>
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
          <label for="pb-author">Author</label>
          <input id="pb-author" type="text" value="{{ site.author.name | escape }}" />
          <small>Shown in the post meta line.</small>
        </div>

        <div class="builder-field">
          <label for="pb-date">Date (UTC)</label>
          <input id="pb-date" type="datetime-local" required />
          <small>Used for filenames & front matter.</small>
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
          <small>Press Enter to add. Overrides default site keywords.</small>
        </div>

        <div class="builder-field">
          <label for="pb-banner">Banner image</label>
          <input id="pb-banner" type="file" accept="image/*" required />
          <small>Image stays local (base64). Nothing uploads.</small>
          <div class="builder-banner-preview" id="pb-banner-preview">
            <span class="banner-empty">No image selected.</span>
          </div>
          <div class="builder-banner-actions">
            <button class="btn secondary" type="button" id="pb-banner-clear" disabled>Remove image</button>
          </div>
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
          <button class="btn secondary" type="button" id="pb-clear-cache">Clear draft cache</button>
        </div>
      </form>
    </section>

    <section class="builder-panel builder-preview">
      <div class="builder-status" id="pb-status">Awaiting input…</div>
      <pre id="pb-output" aria-live="polite"># Fill in the form to preview the generated Markdown.</pre>
    </section>
  </div>
</div>

<script src="https://unpkg.com/easymde/dist/easymde.min.js"></script>
<script>
  (function () {
    const form = document.getElementById('post-builder-form');
    const titleInput = document.getElementById('pb-title');
    const authorInput = document.getElementById('pb-author');
    const dateInput = document.getElementById('pb-date');
    const descriptionInput = document.getElementById('pb-description');
    const keywordsInput = document.getElementById('pb-keywords-input');
    const keywordsList = document.getElementById('pb-keywords-list');
    const bannerInput = document.getElementById('pb-banner');
    const bannerPreview = document.getElementById('pb-banner-preview');
    const bannerClearBtn = document.getElementById('pb-banner-clear');
    const bodyInput = document.getElementById('pb-body');
    const slugInput = document.getElementById('pb-slug');
    const output = document.getElementById('pb-output');
    const downloadBtn = document.getElementById('pb-download');
    const copyBtn = document.getElementById('pb-copy');
    const generateBtn = document.getElementById('pb-generate');
    const clearCacheBtn = document.getElementById('pb-clear-cache');
    const statusMsg = document.getElementById('pb-status');
    const cookieName = 'tt_post_draft';
    const cookieDays = 7;
    const maxCookieSize = 3800; // cookie storage limit guard
    const bannerStorageKey = 'tt_post_banner_data';
    const maxBannerBytes = 5 * 1024 * 1024; // 5 MB client-side guard
    let suppressDirty = false;
    const defaultPreviewMessage = '# Fill in the form to preview the generated Markdown.';
    const defaultAuthor = '{{ site.author.name | escape_javascript }}';

    const now = new Date();
    const pad = (value) => String(value).padStart(2, '0');
    const localISO = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
    dateInput.value = localISO;

    let latestContent = '';
    let latestFilename = 'new-post.markdown';
    let isDirty = false;
    let keywordState = [];
    let bannerPayload = null;

    const easyMDE = window.EasyMDE
      ? new EasyMDE({
          element: bodyInput,
          spellChecker: false,
          minHeight: '260px',
          status: false,
          autofocus: false,
          placeholder: '## Incident timeline\n\n- item 1',
        })
      : null;

    const getBodyValue = () => (easyMDE ? easyMDE.value() : bodyInput.value);
    const setBodyValue = (value) => {
      if (easyMDE) {
        easyMDE.value(value || '');
      } else {
        bodyInput.value = value || '';
      }
    };

    const chunkString = (value, size = 76) => {
      if (!value) return [];
      const regex = new RegExp(`.{1,${size}}`, 'g');
      return value.match(regex) || [];
    };

    const formatBytes = (bytes) => {
      if (!Number.isFinite(bytes)) return '';
      if (bytes < 1024) return `${bytes} B`;
      if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
      return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
    };

    const renderBannerPreview = () => {
      if (bannerPayload?.dataUrl) {
        const meta = bannerPayload.meta || {};
        bannerPreview.innerHTML = `
          <div class="banner-preview-content">
            <img src="${bannerPayload.dataUrl}" alt="Banner preview" />
            <div class="banner-meta">${meta.name || 'banner-preview'}
              ${meta.size ? ' • ' + formatBytes(meta.size) : ''}
            </div>
          </div>
        `;
        bannerClearBtn.disabled = false;
      } else {
        bannerPreview.innerHTML = '<span class="banner-empty">No image selected.</span>';
        bannerClearBtn.disabled = true;
      }
    };

    const saveBannerToStorage = () => {
      try {
        if (!window.localStorage) return;
        if (bannerPayload?.dataUrl) {
          window.localStorage.setItem(bannerStorageKey, JSON.stringify(bannerPayload));
        } else {
          window.localStorage.removeItem(bannerStorageKey);
        }
      } catch (error) {
        console.warn('Unable to persist banner locally', error);
      }
    };

    const loadBannerFromStorage = () => {
      try {
        if (!window.localStorage) return null;
        const raw = window.localStorage.getItem(bannerStorageKey);
        if (!raw) return null;
        return JSON.parse(raw);
      } catch (error) {
        console.warn('Unable to read banner from storage', error);
        return null;
      }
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

    const deleteCookie = (name) => {
      document.cookie = `${name}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/; SameSite=Lax`;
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
      author: authorInput.value,
      date: dateInput.value,
      description: descriptionInput.value,
      body: getBodyValue(),
      slug: slugInput.value,
      keywords: keywordState,
      banner: Boolean(bannerPayload?.dataUrl),
    });

    const saveDraft = () => {
      try {
        const payload = JSON.stringify(collectDraftData());
        if (payload.length > maxCookieSize) {
          setStatus('Draft too large to autosave. Download soon to avoid loss.', 'warn');
          return;
        }
        setCookie(cookieName, payload, cookieDays);
        saveBannerToStorage();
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

    const clearDraftCaches = () => {
      suppressDirty = true;
      deleteCookie(cookieName);
      try {
        if (window.localStorage) {
          window.localStorage.removeItem(bannerStorageKey);
        }
      } catch (error) {
        console.warn('Unable to clear banner cache', error);
      }
      bannerPayload = null;
      bannerInput.value = '';
      renderBannerPreview();
      form.reset();
      dateInput.value = localISO;
      authorInput.value = defaultAuthor;
      setBodyValue('');
      slugInput.value = '';
      keywordState = [];
      renderKeywords();
      latestContent = '';
      output.textContent = defaultPreviewMessage;
      downloadBtn.disabled = true;
      copyBtn.disabled = true;
      isDirty = false;
      suppressDirty = false;
      setStatus('Draft cache cleared. Start fresh.', 'success');
    };

    const renderKeywords = () => {
      keywordsList.innerHTML = '';
      keywordState.forEach((token) => {
        const chip = document.createElement('button');
        chip.type = 'button';
        chip.className = 'token-chip';
        chip.dataset.token = token;
        chip.innerHTML = `${token}<span aria-label="Remove">×</span>`;
        keywordsList.appendChild(chip);
      });
    };

    const addKeyword = (rawValue) => {
      if (!rawValue.trim()) return;
      const values = rawValue
        .split(',')
        .map((item) => item.trim())
        .filter(Boolean)
        .map((item) => item.replace(/"/g, ''));
      if (!values.length) return;
      keywordState = [...new Set([...keywordState, ...values])];
      renderKeywords();
      markDirty();
    };

    const removeKeyword = (token) => {
      keywordState = keywordState.filter((item) => item !== token);
      renderKeywords();
      markDirty();
    };

    const buildMarkdown = () => {
      const title = titleInput.value.trim();
      const author = authorInput.value.trim() || defaultAuthor;
      const dateValue = formatDate(dateInput.value);
      const description = descriptionInput.value.trim();
      const keywords = keywordState;
      const body = getBodyValue().trim() || 'Content goes here.';
      const slug = slugInput.value.trim() || slugify(title || 'untitled-transmission');

      if (!bannerPayload?.dataUrl) {
        setStatus('Banner image required. Upload one before generating the preview.', 'warn');
        downloadBtn.disabled = true;
        copyBtn.disabled = true;
        bannerInput.focus();
        return;
      }

      const postDate = new Date(dateInput.value || Date.now());
      const yyyy = postDate.getUTCFullYear();
      const mm = pad(postDate.getUTCMonth() + 1);
      const dd = pad(postDate.getUTCDate());
      const safeSlug = slug || 'post';
      latestFilename = `${yyyy}-${mm}-${dd}-${safeSlug}.markdown`;

      let frontMatter = '---\n';
      frontMatter += 'layout: post\n';
      frontMatter += `title:  "${title || 'Untitled Transmission'}"\n`;
      frontMatter += `author: ${JSON.stringify(author)}\n`;
      frontMatter += `date:   ${dateValue}\n`;
      if (description) {
        frontMatter += `description: ${JSON.stringify(description)}\n`;
      }
      if (keywords && keywords.length) {
        frontMatter += 'keywords:\n';
        keywords.forEach((keyword) => {
          frontMatter += `  - ${keyword}\n`;
        });
      }
      if (bannerPayload?.dataUrl) {
        frontMatter += 'banner_image: |\n';
        chunkString(bannerPayload.dataUrl).forEach((segment) => {
          frontMatter += `  ${segment}\n`;
        });
        if (bannerPayload.meta?.name) {
          frontMatter += `banner_image_name: ${JSON.stringify(bannerPayload.meta.name)}\n`;
        }
        if (bannerPayload.meta?.type) {
          frontMatter += `banner_image_type: ${JSON.stringify(bannerPayload.meta.type)}\n`;
        }
      }
      frontMatter += '---\n';

      latestContent = `${frontMatter}\n${body}\n`;
      output.textContent = latestContent;
      downloadBtn.disabled = false;
      copyBtn.disabled = false;
      setStatus(`Preview ready · ${latestFilename}`, 'ready');

      isDirty = false;
      saveDraft();
    };

    generateBtn.addEventListener('click', (event) => {
      event.preventDefault();
      buildMarkdown();
    });

    const handleKeywordInput = (event) => {
      if (event.key === 'Enter') {
        event.preventDefault();
        addKeyword(event.target.value);
        event.target.value = '';
      }
    };

    keywordsInput.addEventListener('keydown', handleKeywordInput);

    if (easyMDE) {
      easyMDE.codemirror.on('change', () => {
        if (suppressDirty) return;
        markDirty();
      });
    }

    keywordsList.addEventListener('click', (event) => {
      const button = event.target.closest('button');
      if (!button) return;
      const { token } = button.dataset;
      removeKeyword(token);
    });

    form.addEventListener('input', (event) => {
      const isTokenInput = event.target === keywordsInput;
      const isBannerField = event.target === bannerInput;
      if (!isTokenInput && !isBannerField) {
        markDirty();
      }
    });

    const handleBannerFile = (file) => {
      if (!file) return;
      if (file.size > maxBannerBytes) {
        setStatus('Banner limited to 5MB. Choose a smaller image.', 'warn');
        bannerInput.value = '';
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        bannerPayload = {
          dataUrl: reader.result,
          meta: {
            name: file.name,
            size: file.size,
            type: file.type,
          },
        };
        renderBannerPreview();
        saveBannerToStorage();
        markDirty();
      };
      reader.readAsDataURL(file);
    };

    bannerInput.addEventListener('change', (event) => {
      const file = event.target.files && event.target.files[0];
      if (!file) return;
      handleBannerFile(file);
    });

    bannerClearBtn.addEventListener('click', () => {
      bannerPayload = null;
      bannerInput.value = '';
      renderBannerPreview();
      saveBannerToStorage();
      markDirty();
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
      if (!latestContent) {
        setStatus('Generate a preview before downloading.', 'warn');
        return;
      }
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

    clearCacheBtn.addEventListener('click', () => {
      clearDraftCaches();
    });

    const restoreDraft = () => {
      const raw = getCookie(cookieName);
      if (!raw) return;
      try {
        const data = JSON.parse(raw);
        suppressDirty = true;
        titleInput.value = data.title || '';
        dateInput.value = data.date || localISO;
        authorInput.value = data.author || defaultAuthor;
        descriptionInput.value = data.description || '';
        setBodyValue(data.body || '');
        slugInput.value = data.slug || '';
        keywordState = Array.isArray(data.keywords) ? data.keywords : [];
        renderKeywords();
        suppressDirty = false;
        downloadBtn.disabled = true;
        copyBtn.disabled = true;
        if (data.banner && !bannerPayload) {
          setStatus('Draft restored but banner missing. Reattach image before export.', 'warn');
        } else {
          setStatus('Draft restored from cookies. Generate preview to continue.', 'ready');
        }
      } catch (error) {
        console.warn('Unable to parse draft cookie', error);
      }
    };

    bannerPayload = loadBannerFromStorage();
    renderBannerPreview();
    restoreDraft();

    window.addEventListener('beforeunload', (event) => {
      if (!isDirty) return;
      event.preventDefault();
      event.returnValue = '';
    });

  })();
</script>
