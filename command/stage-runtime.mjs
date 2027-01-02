// Build-time only. Materialize page code and example trees from the same
// sources as the studio, keeping the native bundle free of server scripts.
import { build } from "vite";
import { builtinModules, createRequire } from "node:module";
import { cp, mkdir, mkdtemp, readdir, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { stageExamples } from "./stage-examples.mjs";
const dest = path.resolve(process.argv[2] || "out/native");
const runtime = path.join(dest, "runtime");
const temp = await mkdtemp(path.join(tmpdir(), "stage-automedia-"));
const defs = [
  "runtime",
  "examples/index",
  "store",
  "music-template",
  "export-music-audio",
  "http-content",
];
try {
  const entry = defs.map((name) => 'export * from "./src/engine/' + name + '.ts";').join("\n");
  await build({
    configFile: false,
    logLevel: "error",
    resolve: {
      conditions: ["node"],
      mainFields: ["module", "jsnext:main", "jsnext"],
      alias: { "@shared": path.resolve("src/shared") },
    },
    plugins: [
      {
        name: "page-sources",
        resolveId(id) {
          if (id === path.resolve("page-sources.ts")) return path.resolve("page-sources.ts");
        },
        load(id) {
          if (id === path.resolve("page-sources.ts")) return entry;
        },
      },
    ],
    build: {
      outDir: "out/stage",
      lib: {
        entry: path.resolve("page-sources.ts"),
        fileName: () => "assets.cjs",
        formats: ["cjs"],
      },
      rollupOptions: {
        external: [...builtinModules, /^node:/, "node-av", "playwright", /^wasm-webp/],
      },
    },
  });
  const api = createRequire(import.meta.url)(path.resolve("out/stage/assets.cjs"));
  await mkdir(runtime, { recursive: true });
  const save = (name, data) => writeFile(path.join(runtime, name), data);
  const manifest = JSON.parse(await readFile("cli/automedia.json", "utf8"));
  manifest.usage += `

Authoring with MCP
  Connect a client to automedia mcp over stdio. Call tools/list for schemas.
  Start with create_composition and create_block, then list_files. Give the
  composition a kind: image, film or sound, and the project it belongs to.
  To edit a block, pass the etag from read_file as expectedEtag to write_file.
  For music, use create_music_block and edit its pattern.js. Check the
  project with validate. Use start_export and poll get_export with the
  returned jobId until terminal is true.`;
  const create = manifest.tools.tools.find((t) => t.name === "create_composition");
  create.description =
    "Create a composition and its documents. Say in kind what it is meant to be, and in project what it belongs to. Unless using an example, call create_block next for HTML, CSS and JavaScript files.";
  const kind = {
    type: "string",
    enum: ["image", "film", "sound"],
    description:
      "What it is meant to be: an image (one picture, shown without a time bar), a film, or only sound. Without it, Automedia guesses.",
  };
  create.inputSchema.properties.kind = kind;
  create.inputSchema.properties.project = {
    type: "string",
    maxLength: 64,
    description:
      "The project it belongs to, by name: what the person is working on, such as a game or a product. list_projects has the names. A new name makes a new project. Left out, it goes where its name says, or to the project you last named from the folder you work in.",
  };
  const settings = manifest.tools.tools.find((t) => t.name === "update_settings");
  settings.description =
    "Update composition name, kind, size, fps, or background. Duration follows the last clip out point.";
  settings.inputSchema.properties.kind = kind;
  manifest.tools.tools.find((t) => t.name === "validate").description =
    "Load the composition in headless Chromium, seek to the start of every clip once its fonts load, and report issues: uncaught errors, rejected promises and failed resources. Issues with blocksExport false are most likely mistakes, though nothing failed: a name that a renderer isn't given, a script that no page loads, a page larger than the composition.";
  settings.inputSchema.properties.background.description =
    "transparent, or a colour such as #101014.";
  const out = manifest.tools.tools.find((t) => t.name === "start_export");
  out.inputSchema.properties.format.description =
    "MP4 and WebM need even dimensions. WebM keeps what is see-through. MP4 can't: see background.";
  out.inputSchema.properties.background = {
    type: "string",
    pattern: "^#[0-9a-fA-F]{6}$",
    description:
      "MP4 only: the colour where a see-through composition has nothing, such as #ffffff. Without it, black. The composition stays as it is.",
  };
  const list = manifest.tools.tools.find((t) => t.name === "list_compositions");
  list.description =
    "List compositions in sidebar order. Each row includes a lease when another agent claimed it. A large library is a long list: pass limit for a page of it, with total and next, and next as after for the page that follows.";
  list.inputSchema.properties = {
    limit: {
      type: "integer",
      minimum: 1,
      maximum: 500,
      description: "How many of them. Without it, all.",
    },
    after: {
      type: "string",
      pattern: "^[a-z0-9]+(?:-[a-z0-9]+)*$",
      description: "The next of the page before.",
    },
  };
  manifest.tools.tools.find((t) => t.name === "get_export").description =
    "Poll an export job until terminal is true: then nothing more happens to it. While a GIF, WebP, MP4, or WebM job is capturing, frame counts the frames captured of frames. A completed job includes contentUrl, path when start_export was given one, and in checked what was found when the finished file was read back: frames expected and found, seconds, and whether its sound can be heard. Read warning there.";
  manifest.tools.tools.push(
    ...JSON.parse(await readFile("command/project-tools.json", "utf8")),
    ...JSON.parse(await readFile("command/remark-tools.json", "utf8")),
  );
  manifest.usage += `

What the person says
  A person looks at compositions in Automedia's window, and says there what to
  change. Ask with remark_wait, make the change, and tell them what you did
  with remark_answer. Give the same holder name as in claim_composition.`;
  await writeFile(path.join(dest, "automedia.json"), JSON.stringify(manifest));
  await save("catalog.json", JSON.stringify(api.runtimeCatalog));
  await save("types.json", JSON.stringify({ types: api.getRuntimeTypes() }));
  await save("examples.json", JSON.stringify(api.listExamples()));
  await save(
    "head.html",
    '<script type="importmap">' +
      api.importMapJson() +
      "</script><style>" +
      api.baseStyleSource +
      '</style><script src="/runtime/assets/@tailwindcss/browser/dist/index.global.js"></script><script>' +
      api.controllerSource +
      "</script>",
  );
  await save(
    "page.html",
    api
      .compositorHtml(
        { width: "%WIDTH%", height: "%HEIGHT%", background: "%BACKGROUND%" },
        { tracks: [] },
      )
      .replace('id="stack"></div>', 'id="stack">%LAYERS%</div>'),
  );
  const storeSource = await readFile("src/engine/store.ts", "utf8");
  const block = storeSource.match(/const defaultHtml = `([\s\S]*?)`;/);
  if (!block) throw Error("Missing block template");
  await save("block.html", block[1]);
  await save("music.html", api.musicRuntimeHtml("%TITLE%"));
  await save("music.css", api.musicRuntimeCss);
  await save("music.js", api.musicRuntimeJs);
  await save("pattern.js", api.defaultMusicPattern);
  await save("offline.js", api.musicRenderSource("%DURATION%", "%GAIN%", 48000));
  for (const [name, root] of Object.entries(api.runtimeAssetRoots())) {
    const target = path.join(runtime, "assets", name);
    const folders = name === "three" ? ["build", "examples/jsm"] : ["dist"];
    for (const folder of folders)
      await cp(path.join(root, folder), path.join(target, folder), {
        recursive: true,
        filter: (file) => !/\.(map|d\.ts)$/.test(file),
      });
    for (const notice of await readdir(root)) {
      if (/^(licen[cs]e|copying|notice)/i.test(notice))
        await cp(path.join(root, notice), path.join(target, notice), { recursive: true });
    }
  }
  const store = new api.CompositionStore(temp);
  for (const { id } of api.listExamples()) {
    const doc = await api.writeExample(store, id);
    const root = store.compositionDir(doc.id);
    const target = path.join(runtime, "examples", id);
    await mkdir(target, { recursive: true });
    // Replace the example's random local IDs in names and documents.
    const media = await store.getMedia(doc.id);
    const ids = new Map([[doc.id, "example"]]);
    for (const [i, track] of media.tracks.entries()) {
      if (/^t[0-9a-f]{12}$/.test(track.id)) ids.set(track.id, "t" + i);
      if (["block", "music"].includes(track.kind)) ids.set(track.asset, "clip" + i);
    }
    const clean = (s) => {
      for (const [from, to] of ids) s = s.replaceAll(from, to);
      return s;
    };
    for (const rel of await store.listFiles(doc.id)) {
      const file = path.join(target, clean(rel));
      await mkdir(path.dirname(file), { recursive: true });
      const data = await readFile(path.join(root, rel));
      if (rel === "composition.json") {
        const { version: _v, id: _i, name, createdAt: _c, updatedAt: _u, ...settings } = doc;
        await writeFile(file, JSON.stringify({ name, ...settings }));
      } else
        await writeFile(file, /\.(json|js|html|css)$/.test(rel) ? clean(data.toString()) : data);
    }
  }
  await stageExamples(runtime);
} finally {
  await rm(temp, { recursive: true, force: true });
}
