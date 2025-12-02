---
layout: page
title: Image ⇢ Base64 Markdown
permalink: /admin/image-to-base64/
description: Turn any local image into an inline Markdown snippet.
robots: noindex
frame: false
sitemap: false
---

<section class="terminal-grid admin-tool" id="image-base64-tool">
  <header>
    <p class="prompt">&gt; ./encode --format markdown</p>
    <h1>{{ page.title }}</h1>
    <p>Drop an image, copy the generated `![alt](data:image/...)` snippet, and paste it into your posts.</p>
  </header>

  <div class="admin-tool-body">
    <label class="builder-field">
      <span>Choose image</span>
      <div class="file-drop file-drop--compact" id="img-drop" data-state="empty">
        <div class="file-drop-message">
          <strong>Drop image</strong>
          <span>PNG, JPG, or GIF</span>
          <small>or click to browse</small>
        </div>
        <input type="file" id="img-input" accept="image/*" />
      </div>
    </label>

    <label class="builder-field">
      <span>Alt text</span>
      <input type="text" id="img-alt" placeholder="Terminal prompt screenshot" />
    </label>

    <div class="admin-tool-output" id="img-output" aria-live="polite">
      <p>No image loaded yet.</p>
    </div>

    <div class="builder-actions">
      <button class="btn" type="button" id="img-copy" disabled>Copy Markdown</button>
      <button class="btn secondary" type="button" id="img-clear" disabled>Clear</button>
    </div>
  </div>
</section>

<script>
  (function () {
    const input = document.getElementById('img-input');
    const altInput = document.getElementById('img-alt');
    const output = document.getElementById('img-output');
    const copyBtn = document.getElementById('img-copy');
    const clearBtn = document.getElementById('img-clear');
    const dropZone = document.getElementById('img-drop');
    let markdownSnippet = '';
    let currentDataUrl = '';

    const setDropState = (hasFile) => {
      if (!dropZone) return;
      dropZone.dataset.state = hasFile ? 'filled' : 'empty';
    };

    const syncInputWithFile = (file) => {
      if (!input || !file || typeof DataTransfer === 'undefined') return;
      try {
        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(file);
        input.files = dataTransfer.files;
      } catch (error) {
        console.warn('Unable to sync dropped file', error);
      }
    };

    const initDropZone = () => {
      if (!dropZone) return;
      const activate = (event) => {
        event.preventDefault();
        dropZone.classList.add('is-dragover');
      };
      const deactivate = (event) => {
        event.preventDefault();
        dropZone.classList.remove('is-dragover');
      };
      ['dragenter', 'dragover'].forEach((eventName) => dropZone.addEventListener(eventName, activate));
      ['dragleave', 'drop'].forEach((eventName) => dropZone.addEventListener(eventName, deactivate));
      dropZone.addEventListener('drop', (event) => {
        const file = event.dataTransfer?.files?.[0];
        if (!file) return;
        syncInputWithFile(file);
        handleFile(file);
      });
    };

    const renderOutput = (snippet) => {
      if (!snippet) {
        output.innerHTML = '<p>No image loaded yet.</p>';
        copyBtn.disabled = true;
        clearBtn.disabled = true;
        return;
      }
      output.innerHTML = `<pre>${snippet.replace(/`/g, '&#96;')}</pre>`;
      copyBtn.disabled = false;
      clearBtn.disabled = false;
    };

    const buildMarkdown = () => {
      if (!currentDataUrl) return;
      const alt = altInput.value.trim() || 'inline image';
      markdownSnippet = `![${alt}](${currentDataUrl})`;
      renderOutput(markdownSnippet);
    };

    const handleFile = (file) => {
      if (!file) {
        setDropState(false);
        renderOutput('');
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        currentDataUrl = reader.result;
        setDropState(true);
        buildMarkdown();
      };
      reader.onerror = () => {
        markdownSnippet = '';
        currentDataUrl = '';
        setDropState(false);
        output.innerHTML = '<p class="text-warn">Failed to read file. Try again.</p>';
      };
      reader.readAsDataURL(file);
    };

    input.addEventListener('change', (event) => handleFile(event.target.files[0]));
    altInput.addEventListener('input', () => {
      if (currentDataUrl) buildMarkdown();
    });

    copyBtn.addEventListener('click', async () => {
      if (!markdownSnippet) return;
      try {
        await navigator.clipboard.writeText(markdownSnippet);
        copyBtn.textContent = 'Copied!';
        setTimeout(() => (copyBtn.textContent = 'Copy Markdown'), 1500);
      } catch (error) {
        copyBtn.textContent = 'Copy failed';
        setTimeout(() => (copyBtn.textContent = 'Copy Markdown'), 1500);
      }
    });

    clearBtn.addEventListener('click', () => {
      input.value = '';
      altInput.value = '';
      markdownSnippet = '';
      currentDataUrl = '';
      setDropState(false);
      renderOutput('');
    });

    initDropZone();
    setDropState(false);
  })();
</script>
