---
layout: page
title: Codeblock Builder
permalink: /admin/codeblock-maker/
description: Generate highlight snippets with language + options.
robots: noindex
frame: false
sitemap: false
---

<section class="terminal-grid admin-tool" id="codeblock-builder">
  <header>
    <p class="prompt">&gt; ./highlight --interactive</p>
    <h1>{{ page.title }}</h1>
    <p>Create Jekyll-compatible code blocks with your preferred language, line numbers, and clean formatting.</p>
  </header>

  <div class="admin-tool-body">
    <label class="builder-field" for="cb-language">
      <span>Language</span>
      <select id="cb-language">
        <option value="plaintext">plaintext</option>
        <option value="bash">bash</option>
        <option value="shell">shell</option>
        <option value="powershell">powershell</option>
        <option value="python">python</option>
        <option value="javascript" selected>javascript</option>
        <option value="typescript">typescript</option>
        <option value="ruby">ruby</option>
        <option value="go">go</option>
        <option value="rust">rust</option>
        <option value="java">java</option>
        <option value="c">c</option>
        <option value="cpp">cpp</option>
        <option value="php">php</option>
        <option value="swift">swift</option>
        <option value="kotlin">kotlin</option>
        <option value="scala">scala</option>
        <option value="html">html</option>
        <option value="css">css</option>
        <option value="json">json</option>
        <option value="yaml">yaml</option>
        <option value="toml">toml</option>
        <option value="docker">docker</option>
        <option value="nginx">nginx</option>
      </select>
    </label>

    <div class="builder-field checkbox-group">
      <span>Options</span>
      <label class="checkbox">
        <input type="checkbox" id="cb-linenos" />
        <span>line numbers</span>
      </label>
      <label class="checkbox">
        <input type="checkbox" id="cb-trim" checked />
        <span>trim empty lines</span>
      </label>
    </div>

    <label class="builder-field" for="cb-caption">
      <span>Optional caption</span>
      <input type="text" id="cb-caption" placeholder="Midnight parser demo" />
      <small>Shown above the block as italic text.</small>
    </label>

    <label class="builder-field" for="cb-code">
      <span>Code</span>
      <textarea id="cb-code" rows="10" placeholder="console.log('Terminal Transmission');"></textarea>
    </label>

    <div class="admin-tool-output" id="cb-output" aria-live="polite">
      <p>Enter code to generate the snippet.</p>
    </div>

    <div class="builder-actions">
      <button class="btn" type="button" id="cb-copy" disabled>Copy snippet</button>
      <button class="btn secondary" type="button" id="cb-clear" disabled>Clear</button>
    </div>
  </div>
</section>

<script>
  {% raw %}
  (function () {
    const languageSelect = document.getElementById('cb-language');
    const linenosToggle = document.getElementById('cb-linenos');
    const trimToggle = document.getElementById('cb-trim');
    const captionInput = document.getElementById('cb-caption');
    const codeInput = document.getElementById('cb-code');
    const output = document.getElementById('cb-output');
    const copyBtn = document.getElementById('cb-copy');
    const clearBtn = document.getElementById('cb-clear');

    const escapeHtml = (value = '') =>
      value
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');

    const normalizeCode = (value) => {
      if (!value) return '';
      const normalized = value.replace(/\r\n/g, '\n');
      if (!trimToggle.checked) return normalized;
      return normalized.replace(/^\s+|\s+$/g, '');
    };

    const renderSnippet = () => {
      const code = normalizeCode(codeInput.value);
      if (!code) {
        output.innerHTML = '<p>Enter code to generate the snippet.</p>';
        copyBtn.disabled = true;
        clearBtn.disabled = !codeInput.value.trim();
        return;
      }

      const language = languageSelect.value || 'plaintext';
      const linenos = linenosToggle.checked ? ' linenos' : '';
      const lines = code.split('\n');
      const safeCode = lines.map((line) => line || '').join('\n');
      const snippet = `{% highlight ${language}${linenos} %}\n${safeCode}\n{% endhighlight %}`;
      const caption = captionInput.value.trim();
      const finalSnippet = caption ? `_${caption}_\n${snippet}` : snippet;

      output.innerHTML = `<pre>${escapeHtml(finalSnippet)}</pre>`;
      copyBtn.disabled = false;
      clearBtn.disabled = false;
      copyBtn.dataset.clip = finalSnippet;
    };

    const copySnippet = async () => {
      const snippet = copyBtn.dataset.clip;
      if (!snippet) return;
      try {
        await navigator.clipboard.writeText(snippet);
        copyBtn.textContent = 'Copied!';
        setTimeout(() => (copyBtn.textContent = 'Copy snippet'), 1500);
      } catch (error) {
        copyBtn.textContent = 'Copy failed';
        setTimeout(() => (copyBtn.textContent = 'Copy snippet'), 1500);
      }
    };

    const clearFields = () => {
      codeInput.value = '';
      captionInput.value = '';
      copyBtn.dataset.clip = '';
      output.innerHTML = '<p>Enter code to generate the snippet.</p>';
      copyBtn.disabled = true;
      clearBtn.disabled = true;
    };

    ['input', 'change'].forEach((eventName) => {
      codeInput.addEventListener(eventName, renderSnippet);
      languageSelect.addEventListener(eventName, renderSnippet);
      linenosToggle.addEventListener(eventName, renderSnippet);
      trimToggle.addEventListener(eventName, renderSnippet);
      captionInput.addEventListener(eventName, renderSnippet);
    });

    copyBtn.addEventListener('click', copySnippet);
    clearBtn.addEventListener('click', clearFields);
  })();
  {% endraw %}
</script>
