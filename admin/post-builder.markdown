---
layout: page
title: Post Builder
permalink: /admin/post-builder/
description: Compose new Terminal Transmission posts and export ready-to-upload Markdown.
robots: noindex
frame: false
sitemap: false
---

<link rel="stylesheet" href="https://unpkg.com/easymde/dist/easymde.min.css" />

<div class="terminal-grid builder" id="post-builder">
  <header class="builder-header">
    <p class="prompt">&gt; ./generate-post --interactive</p>
    <h1>{{ page.title }}</h1>
    <button class="btn danger builder-clear-control" type="button" id="pb-clear-cache">Clear draft cache</button>
    <p>
      Fill in the fields, preview the generated Markdown, and download a `_posts/` -ready file with
      YAML front matter (keywords included).
    </p>
    <ul class="builder-steps">
      <li data-step-index="0">1. Set metadata + keywords</li>
      <li data-step-index="1">2. Assets + body</li>
      <li data-step-index="2">3. Review & export</li>
    </ul>
  </header>

  <div class="builder-grid">
    <section class="builder-panel">
      <form id="post-builder-form" class="builder-form" autocomplete="off">
        <div class="builder-steps-flow">
          <div class="builder-step builder-step--active" data-step="1">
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
              <label for="pb-slug">Custom slug</label>
              <input id="pb-slug" type="text" placeholder="midnight-packet-dive" />
              <small>Optional. Auto-generated from title if blank.</small>
            </div>

            <div class="builder-field">
              <label for="pb-keywords-input">Keywords</label>
              <div class="builder-token-input" data-field="keywords">
                <div class="token-list" id="pb-keywords-list"></div>
                <input id="pb-keywords-input" type="text" />
              </div>
              <small>Press Enter to add. Overrides default site keywords.</small>
              <div class="keyword-suggestions" id="pb-keyword-suggestions" aria-live="polite"></div>
            </div>
          </div>

          <div class="builder-step" data-step="2">
            <div class="builder-field">
              <label for="pb-banner">Banner image</label>
              <div class="file-drop" id="pb-banner-drop" data-state="empty">
                <div class="file-drop-message">
                  <strong>Drop banner</strong>
                  <span>PNG, JPG, or WEBP up to 5&nbsp;MB</span>
                  <small>or click to browse</small>
                </div>
                <input id="pb-banner" type="file" accept="image/*" required />
              </div>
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
              <textarea id="pb-body" rows="10"></textarea>
            </div>
          </div>

          <div class="builder-step" data-step="3">
            <div class="builder-actions">
              <button class="btn" type="button" id="pb-generate">Generate preview</button>
              <button class="btn secondary" type="button" id="pb-copy" hidden>Copy Markdown</button>
              <button class="btn secondary" type="button" id="pb-download" hidden>Download .markdown</button>
            </div>
          </div>
        </div>

        <div class="builder-step-nav" role="group" aria-label="Builder steps">
          <button class="btn secondary" type="button" id="pb-step-prev">&#8249; Previous</button>
          <div class="builder-step-status" id="pb-step-status">Step 1 of 3</div>
          <button class="btn" type="button" id="pb-step-next">Next step &#8250;</button>
        </div>
      </form>
    </section>

    <section class="builder-panel builder-preview">
      <div class="builder-status" id="pb-status">Awaiting input…</div>
      <div class="builder-preview-frame" id="pb-preview-frame" aria-live="polite">
        <div class="preview-placeholder">
          <p>The live preview will mirror the final post layout.</p>
          <p>Start typing to see the rendered article here.</p>
        </div>
      </div>
      <details class="builder-raw">
        <summary>Generated Markdown</summary>
        <pre id="pb-output"># Markdown appears after banner upload + preview refresh.</pre>
      </details>
    </section>
  </div>
</div>

<script src="https://unpkg.com/easymde/dist/easymde.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/dompurify/dist/purify.min.js"></script>
<script>
  (function () {
    const form = document.getElementById('post-builder-form');
    const titleInput = document.getElementById('pb-title');
    const authorInput = document.getElementById('pb-author');
    const dateInput = document.getElementById('pb-date');
    const descriptionInput = document.getElementById('pb-description');
    const keywordsInput = document.getElementById('pb-keywords-input');
    const keywordsList = document.getElementById('pb-keywords-list');
    const keywordSuggestions = document.getElementById('pb-keyword-suggestions');
    const bannerInput = document.getElementById('pb-banner');
    const bannerPreview = document.getElementById('pb-banner-preview');
    const bannerClearBtn = document.getElementById('pb-banner-clear');
    const bannerDropZone = document.getElementById('pb-banner-drop');
    const bodyInput = document.getElementById('pb-body');
    const slugInput = document.getElementById('pb-slug');
    const output = document.getElementById('pb-output');
    const previewFrame = document.getElementById('pb-preview-frame');
    const downloadBtn = document.getElementById('pb-download');
    const copyBtn = document.getElementById('pb-copy');
    const generateBtn = document.getElementById('pb-generate');
    const clearCacheBtn = document.getElementById('pb-clear-cache');
    const steps = Array.from(document.querySelectorAll('.builder-step'));
    const stepIndicators = Array.from(document.querySelectorAll('.builder-steps li'));
    const prevStepBtn = document.getElementById('pb-step-prev');
    const nextStepBtn = document.getElementById('pb-step-next');
    const stepStatus = document.getElementById('pb-step-status');
    const statusMsg = document.getElementById('pb-status');
    const cookieName = 'tt_post_draft';
    const cookieDays = 7;
    const maxCookieSize = 3800; // cookie storage limit guard
    const bannerStorageKey = 'tt_post_banner_data';
    const maxBannerBytes = 5 * 1024 * 1024; // 5 MB client-side guard
    const keywordHistoryKey = 'tt_keyword_history';
    const keywordHistoryCap = 24;
    const keywordSuggestionLimit = 10;
    const autoPreviewDelay = 1200;
    const promptPrefix = "{{ site.prompts.post_prefix | default: '> tail -f ' | escape_javascript }}";
    const postsIndexUrl = "{{ '/posts/' | relative_url | escape }}";
    let suppressDirty = false;
    let keywordHistory = [];
    let currentStepIndex = 0;
    const defaultPreviewMessage = '# Markdown export appears after a banner is attached.';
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
    let previewTimer = null;

    const easyMDE = window.EasyMDE
      ? new EasyMDE({
          element: bodyInput,
          spellChecker: false,
          minHeight: '260px',
          status: false,
          autofocus: false,
          placeholder: '',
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

    if (window.marked) {
      window.marked.setOptions({ mangle: false, headerIds: false, breaks: true });
    }

    const markdownToHtml = (markdown) => {
      if (window.marked) {
        return window.marked.parse(markdown || '');
      }
      return `<pre>${escapeHtml(markdown || '')}</pre>`;
    };

    const sanitizeHtml = (html) => {
      if (window.DOMPurify) {
        return window.DOMPurify.sanitize(html || '', { USE_PROFILES: { html: true } });
      }
      return html || '';
    };

    const computeReadingMinutes = (content = '') => {
      const words = content.trim().split(/\s+/).filter(Boolean).length;
      return Math.max(1, Math.ceil(words / 220));
    };

    const formatDisplayDate = (value) => {
      const date = value ? new Date(value) : new Date();
      if (Number.isNaN(date.getTime())) return 'Unknown date';
      return date.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
    };

    const escapeHtml = (value = '') =>
      value
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');

    const setDropState = (zone, hasFile) => {
      if (!zone) return;
      zone.dataset.state = hasFile ? 'filled' : 'empty';
    };

    const setExportActionsState = (isReady) => {
      if (!copyBtn || !downloadBtn) return;
      copyBtn.hidden = !isReady;
      downloadBtn.hidden = !isReady;
      copyBtn.disabled = !isReady;
      downloadBtn.disabled = !isReady;
    };

    const cancelAutoPreview = () => {
      if (previewTimer) {
        clearTimeout(previewTimer);
        previewTimer = null;
      }
    };

    const scheduleAutoPreview = () => {
      cancelAutoPreview();
      previewTimer = window.setTimeout(() => {
        previewTimer = null;
        buildMarkdown();
      }, autoPreviewDelay);
    };

    setExportActionsState(false);

    const syncInputWithFile = (input, file) => {
      if (!input || !file || typeof DataTransfer === 'undefined') return;
      try {
        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(file);
        input.files = dataTransfer.files;
      } catch (error) {
        console.warn('Unable to sync dropped file', error);
      }
    };

    const initFileDropZone = (zone, input, onFile) => {
      if (!zone || !input || !onFile) return;
      const activate = (event) => {
        event.preventDefault();
        zone.classList.add('is-dragover');
        if (event.dataTransfer) {
          event.dataTransfer.dropEffect = 'copy';
        }
      };
      const deactivate = (event) => {
        event.preventDefault();
        zone.classList.remove('is-dragover');
      };
      ['dragenter', 'dragover'].forEach((eventName) => zone.addEventListener(eventName, activate));
      ['dragleave', 'drop'].forEach((eventName) => zone.addEventListener(eventName, deactivate));
      zone.addEventListener('drop', (event) => {
        event.preventDefault();
        const file = event.dataTransfer?.files?.[0];
        if (!file) return;
        syncInputWithFile(input, file);
        onFile(file);
      });
    };

    const loadKeywordHistory = () => {
      try {
        if (!window.localStorage) return [];
        const raw = window.localStorage.getItem(keywordHistoryKey);
        if (!raw) return [];
        const parsed = JSON.parse(raw);
        return Array.isArray(parsed) ? parsed : [];
      } catch (error) {
        console.warn('Unable to read keyword history', error);
        return [];
      }
    };

    const persistKeywordHistory = () => {
      try {
        if (!window.localStorage) return;
        window.localStorage.setItem(keywordHistoryKey, JSON.stringify(keywordHistory.slice(0, keywordHistoryCap)));
      } catch (error) {
        console.warn('Unable to persist keyword history', error);
      }
    };

    const renderKeywordSuggestions = () => {
      if (!keywordSuggestions) return;
      const query = (keywordsInput?.value || '').trim().toLowerCase();
      const available = keywordHistory.filter((token) => !keywordState.includes(token));
      if (!query || !available.length) {
        keywordSuggestions.dataset.empty = 'true';
        keywordSuggestions.innerHTML = '';
        return;
      }
      const filtered = available.filter((token) => token.toLowerCase().includes(query));
      if (!filtered.length) {
        keywordSuggestions.dataset.empty = 'true';
        keywordSuggestions.innerHTML = '';
        return;
      }
      keywordSuggestions.dataset.empty = 'false';
      keywordSuggestions.innerHTML = filtered
        .slice(0, keywordSuggestionLimit)
        .map((token) => `<button type="button" class="keyword-suggestion" data-token="${escapeHtml(token)}">+ ${escapeHtml(token)}</button>`)
        .join('');
    };

    const mergeKeywordHistory = (keywords = []) => {
      if (!keywords.length) return;
      const combined = [...new Set([...keywords, ...keywordHistory])];
      keywordHistory = combined.slice(0, keywordHistoryCap);
      persistKeywordHistory();
      renderKeywordSuggestions();
    };

    const totalSteps = steps.length || 1;

    const updateStepIndicators = () => {
      if (stepStatus) {
        stepStatus.textContent = `Step ${currentStepIndex + 1} of ${totalSteps}`;
      }
      stepIndicators.forEach((indicator, index) => {
        if (index === currentStepIndex) {
          indicator.dataset.state = 'active';
        } else if (index < currentStepIndex) {
          indicator.dataset.state = 'complete';
        } else {
          indicator.dataset.state = 'idle';
        }
      });
    };

    const showStep = (index) => {
      if (!steps.length) return;
      currentStepIndex = Math.min(Math.max(index, 0), totalSteps - 1);
      steps.forEach((step, idx) => {
        step.classList.toggle('builder-step--active', idx === currentStepIndex);
      });
      updateStepIndicators();
      if (prevStepBtn) {
        prevStepBtn.hidden = currentStepIndex === 0;
      }
      if (nextStepBtn) {
        const isLast = currentStepIndex === totalSteps - 1;
        nextStepBtn.hidden = isLast;
        nextStepBtn.textContent = 'Next step ›';
      }
    };

    if (prevStepBtn) {
      prevStepBtn.addEventListener('click', () => showStep(currentStepIndex - 1));
    }

    if (nextStepBtn) {
      nextStepBtn.addEventListener('click', () => showStep(currentStepIndex + 1));
    }

    stepIndicators.forEach((indicator, index) => {
      indicator.addEventListener('click', () => showStep(index));
    });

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
      setDropState(bannerDropZone, Boolean(bannerPayload?.dataUrl));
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

    const collectBuilderData = () => {
      const rawTitle = titleInput.value.trim();
      const author = authorInput.value.trim() || defaultAuthor;
      const rawDate = dateInput.value || localISO;
      const description = descriptionInput.value.trim();
      const body = getBodyValue();
      const slug = slugInput.value.trim() || slugify(rawTitle || 'untitled-transmission');
      return {
        title: rawTitle || 'Untitled Transmission',
        author,
        rawDate,
        dateValue: formatDate(rawDate),
        displayDate: formatDisplayDate(rawDate),
        description,
        body,
        slug,
        keywords: [...keywordState],
        bannerDataUrl: bannerPayload?.dataUrl || '',
        bannerMeta: bannerPayload?.meta || {},
      };
    };

    const composeFrontMatter = (data) => {
      let frontMatter = '---\n';
      frontMatter += 'layout: post\n';
      frontMatter += `title:  "${data.title || 'Untitled Transmission'}"\n`;
      frontMatter += `author: ${JSON.stringify(data.author || defaultAuthor)}\n`;
      frontMatter += `date:   ${data.dateValue}\n`;
      if (data.description) {
        frontMatter += `description: ${JSON.stringify(data.description)}\n`;
      }
      if (data.keywords && data.keywords.length) {
        frontMatter += 'keywords:\n';
        data.keywords.forEach((keyword) => {
          frontMatter += `  - ${keyword}\n`;
        });
      }
      if (data.bannerDataUrl) {
        frontMatter += 'banner_image: |\n';
        chunkString(data.bannerDataUrl).forEach((segment) => {
          frontMatter += `  ${segment}\n`;
        });
        if (data.bannerMeta?.name) {
          frontMatter += `banner_image_name: ${JSON.stringify(data.bannerMeta.name)}\n`;
        }
        if (data.bannerMeta?.type) {
          frontMatter += `banner_image_type: ${JSON.stringify(data.bannerMeta.type)}\n`;
        }
      }
      frontMatter += '---\n';
      return frontMatter;
    };

    const renderPostPreview = (data) => {
      if (!previewFrame) return;
      const primaryBody = (data.body || '').trim();
      const readingSource = primaryBody || data.title;
      const readingMinutes = computeReadingMinutes(readingSource);
      const keywordMarkup = data.keywords.length
        ? `<div class="post-tags">${data.keywords
            .map((keyword) => `<a class="tag" href="${postsIndexUrl}?keyword=${encodeURIComponent(keyword)}">${escapeHtml(keyword)}</a>`)
            .join('')}</div>`
        : '';
      const bannerHtml = data.bannerDataUrl
        ? `<figure class="post-banner">
            <img src="${data.bannerDataUrl}" alt="${escapeHtml(data.bannerMeta?.name || data.title)}" />
            ${data.bannerMeta?.name || data.bannerMeta?.type ? `<figcaption>${escapeHtml(data.bannerMeta?.name || 'banner')}${data.bannerMeta?.type ? ` <span>(${escapeHtml(data.bannerMeta.type)})</span>` : ''}</figcaption>` : ''}
          </figure>`
        : '<figure class="post-banner post-banner--empty"><div>Banner not attached. Upload to embed it in the export.</div></figure>';
      const bodyHtml = sanitizeHtml(markdownToHtml(primaryBody || 'Content goes here.'));
      const contentHtml = bodyHtml || '<p class="preview-empty">Start writing to see your content.</p>';
      previewFrame.innerHTML = `
        <div class="scroll-progress preview-progress" aria-hidden="true"></div>
        <article class="content-card content-card--preview">
          <p class="prompt">${promptPrefix}${escapeHtml(data.slug)}</p>
          <header>
            <h1>${escapeHtml(data.title)}</h1>
            <div class="post-meta">
              <div class="post-meta-line">
                <span class="post-date">${escapeHtml(data.displayDate)}</span>
                <span class="meta-separator" aria-hidden="true">⇢</span>
                <span class="post-reading-time">${readingMinutes} min read</span>
                <span class="meta-separator" aria-hidden="true">⇢</span>
                <span class="post-author">by ${escapeHtml(data.author)}</span>
              </div>
              ${keywordMarkup}
            </div>
          </header>
          <div class="post-body">
            ${bannerHtml}
            ${contentHtml}
          </div>
        </article>
      `;
    };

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
      cancelAutoPreview();
      setExportActionsState(false);
      isDirty = true;
      saveDraft();
      renderPostPreview(collectBuilderData());
      setStatus('Draft updated. Preview refreshing…', 'warn');
      scheduleAutoPreview();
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
      setDropState(bannerDropZone, false);
      latestContent = '';
      output.textContent = defaultPreviewMessage;
      renderPostPreview(collectBuilderData());
      cancelAutoPreview();
      setExportActionsState(false);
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
      renderKeywordSuggestions();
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
      cancelAutoPreview();
      const builderData = collectBuilderData();
      renderPostPreview(builderData);

      const postDate = new Date(builderData.rawDate || Date.now());
      const yyyy = postDate.getUTCFullYear();
      const mm = pad(postDate.getUTCMonth() + 1);
      const dd = pad(postDate.getUTCDate());
      const safeSlug = builderData.slug || 'post';
      latestFilename = `${yyyy}-${mm}-${dd}-${safeSlug}.markdown`;

      if (!builderData.bannerDataUrl) {
        latestContent = '';
        output.textContent = defaultPreviewMessage;
        setExportActionsState(false);
        setStatus('Preview updated. Attach a banner to unlock export tools.', 'warn');
        return;
      }

      const bodyContent = builderData.body && builderData.body.trim() ? builderData.body : 'Content goes here.';
      latestContent = `${composeFrontMatter(builderData)}\n${bodyContent}\n`;
      output.textContent = latestContent;
      setExportActionsState(true);
      setStatus(`Preview ready · ${latestFilename}`, 'ready');

      isDirty = false;
      mergeKeywordHistory(builderData.keywords);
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
    keywordsInput.addEventListener('input', () => {
      renderKeywordSuggestions();
    });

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

    if (keywordSuggestions) {
      keywordSuggestions.addEventListener('click', (event) => {
        const button = event.target.closest('button[data-token]');
        if (!button) return;
        addKeyword(button.dataset.token);
      });
    }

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
        setDropState(bannerDropZone, false);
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
      if (!file) {
        setDropState(bannerDropZone, false);
        return;
      }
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
      if (!latestContent) {
        setStatus('Export unavailable until a banner is attached.', 'warn');
        return;
      }
      try {
        await navigator.clipboard.writeText(latestContent);
        setStatus('Markdown copied to clipboard.', 'success');
      } catch (error) {
        setStatus('Clipboard is unavailable in this browser.', 'warn');
      }
    });

    downloadBtn.addEventListener('click', () => {
      if (!latestContent) {
        setStatus('Export unavailable until a banner is attached.', 'warn');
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
      const confirmed = window.confirm('Clear all fields, banner data, and cached drafts? This cannot be undone.');
      if (!confirmed) return;
      clearDraftCaches();
    });

    initFileDropZone(bannerDropZone, bannerInput, handleBannerFile);

    keywordHistory = loadKeywordHistory();
    renderKeywordSuggestions();

    const restoreDraft = () => {
      const raw = getCookie(cookieName);
      if (!raw) return false;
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
        setExportActionsState(false);
        if (data.banner && !bannerPayload) {
          setStatus('Draft restored but banner missing. Reattach image before export.', 'warn');
        } else {
          setStatus('Draft restored from cookies. Preview refreshing…', 'ready');
        }
        return true;
      } catch (error) {
        console.warn('Unable to parse draft cookie', error);
        return false;
      }
    };

    bannerPayload = loadBannerFromStorage();
    renderBannerPreview();
    const restored = restoreDraft();
    if (restored) {
      buildMarkdown();
    } else {
      renderPostPreview(collectBuilderData());
    }
    showStep(0);

    window.addEventListener('beforeunload', (event) => {
      if (!isDirty) return;
      event.preventDefault();
      event.returnValue = '';
    });

  })();
</script>
