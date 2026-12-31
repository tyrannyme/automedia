// node command/stage-examples.mjs [out/native]: puts what a person can begin with into a build. The window shows
// these in "New"; agents find them first in list_examples. stage-runtime.mjs calls it for a whole build.
import { cp, mkdir, readFile, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const home = path.join(path.dirname(fileURLToPath(import.meta.url)), "examples");

export async function stageExamples(runtime) {
  const shown = JSON.parse(await readFile(path.join(home, "list.json"), "utf8"));
  const listed = path.join(runtime, "examples.json");
  const others = JSON.parse(await readFile(listed, "utf8")).filter(
    (x) => !shown.some((s) => s.id === x.id),
  );
  await writeFile(listed, JSON.stringify([...shown, ...others]));
  const strips = path.join(runtime, "strips");
  await rm(strips, { recursive: true, force: true });
  await mkdir(strips);
  await cp(path.join(home, "list.json"), path.join(strips, "list.json"));
  for (const { id } of shown) {
    const to = path.join(runtime, "examples", id);
    await rm(to, { recursive: true, force: true });
    await cp(path.join(home, id), to, { recursive: true });
    await cp(path.join(home, `${id}.jpg`), path.join(strips, `${id}.jpg`));
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url))
  await stageExamples(path.join(path.resolve(process.argv[2] || "out/native"), "runtime"));
