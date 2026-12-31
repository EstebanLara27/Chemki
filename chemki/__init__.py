import json
from base64 import b64encode
from html import escape
from pathlib import Path
 
from anki.lang import current_lang
from anki.utils import strip_html
from aqt import gui_hooks, mw
from PyQt6.QtWebEngineCore import QWebEngineSettings
from aqt.qt import QDialog, QEvent, QFileDialog, QObject, Qt, QVBoxLayout
from aqt.utils import showWarning, tooltip
from aqt.webview import AnkiWebView
 
ADDON = mw.addonManager.addonFromModule(__name__)
WEB = f"/_addons/{ADDON}/web"
mw.addonManager.setWebExports(__name__, r"web/.*")  # served by Anki itself
 
LANG_DIR = Path(__file__).parent / "lang"

# Every Chemki note type and field carries a hidden "chemki" tag, so both can be
# renamed, and note types cloned, without the add-on losing track of them.
KINDS = {
    "build": ["question", "stimulus", "drawing", "instructions"],
    "name": ["question", "stimulus", "answer", "instructions"],
}
def texts():
    """All wording in the chosen language, with English filling any gaps."""
    choice = (mw.addonManager.getConfig(__name__) or {}).get("language", "auto")
    if choice == "auto":
        choice = current_lang
    code = choice.replace("_", "-").split("-")[0].lower()
    words = json.loads((LANG_DIR / "en.json").read_text(encoding="utf-8"))
    path = LANG_DIR / f"{code}.json"
    if path.exists():
        words.update(json.loads(path.read_text(encoding="utf-8")))
    return words


def script_texts():
    safe = json.dumps(texts()).replace("</", "<\\/")
    return f"window.chemkiText = {safe};"


# Sizes: change these, then run install.sh and restart Anki.
TEXT_SIZE = "22px"       # question, instructions, labels
DRAWING_SCALE = 2.2      # rendered structures; 1 is the original size
LINE_GAP = "12px"        # vertical space between all items on a card
EDITOR_HEIGHT = "60vh"   # share of the window height (never below 720px)
 
# Border around the editor while it is selected ("transparent" hides it).
FOCUS_LIGHT = "#2f8f7a"
FOCUS_DARK = "#3d5a66"

CSS = f""".card {{
  font-family: arial;
  font-size: {TEXT_SIZE};
  text-align: center;
  --drawing-scale: {DRAWING_SCALE};
}}

.row, .chem, hr#answer {{ margin: {LINE_GAP} 0; }}
.chem svg {{ display: block; margin: 0 auto; }}
.chem:empty, .row:empty {{ display: none; }}

#editor {{
  width: 75%;
  margin: {LINE_GAP} auto;
  height: {EDITOR_HEIGHT};
  min-height: 720px;
  text-align: left;
}}

#editor canvas:focus {{ outline: 2px solid {FOCUS_LIGHT}; outline-offset: -2px; }}
.card.nightMode #editor canvas:focus {{ outline-color: {FOCUS_DARK}; }}
"""
 
converters = set()  # hidden web views converting imported files
popup_web = None  # the pop-up editor's web view while it is open
answer = ""  # the student's drawing for the card on screen
editor_focused = False
 
 
class KeysToEditor(QObject):
    """While the editor is in use, no Anki shortcut may take a key press."""
 
    def eventFilter(self, widget, event):
        # Qt asks the focused widget first; accepting means "this key is mine".
        if (
            event.type() == QEvent.Type.ShortcutOverride
            and (
                (editor_focused and widget in (mw.web, mw.web.focusProxy()))
                or (popup_web and widget in (popup_web, popup_web.focusProxy()))
            )
        ):
            event.accept()
            return True
        return False
 
 
keys_to_editor = KeysToEditor(mw)
mw.app.installEventFilter(keys_to_editor)
 
 
def on_state_change(new_state, old_state):
    global editor_focused
    editor_focused = False
    allow_clipboard(False)
 
 
def allow_clipboard(allowed):
    """The editor's copy and paste hang unless the web view permits them."""
    attribute = QWebEngineSettings.WebAttribute
    for name in (attribute.JavascriptCanAccessClipboard, attribute.JavascriptCanPaste):
        mw.web.settings().setAttribute(name, allowed)


def on_card_will_show(text, card, kind):
    global answer, editor_focused
    editor_focused = False
    note_kind = card.note_type().get("chemki")
    # only while an editor is on screen, so other cards cannot read the clipboard
    allow_clipboard(kind == "reviewQuestion" and note_kind == "build")
    if note_kind not in KINDS:
        return text
    if kind.endswith("Question"):
        answer = ""
    text = text.replace("%%STUDENT%%", escape(answer))
    return text + (
        f"<script>{script_texts()}"
        f'import("{WEB}/card.js").then(m => m.showCard());</script>'
    )


def on_js_message(handled, message, context):
    global answer, editor_focused
    if message.startswith("reshiki:submit:"):
        answer = message.removeprefix("reshiki:submit:").strip()
    elif message == "reshiki:show":
        if mw.state == "review" and mw.reviewer.state == "question":
            mw.reviewer._showAnswer()
    elif message.startswith("reshiki:keys:"):
        editor_focused = message.endswith("off")  # "off": Anki keys off
    else:
        return handled
    return (True, None)
 
 
def chem(content):
    return f'<div class="chem"><template>{content}</template></div>'
 
 
EDITOR = (
    '<div id="editor"></div>'
    '<div id="status" class="row"></div>'
)
 
 
def row(content):
    return f'<div class="row">{content}</div>'


def templates(kind, field, words):
    """Front and back. `field` maps each role to the note type's field name."""
    ref = lambda role: "{{%s}}" % field[role] if role in field else ""
    label = lambda key: row(f"<b>{words[key]}</b>")
    head = row(f"<b>{ref('question')}</b>") + row(f"<em>{ref('instructions')}</em>")
    front = head + chem(ref("stimulus"))
    if kind == "build":
        return front + EDITOR, (
            head + label("correct_answer") + chem(ref("drawing"))
            + "<hr id=answer>" + label("provided_answer") + chem("%%STUDENT%%")
        )
    return front, "{{FrontSide}}<hr id=answer>" + label("answer") + row(ref("answer"))


def create_note_type(mm, kind, words):
    model = mm.new(words[f"note_{kind}"])
    model["chemki"] = kind
    for role in KINDS[kind]:
        field = mm.new_field(words[f"field_{role}"])
        field["chemki"] = role
        mm.add_field(model, field)
    mm.add_template(model, mm.new_template("Card 1"))
    front, back = templates(kind, field_names(model), words)
    model["tmpls"][0].update(qfmt=front, afmt=back)
    model["css"] = CSS
    mm.add(model)


def field_names(model):
    return {f["chemki"]: f["name"] for f in model["flds"] if f.get("chemki")}


def setup_note_types(col):
    mm, words = col.models, texts()
    found = set()
    for entry in mm.all_names_and_ids():
        model = mm.get(entry.id)
        kind = model.get("chemki")
        if kind not in KINDS:
            continue
        found.add(kind)
        front, back = templates(kind, field_names(model), words)
        template = model["tmpls"][0]
        if (template["qfmt"], template["afmt"], model["css"]) != (front, back, CSS):
            template.update(qfmt=front, afmt=back)
            model["css"] = CSS
            mm.update_dict(model)
    for kind in KINDS:
        if kind not in found:
            create_note_type(mm, kind, words)


def import_structure(editor):
    """Read a structure file into the focused field, converted to rsk."""
    index, note = editor.currentField, editor.note
    if index is None:
        tooltip(texts()["click_field"])
        return
    words = texts()
    filepath, _ = QFileDialog.getOpenFileName(
        editor.parentWindow,
        words["import_title"],
        "",
        f"{words['file_filter']} (*.rsk *.cdx *.cdxml *.mol *.rxn *.json);;{words['all_files']} (*)",
    )
    if not filepath:
        return
    path = Path(filepath)
    try:
        data = b64encode(path.read_bytes()).decode()
    except OSError as error:
        showWarning(f"{words['read_failed']} {error}", parent=editor.parentWindow)
        return
    extension = path.suffix.lower().lstrip(".")

    def fill(rsk):
        if editor.note is note:  # still on the same note
            note.fields[index] = escape(rsk, quote=False)
            editor.loadNoteKeepingFocus()

    def failed(message):
        showWarning(f"{words['import_failed']} {message}", parent=editor.parentWindow)

    editor.call_after_note_saved(
        lambda: convert_to_rsk(data, extension, fill, failed), keepFocus=True
    )


def convert_to_rsk(data, extension, done, failed):
    """Run ReShiki's converter in a hidden web view of our own.

    Anki's editor page forbids WebAssembly, so it cannot run there."""
    web = AnkiWebView()
    converters.add(web)  # keep it alive until it answers

    def on_message(message):
        if not message.startswith("reshiki:converted:"):
            return
        result = json.loads(message.removeprefix("reshiki:converted:"))
        converters.discard(web)
        web.cleanup()
        web.deleteLater()
        if "error" in result:
            failed(result["error"])
        else:
            done(result["rsk"])

    web.set_bridge_command(on_message, web)
    web.stdHtml(
        f'<script>{script_texts()}import("{module_url()}")'
        f".then(m => m.toRsk({json.dumps(data)}, {json.dumps(extension)}))"
        '.then(rsk => pycmd("reshiki:converted:" + JSON.stringify({rsk})))'
        '.catch(e => pycmd("reshiki:converted:" + JSON.stringify({error: e.message})))'
        "</script>",
        context=web,
    )


def module_url():
    return f"{mw.serverURL()}{WEB.lstrip('/')}/reshiki.js"


class DrawingDialog(QDialog):
    def keyPressEvent(self, event):
        if event.key() != Qt.Key.Key_Escape:  # Esc belongs to the editor
            super().keyPressEvent(event)


DRAWING_PAGE = """
<style>#editor { position: fixed; inset: 0; text-align: left; }</style>
<div id="editor"></div>
<script>
import("%(module)s").then(async ({ openEditor }) => {
  const element = document.getElementById("editor");
  element.textContent = "";
  const editor = await openEditor(element, %(source)s);
  let queue = Promise.resolve();
  editor.onChange(() => (queue = queue.then(async () =>
    pycmd("reshiki:draft:" + (await editor.getDrawing())))));
}).catch((e) => (document.getElementById("editor").textContent =
  window.chemkiText.editor_failed + " " + e.message));
</script>
"""


def draw_structure(editor):
    """Edit the focused field in a pop-up; closing it writes the field."""
    index, note = editor.currentField, editor.note
    if index is None:
        tooltip(texts()["click_field"])
        return

    def show():
        global popup_web
        drawing = None  # stays None until something is edited
        dialog = DrawingDialog(editor.parentWindow)
        dialog.setWindowTitle(texts()["window_title"])
        dialog.resize(1200, 820)
        web = popup_web = AnkiWebView(parent=dialog)
        attribute = QWebEngineSettings.WebAttribute
        web.settings().setAttribute(attribute.JavascriptCanAccessClipboard, True)
        web.settings().setAttribute(attribute.JavascriptCanPaste, True)

        def on_message(message):
            nonlocal drawing
            if message.startswith("reshiki:draft:"):
                drawing = message.removeprefix("reshiki:draft:")

        def on_close(_):
            global popup_web
            popup_web = None
            web.cleanup()
            if drawing is not None and editor.note is note:
                note.fields[index] = escape(drawing, quote=False)
                editor.loadNoteKeepingFocus()

        web.set_bridge_command(on_message, dialog)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(web)
        source = strip_html(note.fields[index])
        # "</" must not appear inside the page's script block
        page = f"<script>{script_texts()}</script>" + DRAWING_PAGE % {"module": module_url(), "source": json.dumps(source).replace("</", "<\\/")}
        web.stdHtml(page, context=dialog)
        dialog.finished.connect(on_close)
        dialog.open()

    editor.call_after_note_saved(show, keepFocus=True)


def add_import_button(buttons, editor):
    words = texts()
    for cmd, func, key in (
        ("chemki_draw", draw_structure, "draw"),
        ("chemki_import", import_structure, "import"),
    ):
        buttons.append(
            editor.addButton(
                icon=None,
                cmd=cmd,
                func=func,
                tip=words[f"{key}_tip"],
                label=words[f"{key}_button"],
            )
        )


gui_hooks.card_will_show.append(on_card_will_show)
gui_hooks.webview_did_receive_js_message.append(on_js_message)
gui_hooks.state_will_change.append(on_state_change)
gui_hooks.collection_did_load.append(setup_note_types)
gui_hooks.editor_did_init_buttons.append(add_import_button)
# apply a new language to the cards as soon as the settings are saved
mw.addonManager.setConfigUpdatedAction(__name__, lambda _: mw.col and setup_note_types(mw.col))
