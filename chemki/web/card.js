import { render, openEditor } from "./reshiki.js";

const source = (el) => el?.querySelector("template")?.content.textContent ?? "";
let editor = null;
let queue = Promise.resolve(); // one card at a time: a page holds one editor
let saved = Promise.resolve(); // the latest automatic submission

// Space inside the editor saves the drawing, then shows the answer.
document.addEventListener("keydown", (e) => {
  if (e.code !== "Space" || !e.target.closest?.("#editor")) return;
  e.preventDefault();
  e.stopPropagation();
  if (!e.repeat) saved.then(() => pycmd("reshiki:show"));
}, true);

// Anki's review shortcuts would swallow keys typed into the editor.
document.addEventListener("pointerdown", (e) => {
  if (!document.getElementById("editor")) return;
  pycmd(e.target.closest("#editor") ? "reshiki:keys:off" : "reshiki:keys:on");
}, true);

export function showCard() {
  queue = queue.then(show).catch((e) => console.error(e));
}

async function show() {
  editor?.destroy();
  editor = null;
  // Already drawn containers have no <template>: a second run must leave them be.
  const pending = [...document.querySelectorAll(".chem")].filter((el) => el.querySelector("template"));
  await Promise.all(pending.map((el) => render(el, source(el))));
  await startEditor();
}

async function startEditor() {
  const element = document.getElementById("editor");
  if (!element) return;
  const status = document.getElementById("status");
  try {
    status.textContent = window.chemkiText.loading;
    const current = (editor = await openEditor(element, ""));
    status.textContent = "";
    current.onChange(() => (saved = saved.then(() => submit(current, status))));
  } catch (e) {
    status.textContent = window.chemkiText.editor_failed + " " + e.message;
  }
}

async function submit(current, status) {
  if (current !== editor) return; // the card has changed
  let drawing = "";
  try {
    drawing = await current.getDrawing();
  } catch (e) {
    status.textContent = window.chemkiText.not_saved + " " + e.message;
    return;
  }
  if (current !== editor) return;
  pycmd("reshiki:submit:" + drawing);
  status.textContent = drawing ? window.chemkiText.saved : "";
}
