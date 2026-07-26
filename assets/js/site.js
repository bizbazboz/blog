(() => {
  "use strict";

  const root = document.documentElement;
  root.classList.remove("no-js");
  root.classList.add("js");

  const body = document.body;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));
  const normalize = (value = "") => value.toString().toLowerCase().trim().replace(/\s+/g, " ");

  const applyMediaEdgeColor = (image) => {
    const frame = image.closest(".post-card-media, .article-banner");
    if (!frame || !image.naturalWidth || !image.naturalHeight) return;

    const maxSampleSize = 160;
    const scale = Math.min(1, maxSampleSize / Math.max(image.naturalWidth, image.naturalHeight));
    const width = Math.max(1, Math.round(image.naturalWidth * scale));
    const height = Math.max(1, Math.round(image.naturalHeight * scale));
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;

    try {
      const context = canvas.getContext("2d", { willReadFrequently: true });
      if (!context) return;
      context.drawImage(image, 0, 0, width, height);

      const pixels = context.getImageData(0, 0, width, height).data;
      const edgeDepth = Math.max(1, Math.round(Math.min(width, height) * 0.04));
      const colors = new Map();
      const quantize = (channel) => Math.min(255, Math.round(channel / 16) * 16);

      for (let y = 0; y < height; y += 1) {
        for (let x = 0; x < width; x += 1) {
          if (x >= edgeDepth && x < width - edgeDepth && y >= edgeDepth && y < height - edgeDepth) continue;

          const offset = (y * width + x) * 4;
          if (pixels[offset + 3] < 192) continue;

          const red = pixels[offset];
          const green = pixels[offset + 1];
          const blue = pixels[offset + 2];
          const key = `${quantize(red)},${quantize(green)},${quantize(blue)}`;
          const color = colors.get(key) || { count: 0, red: 0, green: 0, blue: 0 };
          color.count += 1;
          color.red += red;
          color.green += green;
          color.blue += blue;
          colors.set(key, color);
        }
      }

      const dominant = [...colors.values()].sort((a, b) => b.count - a.count)[0];
      if (dominant) {
        const red = Math.round(dominant.red / dominant.count);
        const green = Math.round(dominant.green / dominant.count);
        const blue = Math.round(dominant.blue / dominant.count);
        frame.style.setProperty("--media-edge-color", `rgb(${red}, ${green}, ${blue})`);
      }
    } catch (error) {
      console.warn("Banner edge color could not be sampled.", error);
    }
  };

  const watchMediaEdgeColor = (image) => {
    if (image.complete && image.naturalWidth) applyMediaEdgeColor(image);
    else image.addEventListener("load", () => applyMediaEdgeColor(image), { once: true });
  };

  const setupMediaEdgeColors = () => {
    document.querySelectorAll(".post-card-media img, .article-banner img").forEach(watchMediaEdgeColor);
  };

  const setupNavigation = () => {
    const toggle = document.querySelector("[data-nav-toggle]");
    const navigation = document.querySelector("[data-site-nav]");
    if (!toggle || !navigation) return;

    const setOpen = (open) => {
      toggle.setAttribute("aria-expanded", String(open));
      toggle.querySelector(".sr-only").textContent = open ? "Close navigation" : "Open navigation";
      navigation.classList.toggle("is-open", open);
    };

    toggle.addEventListener("click", () => {
      setOpen(toggle.getAttribute("aria-expanded") !== "true");
    });

    navigation.addEventListener("click", (event) => {
      if (event.target.closest("a")) setOpen(false);
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
        setOpen(false);
        toggle.focus();
      }
    });

    document.addEventListener("click", (event) => {
      if (!navigation.contains(event.target) && !toggle.contains(event.target)) setOpen(false);
    });
  };

  const setupReveals = () => {
    const elements = [...document.querySelectorAll("[data-reveal]")];
    if (!elements.length) return;

    if (reducedMotion.matches || !("IntersectionObserver" in window)) {
      elements.forEach((element) => element.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        observer.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -8%", threshold: 0.08 });

    elements.forEach((element) => observer.observe(element));
  };

  const setupScrollMotion = () => {
    const scenes = [...document.querySelectorAll("[data-scroll-scene]")];
    const banner = document.querySelector("[data-banner-depth]");
    let scheduled = false;

    const update = () => {
      scheduled = false;
      const scrollRange = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      const pageProgress = clamp(window.scrollY / scrollRange);
      root.style.setProperty("--page-progress", pageProgress.toFixed(4));

      if (reducedMotion.matches) return;

      scenes.forEach((scene) => {
        const rect = scene.getBoundingClientRect();
        const travel = rect.height + window.innerHeight;
        const progress = clamp((window.innerHeight - rect.top) / travel);
        scene.style.setProperty("--scene-progress", progress.toFixed(4));
        scene.style.setProperty("--trace-offset", (1 - clamp(progress * 1.35)).toFixed(4));
      });

      if (banner) {
        const rect = banner.getBoundingClientRect();
        const progress = clamp((window.innerHeight - rect.top) / (window.innerHeight + rect.height));
        banner.style.setProperty("--banner-shift", `${((progress - 0.5) * 18).toFixed(2)}px`);
      }
    };

    const requestUpdate = () => {
      if (scheduled) return;
      scheduled = true;
      window.requestAnimationFrame(update);
    };

    window.addEventListener("scroll", requestUpdate, { passive: true });
    window.addEventListener("resize", requestUpdate);
    reducedMotion.addEventListener?.("change", requestUpdate);
    update();
  };

  const uniqueHeadingId = (heading, usedIds) => {
    const existing = heading.id;
    if (existing && !usedIds.has(existing)) {
      usedIds.add(existing);
      return existing;
    }

    const base = normalize(heading.textContent)
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "") || "section";
    let id = base;
    let suffix = 2;
    while (usedIds.has(id) || document.getElementById(id)) {
      id = `${base}-${suffix}`;
      suffix += 1;
    }
    usedIds.add(id);
    heading.id = id;
    return id;
  };

  const setupTableOfContents = () => {
    const article = document.querySelector("[data-article-content]");
    const toc = document.querySelector("[data-toc]");
    const list = document.querySelector("[data-toc-list]");
    if (!article || !toc || !list) return;

    const headings = [...article.querySelectorAll("h2, h3")];
    if (!headings.length) return;

    const usedIds = new Set();
    const links = new Map();
    const fragment = document.createDocumentFragment();

    headings.forEach((heading) => {
      const id = uniqueHeadingId(heading, usedIds);
      const link = document.createElement("a");
      link.href = `#${id}`;
      link.textContent = heading.textContent;
      link.dataset.level = heading.tagName.slice(1);
      fragment.append(link);
      links.set(heading, link);
    });

    list.replaceChildren(fragment);
    toc.hidden = false;

    const activate = (heading) => {
      links.forEach((link) => {
        const active = link === links.get(heading);
        link.classList.toggle("is-active", active);
        if (active) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    };

    activate(headings[0]);
    if (!("IntersectionObserver" in window)) return;

    const visible = new Map();
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) visible.set(entry.target, entry.boundingClientRect.top);
        else visible.delete(entry.target);
      });

      if (visible.size) {
        const current = [...visible.entries()].sort((a, b) => Math.abs(a[1]) - Math.abs(b[1]))[0][0];
        activate(current);
        return;
      }

      const passed = headings.filter((heading) => heading.getBoundingClientRect().top < window.innerHeight * 0.3);
      activate(passed.at(-1) || headings[0]);
    }, { rootMargin: "-18% 0px -68%", threshold: 0 });

    headings.forEach((heading) => observer.observe(heading));
  };

  let searchIndexPromise;
  const getSearchIndex = () => {
    if (!searchIndexPromise) {
      const indexUrl = body.dataset.searchIndex;
      searchIndexPromise = fetch(indexUrl, { headers: { Accept: "application/json" } })
        .then((response) => {
          if (!response.ok) throw new Error(`Search index returned ${response.status}`);
          return response.json();
        });
    }
    return searchIndexPromise;
  };

  const setupArchive = async () => {
    const archive = document.querySelector("[data-archive]");
    if (!archive) return;

    const input = archive.querySelector("[data-archive-search]");
    const topicButtons = [...archive.querySelectorAll("[data-topic]")];
    const cards = [...archive.querySelectorAll("[data-post-card]")];
    const groups = [...archive.querySelectorAll("[data-year-group]")];
    const resultCount = archive.querySelector("[data-result-count]");
    const emptyState = archive.querySelector("[data-archive-empty]");
    const clearSearch = archive.querySelector("[data-clear-search]");
    const clearFilters = archive.querySelector("[data-clear-filters]");
    const params = new URLSearchParams(window.location.search);
    const selectedTopics = new Set(
      (params.get("topics") || "").split(",").map(normalize).filter(Boolean)
    );
    input.value = params.get("q") || "";

    let index = [];
    try {
      index = await getSearchIndex();
    } catch (error) {
      console.warn("Search index unavailable; using rendered metadata.", error);
    }

    const byUrl = new Map(index.map((post) => [post.url, post]));
    const entries = cards.map((card) => {
      const post = byUrl.get(card.dataset.postUrl);
      const keywords = post?.keywords || card.dataset.keywords.split("|").filter(Boolean);
      const searchText = post
        ? normalize([post.title, post.description, ...keywords].join(" "))
        : normalize(card.dataset.searchText);
      return { card, keywords: keywords.map(normalize), searchText };
    });

    const syncButtons = () => {
      topicButtons.forEach((button) => {
        button.setAttribute("aria-pressed", String(selectedTopics.has(normalize(button.dataset.topic))));
      });
    };

    const updateUrl = () => {
      const next = new URLSearchParams();
      const query = input.value.trim();
      if (query) next.set("q", query);
      if (selectedTopics.size) next.set("topics", [...selectedTopics].sort().join(","));
      const suffix = next.toString();
      window.history.replaceState({}, "", `${window.location.pathname}${suffix ? `?${suffix}` : ""}${window.location.hash}`);
    };

    const filter = () => {
      const terms = normalize(input.value).split(" ").filter(Boolean);
      let visibleCount = 0;

      entries.forEach((entry) => {
        const matchesText = terms.every((term) => entry.searchText.includes(term));
        const matchesTopic = !selectedTopics.size || entry.keywords.some((keyword) => selectedTopics.has(keyword));
        const visible = matchesText && matchesTopic;
        entry.card.hidden = !visible;
        if (visible) visibleCount += 1;
      });

      groups.forEach((group) => {
        const visibleCards = [...group.querySelectorAll("[data-post-card]")].filter((card) => !card.hidden);
        group.hidden = visibleCards.length === 0;
        const count = group.querySelector("[data-year-count]");
        if (count) count.textContent = `${visibleCards.length} ${visibleCards.length === 1 ? "entry" : "entries"}`;
      });

      resultCount.textContent = `${visibleCount} ${visibleCount === 1 ? "post" : "posts"}`;
      emptyState.hidden = visibleCount !== 0;
      clearSearch.hidden = !input.value;
      clearFilters.hidden = !input.value && selectedTopics.size === 0;
      syncButtons();
      updateUrl();
    };

    input.addEventListener("input", filter);
    clearSearch.addEventListener("click", () => {
      input.value = "";
      input.focus();
      filter();
    });

    topicButtons.forEach((button) => {
      button.addEventListener("click", () => {
        const topic = normalize(button.dataset.topic);
        if (selectedTopics.has(topic)) selectedTopics.delete(topic);
        else selectedTopics.add(topic);
        filter();
      });
    });

    clearFilters.addEventListener("click", () => {
      input.value = "";
      selectedTopics.clear();
      filter();
      input.focus();
    });

    filter();
  };

  const createRelatedCard = (post) => {
    const article = document.createElement("article");
    article.className = "post-card is-visible";

    if (post.banner_image) {
      const media = document.createElement("a");
      media.className = "post-card-media";
      media.href = post.url;
      media.tabIndex = -1;
      media.setAttribute("aria-hidden", "true");
      const image = document.createElement("img");
      image.src = post.banner_image;
      image.alt = post.banner_alt || post.title;
      image.width = post.banner_width || 1200;
      image.height = post.banner_height || 630;
      image.loading = "lazy";
      image.decoding = "async";
      media.append(image);
      article.append(media);
      watchMediaEdgeColor(image);
    }

    const content = document.createElement("div");
    content.className = "post-card-content";
    const metadata = document.createElement("div");
    metadata.className = "post-meta-line";
    const time = document.createElement("time");
    time.dateTime = post.date;
    time.textContent = new Intl.DateTimeFormat("en", { month: "short", day: "numeric", year: "numeric" }).format(new Date(post.date));
    const duration = document.createElement("span");
    duration.textContent = `${post.reading_time} min read`;
    metadata.append(time, duration);

    const heading = document.createElement("h3");
    const headingLink = document.createElement("a");
    headingLink.href = post.url;
    headingLink.textContent = post.title;
    heading.append(headingLink);

    const description = document.createElement("p");
    description.textContent = post.description;

    const topics = document.createElement("ul");
    topics.className = "topic-list";
    topics.setAttribute("aria-label", "Topics");
    (post.keywords || []).slice(0, 3).forEach((keyword) => {
      const item = document.createElement("li");
      item.textContent = keyword;
      topics.append(item);
    });

    const link = document.createElement("a");
    link.className = "post-card-link";
    link.href = post.url;
    link.setAttribute("aria-label", `Read ${post.title}`);
    link.innerHTML = "Read post <span aria-hidden=\"true\">&rarr;</span>";
    content.append(metadata, heading, description, topics, link);
    article.append(content);
    return article;
  };

  const setupRelatedPosts = async () => {
    const section = document.querySelector("[data-related]");
    const grid = section?.querySelector("[data-related-grid]");
    if (!section || !grid) return;

    try {
      const index = await getSearchIndex();
      const currentUrl = section.dataset.currentUrl;
      const currentKeywords = new Set(section.dataset.currentKeywords.split("|").map(normalize).filter(Boolean));
      const ranked = index
        .filter((post) => post.url !== currentUrl)
        .map((post) => ({
          post,
          score: (post.keywords || []).map(normalize).filter((keyword) => currentKeywords.has(keyword)).length
        }))
        .sort((a, b) => b.score - a.score || new Date(b.post.date) - new Date(a.post.date))
        .slice(0, 3)
        .map(({ post }) => createRelatedCard(post));

      if (ranked.length) grid.replaceChildren(...ranked);
    } catch (error) {
      console.warn("Related posts could not be ranked; keeping the static fallback.", error);
    }
  };

  setupNavigation();
  setupMediaEdgeColors();
  setupReveals();
  setupScrollMotion();
  setupTableOfContents();
  setupArchive();
  setupRelatedPosts();
})();
