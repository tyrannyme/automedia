// The gallery page works without this file: each card links to its video. This plays the cards and opens the source.
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

function element(tag, attributes = {}, children = []) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (value === undefined || value === false) continue;
    if (key === "text") node.textContent = value;
    else if (key === "class") node.className = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children);
  return node;
}

function size(bytes) {
  return bytes > 1e6 ? `${(bytes / 1e6).toFixed(1)} MB` : `${Math.round(bytes / 1e3)} KB`;
}

// Syntax highlighting: enough for JS, CSS, HTML, WGSL and JSON.

const keywords = {
  js: "await|async|const|let|var|function|return|if|else|for|of|in|new|import|from|export|default|true|false|null|undefined|continue|break|while|typeof",
  wgsl: "fn|let|var|struct|return|for|if|else|vec2f|vec3f|vec4f|f32|i32|u32|uniform|group|binding|fragment|location",
  css: "from|to|infinite|linear|forwards|both|none|auto|inherit",
  json: "true|false|null",
};

function highlight(source, language) {
  const words = keywords[language] ?? keywords.js;
  const comment = language === "html" ? "<!--[\\s\\S]*?-->" : "\\/\\/.*|\\/\\*[\\s\\S]*?\\*\\/";
  const tag = language === "html" ? "|<\\/?[a-zA-Z][\\w-]*|\\/?>" : "";
  const pattern = new RegExp(
    `(${comment})|("(?:[^"\\\\\\n]|\\\\.)*"|'(?:[^'\\\\\\n]|\\\\.)*'|\`(?:[^\`\\\\]|\\\\.)*\`)|(#[0-9a-fA-F]{3,8}\\b|\\b\\d+(?:\\.\\d+)?(?:px|s|ms|deg|%|em|fr)?\\b)|\\b(${words})\\b|([A-Za-z_$][\\w$]*)(?=\\()${tag ? `|(${tag.slice(1)})` : ""}`,
    "g",
  );
  const out = document.createDocumentFragment();
  let last = 0;
  for (const match of source.matchAll(pattern)) {
    if (match.index > last) out.append(source.slice(last, match.index));
    const kind = match[1]
      ? "c"
      : match[2]
        ? "s"
        : match[3]
          ? "n"
          : match[4]
            ? "k"
            : match[5]
              ? "f"
              : "t";
    out.append(element("span", { class: `tok-${kind}`, text: match[0] }));
    last = match.index + match[0].length;
  }
  out.append(source.slice(last));
  return out;
}

function languageOf(name) {
  const extension = name.split(".").pop();
  return { js: "js", css: "css", html: "html", wgsl: "wgsl", json: "json" }[extension] ?? "js";
}

// Videos only play while they are on screen.

const visible = new IntersectionObserver(
  (entries) => {
    for (const { target, isIntersecting } of entries) {
      if (isIntersecting && !reducedMotion) {
        if (target.preload === "none") target.preload = "auto";
        target.play().catch(() => {});
      } else target.pause();
    }
  },
  { rootMargin: "120px" },
);

function video(src, poster, extra = {}) {
  const node = element("video", {
    src,
    poster,
    muted: true,
    loop: true,
    playsinline: true,
    preload: "none",
    ...extra,
  });
  node.muted = true;
  return node;
}

// Cards

function cardMedia(entry) {
  const [first] = entry.renders;
  const size = { width: entry.width, height: entry.height };
  if (first.media.webp)
    return element("span", { class: "card-media alpha" }, [
      element("img", {
        src: `/gallery/${reducedMotion ? first.poster : first.media.webp}`,
        ...size,
        alt: "",
        loading: "lazy",
      }),
    ]);
  const videos = entry.renders.map((render) =>
    video(`/gallery/${render.media.mp4}`, `/gallery/${render.poster}`, { ...size, tabindex: "-1" }),
  );
  for (const node of videos) visible.observe(node);
  const media = element(
    "span",
    { class: videos.length > 1 ? "card-media variants" : "card-media" },
    videos,
  );
  if (entry.audio) media.append(element("span", { class: "card-sound", text: "Sound" }));
  return media;
}

function card(entry) {
  const node = element(
    "button",
    { class: "card", type: "button", "aria-label": `${entry.name}: open` },
    [
      cardMedia(entry),
      element("span", { class: "card-body" }, [
        element("b", { text: entry.name }),
        element("small", { text: `${entry.width}×${entry.height} · ${entry.duration}s` }),
        element("span", { text: entry.description }),
      ]),
    ],
  );
  node.addEventListener("click", () => openViewer(entry));
  return node;
}

// Viewer

const viewer = $(".viewer");

function openViewer(entry) {
  const media = $(".viewer-media");
  media.className = "viewer-media";
  media.replaceChildren();
  if (entry.renders.length > 1) {
    media.classList.add("variants");
    for (const render of entry.renders) {
      const node = video(`/gallery/${render.media.mp4}`, `/gallery/${render.poster}`, {
        autoplay: !reducedMotion,
        preload: "auto",
      });
      const values = Object.entries(render.controls).map(([key, value]) => `${key} ${value}`);
      media.append(
        element("figure", {}, [node, element("figcaption", { text: values.join(" · ") })]),
      );
    }
  } else if (entry.renders[0].media.webp) {
    media.classList.add("alpha");
    media.append(
      element("img", { src: `/gallery/${entry.renders[0].media.webp}`, alt: entry.name }),
    );
  } else {
    const render = entry.renders[0];
    const node = video(`/gallery/${render.media.mp4}`, `/gallery/${render.poster}`, {
      autoplay: !reducedMotion,
      controls: true,
      preload: "auto",
    });
    if (entry.audio) node.muted = false;
    media.append(node);
  }

  $("#viewer-title").textContent = entry.name;
  $(".about").textContent = entry.description;
  const stats = [
    ["Size", `${entry.width}×${entry.height}`],
    ["Length", `${entry.duration}s at ${entry.fps} fps`],
    ["Rendered", `${entry.renderSeconds}s`],
    ["Output", size(entry.bytes)],
  ];
  $(".stats").replaceChildren(
    ...stats.map(([term, value]) =>
      element("div", {}, [element("dt", { text: term }), element("dd", { text: value })]),
    ),
  );

  const tabs = $(".file-tabs");
  const code = $(".source code");
  const names = Object.keys(entry.sources);
  const select = (name) => {
    for (const button of tabs.children)
      button.setAttribute("aria-selected", String(button.textContent === name));
    code.replaceChildren(highlight(entry.sources[name], languageOf(name)));
    code.parentElement.scrollTop = 0;
  };
  tabs.replaceChildren(
    ...names.map((name) => {
      const button = element("button", { type: "button", role: "tab", text: name });
      button.addEventListener("click", () => select(name));
      return button;
    }),
  );
  select(names[0]);

  $(".viewer-actions").replaceChildren(
    ...entry.renders.flatMap((render) =>
      Object.entries(render.media).map(([format, file]) =>
        element("a", {
          href: `/gallery/${file}`,
          download: file,
          text:
            entry.renders.length > 1
              ? `${render.name}.${format}`
              : `Download ${format.toUpperCase()}`,
        }),
      ),
    ),
    element("a", {
      href: `/gallery/${entry.renders[0].poster}`,
      download: true,
      text: "Still PNG",
    }),
  );

  viewer.showModal();
}

viewer.addEventListener("close", () => {
  if (viewer.open) return;
  for (const node of $$("video", viewer)) node.pause();
  $(".viewer-media").replaceChildren();
});
viewer.addEventListener("click", (event) => {
  if (event.target === viewer) viewer.close();
});
$(".close").addEventListener("click", () => viewer.close());

fetch("/gallery/gallery.json")
  .then((response) => response.json())
  .then((entries) => $(".grid").replaceChildren(...entries.map(card)))
  .catch(() => {});
