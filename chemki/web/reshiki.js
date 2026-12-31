// Everything that knows about ReShiki lives here. Swap editors by rewriting this file.
const chem = () => import("./vendor/headless/src/index.js");
const theme = () => (/night_?mode/i.test(document.body.className) ? "dark" : "light");

// A field may hold rsk (JSON), InChI, reaction SMILES or SMILES.
function parse(source) {
  const data = source.replace(/\u00a0/g, " ").trim(); // Anki adds &nbsp;
  if (data.startsWith("{")) return [data, "rsk"];
  if (data.startsWith("InChI=")) return [data, "inchi"];
  if (!data.includes(">")) return [data, "smiles"];
  return [data.endsWith(">") ? data + "*" : data, "rsmi"]; // no product yet
}

// Turn an imported file (base64 bytes) into compact rsk text.
export async function toRsk(base64, extension) {
  const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  const format = extension === "json" ? "rsk" : extension;
  const data = format === "cdx" ? bytes : new TextDecoder().decode(bytes);
  const rsk = format === "rsk" ? data : await (await chem()).convert(data, format, "rsk");
  return JSON.stringify(JSON.parse(rsk));
}

export async function render(el, source) {
  if (!source.trim()) return void (el.textContent = "");
  try {
    const [data, format] = parse(source);
    el.innerHTML = await (await chem()).renderSvg(data, format, { theme: theme() });
    const svg = el.querySelector("svg");
    const scale = parseFloat(getComputedStyle(el).getPropertyValue("--drawing-scale")) || 1;
    svg.style.width = `${svg.width.baseVal.value * scale}px`;
    svg.style.maxWidth = "100%"; // never wider than the card
    svg.style.height = "auto";
  } catch (e) {
    el.textContent = `${window.chemkiText?.draw_failed ?? ""} ${e.message}`;
  }
}

async function hasGraphics() {
  if (document.createElement("canvas").getContext("webgl2")) return true;
  return Boolean(await navigator.gpu?.requestAdapter().catch(() => null));
}

// ReShiki keeps unsaved drawings as recovery drafts and offers them at the next
// start. Cards don't need that, so delete the drafts (settings are kept).
async function clearDrafts() {
  const names = (await indexedDB.databases()).map((d) => d.name);
  if (!names.includes("reshiki")) return; // opening it would create it empty
  await new Promise((resolve) => {
    const open = indexedDB.open("reshiki");
    open.onerror = resolve;
    open.onsuccess = () => {
      const db = open.result;
      const done = () => (db.close(), resolve());
      if (!db.objectStoreNames.contains("files")) return done();
      const tx = db.transaction("files", "readwrite");
      tx.objectStore("files").delete(IDBKeyRange.bound("recovery/", "recovery/\uffff"));
      tx.oncomplete = tx.onerror = tx.onabort = done;
    };
  });
}

export async function openEditor(element, source = "") {
  // Check first: a failed start leaves the page unable to start another editor.
  if (!(await hasGraphics())) {
    throw new Error(window.chemkiText?.no_graphics);
  }
  await clearDrafts();
  const { mount } = await import("./vendor/editor/src/editor.js");
  const options = { theme: theme() };
  if (source.trim()) [options.data, options.format] = parse(source);
  const editor = await mount(element, options);
  return {
    // The drawing as compact rsk, keeping its layout and style; "" if empty.
    getDrawing: async () => {
      const drawing = JSON.parse(await editor.save("rsk"));
      const parts = ["atoms", "arrows", "annotations", "graphics"];
      return parts.some((key) => drawing[key]?.length) ? JSON.stringify(drawing) : "";
    },
    onChange: (callback) => editor.onChange(callback),
    destroy: () => editor.destroy(),
  };
}
