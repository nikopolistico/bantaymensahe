"""Web page (NiceGUI). It calls the same check and feedback functions as the REST API."""
from nicegui import run, ui

from . import main as api

T = {
    "ceb": {"here": "Makita dinhi ang resulta sa pagsusi.", "lead": "I-paste ang kadudahang mensahe aron masusi kung scam ba.", "label": "Mensahe", "ph": "Pananglitan: Congrats! Nakadaog ka og P50,000. I-click ang link...", "paste": "I-paste", "go": "Susiha", "empty": "I-paste una ang mensahe.", "error": "Wala masusi ang mensahe. Siguroha nga konektado ka sa Wi-Fi ug sulayi pag-usab.", "signs": "Mga timailhan nga nakit-an", "chance": "Posibilidad nga scam", "ask": "Sakto ba ang resulta?", "yes": "Oo", "no": "Dili", "thanks": "Salamat sa imong feedback.", "again": "Susiha ang lain nga mensahe", "privacy": "Ang imong pangalan, numero, ug link tangtangon una sa dili pa i-save ang mensahe."},
    "tl": {"here": "Makikita rito ang resulta ng pagsusuri.", "lead": "I-paste ang kahina-hinalang mensahe para masuri kung scam.", "label": "Mensahe", "ph": "Halimbawa: Congrats! Nanalo ka ng P50,000. I-click ang link...", "paste": "I-paste", "go": "Suriin", "empty": "I-paste muna ang mensahe.", "error": "Hindi nasuri ang mensahe. Tiyaking nakakonekta ka sa Wi-Fi at subukan muli.", "signs": "Mga palatandaang nakita", "chance": "Posibilidad na scam", "ask": "Tama ba ang resulta?", "yes": "Oo", "no": "Hindi", "thanks": "Salamat sa iyong feedback.", "again": "Suriin ang ibang mensahe", "privacy": "Tatanggalin muna ang iyong pangalan, numero, at link bago i-save ang mensahe."},
    "en": {"here": "The result will show here.", "lead": "Paste a suspicious message to check if it is a scam.", "label": "Message", "ph": "Example: Congrats! You won P50,000. Click the link...", "paste": "Paste", "go": "Check", "empty": "Paste a message first.", "error": "The message could not be checked. Make sure you are on the Wi-Fi and try again.", "signs": "Warning signs found", "chance": "Chance it is a scam", "ask": "Is this result correct?", "yes": "Yes", "no": "No", "thanks": "Thank you for your feedback.", "again": "Check another message", "privacy": "Your name, numbers, and links are removed before the message is saved."},
}
SHIELD = '<path d="M12 3 4 6v6c0 4.5 3.4 8.3 8 9 4.6-.7 8-4.5 8-9V6l-8-3Z"/>'
ICONS = {"scam": SHIELD + '<path d="m9.5 9.5 5 5m0-5-5 5"/>', "suspicious": '<path d="M12 3 2 20h20L12 3Z"/><path d="M12 10v4m0 3h.01"/>', "safe": SHIELD + '<path d="m8.5 12 2.5 2.5 4.5-5"/>'}
BAND = {"scam": "bg-[#fce8ea] text-[#b3192a]", "suspicious": "bg-[#fff1dc] text-[#9a5200]", "safe": "bg-[#e1f3e9] text-[#0c6b45]"}
BAR = {"scam": "#b3192a", "suspicious": "#9a5200", "safe": "#0c6b45"}
INK, LINE = "#14231f", "#c9d3cf"
BTN2 = f"min-h-12 flex-1 rounded-2xl border border-[{LINE}] bg-white px-4 font-semibold text-[{INK}]"

HEAD = """<meta name="theme-color" content="#eef2f0">
<style>
@font-face { font-family: "Atkinson Hyperlegible Next"; src: url("/static/atkinson.woff2") format("woff2"); font-weight: 200 800; font-display: swap; }
body, .q-field__native, .q-btn { font-family: "Atkinson Hyperlegible Next", system-ui, sans-serif; }
body { background: #eef2f0; color: #14231f; }
.q-btn { text-transform: none; letter-spacing: 0; }
.bubble:focus-within { outline: 2px solid #14231f; outline-offset: 2px; border-color: #14231f; }
@keyframes stamp { from { opacity: 0; transform: scale(1.06); } to { opacity: 1; transform: scale(1); } }
@media (prefers-reduced-motion: no-preference) { .stamp { animation: stamp 250ms ease-out; } }
</style>"""


def svg(paths: str, size: str) -> str:
    return f'<svg class="{size} shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>'


def attach(app):
    @ui.page("/")
    async def index():
        ui.add_head_html(HEAD)
        state = {"lang": "ceb"}
        t = lambda: T[state["lang"]]  # noqa: E731

        with ui.column().classes("mx-auto w-full max-w-5xl gap-0 px-1 pt-2 pb-16"):
            with ui.row().classes("w-full flex-wrap items-center justify-between gap-3"):
                ui.html(f'<p class="flex items-center gap-2 text-xl font-bold tracking-tight">{svg(ICONS["safe"], "size-7")}BantayMensahe</p>')
                langs = ui.toggle({"ceb": "Cebuano", "tl": "Tagalog", "en": "English"}, value="ceb", on_change=lambda e: set_lang(e.value)) \
                    .props('rounded unelevated no-caps color=white text-color=dark toggle-color=dark toggle-text-color=white aria-label="Pinulongan"') \
                    .classes(f"border border-[{LINE}] p-1 font-semibold")

            # two columns on wide screens: form left, result right; phones stack form first
            with ui.element("div").classes("mt-8 grid w-full grid-cols-1 gap-8 md:grid-cols-2 md:gap-10"):
                with ui.column().classes("w-full gap-0"):
                    lead = ui.label().classes("max-w-[22ch] text-[1.75rem] leading-tight font-bold").props("role=heading aria-level=1")

                    with ui.row().classes("mt-6 w-full items-end justify-between"):
                        label = ui.label().classes("text-base font-semibold")
                        paste = ui.button(on_click=lambda: do_paste(), color=None).props("unelevated rounded").classes(f"border border-[{LINE}] bg-white px-4 text-sm font-semibold text-[{INK}]")
                        paste.visible = False
                    # styled as a received text bubble: the thing people already know from their phone
                    with ui.element("div").classes(f"bubble mt-2 w-full rounded-3xl rounded-bl-md border border-[{LINE}] bg-white px-5 py-2"):
                        msg = ui.textarea().props('borderless autogrow maxlength=2000 input-class="text-lg leading-relaxed" input-style="min-height:8.5rem"').classes("w-full")
                    hint = ui.label().classes("mt-2 min-h-6 text-sm font-semibold text-[#b3192a]").props("role=status aria-live=polite")
                    go = ui.button(on_click=lambda: do_check(), color=None).props("unelevated size=lg") \
                        .classes(f"mt-1 min-h-14 w-full rounded-2xl bg-[{INK}] text-lg font-bold text-white")

                    privacy = ui.label().classes("mt-8 text-sm leading-relaxed text-[#4f5f5a]")
                out = ui.column().classes("w-full gap-0 self-start md:sticky md:top-6").props("aria-live=polite")

        def set_lang(lang):
            state["lang"] = lang
            ui.run_javascript(f'document.documentElement.lang = "{lang}"')
            lead.text, label.text, paste.text, go.text, privacy.text = t()["lead"], t()["label"], t()["paste"], t()["go"], t()["privacy"]
            msg.props(f'placeholder="{t()["ph"]}" aria-label="{t()["label"]}"')
            hint.text = ""
            empty()  # an old result would stay in the previous language

        async def do_paste():
            try:
                msg.value = ((await ui.clipboard.read()) or "")[:2000]
                hint.text = ""
            except Exception:
                pass  # browser refused clipboard access; the user can still paste by hand
            msg.run_method("focus")

        async def do_check():
            text = (msg.value or "").strip()
            if not text:
                hint.text = t()["empty"]
                msg.run_method("focus")
                return
            hint.text = ""
            go.props("loading")
            try:
                d = await run.io_bound(api.check, api.CheckIn(text=text, lang=state["lang"]))
            except Exception:
                hint.text = t()["error"]
                return
            finally:
                go.props(remove="loading")
            show(d)

        def show(d):
            out.clear()
            v, pct = d["verdict"], round(d["confidence"] * 100)
            with out, ui.element("div").classes(f"w-full overflow-hidden rounded-3xl border border-[{LINE}] bg-white"):
                band = ui.element("div").classes(f"stamp flex items-start gap-4 px-5 py-6 outline-none {BAND[v]}").props("tabindex=-1")
                with band:
                    ui.html(svg(ICONS[v], "size-10"))
                    with ui.element("div").classes("flex-1"):
                        ui.label(d["message"]).classes("text-2xl leading-tight font-bold").props("role=heading aria-level=2")
                        ui.label(f'{t()["chance"]}: {pct}%').classes("mt-3 text-sm font-semibold")
                        ui.html(f'<div class="mt-1.5 h-2 rounded-full bg-white/70" aria-hidden="true"><div class="h-2 rounded-full" style="width:{pct}%;background:{BAR[v]}"></div></div>')
                with ui.column().classes("w-full gap-6 px-5 py-6"):
                    if d["indicators"]:
                        with ui.column().classes("w-full gap-4"):
                            ui.label(t()["signs"]).classes("text-base font-bold").props("role=heading aria-level=3")
                            with ui.element("ul").classes("w-full space-y-4"):
                                for i in d["indicators"]:
                                    with ui.element("li").classes(f"border-l-2 border-[{LINE}] pl-4"):
                                        ui.label(i["name"]).classes("font-bold")
                                        ui.label(i["advice"]).classes("mt-1 leading-relaxed opacity-85")
                    ui.label(d["disclaimer"]).classes("text-sm leading-relaxed text-[#4f5f5a]")
                    with ui.column().classes("w-full gap-3") as fb:
                        ui.label(t()["ask"]).classes("font-bold")
                        with ui.row().classes("w-full flex-nowrap gap-3"):
                            for ok in (True, False):
                                ui.button(t()["yes"] if ok else t()["no"], on_click=lambda ok=ok: send_feedback(fb, d["result_id"], ok), color=None).props("unelevated").classes(BTN2)
                    ui.button(t()["again"], on_click=reset, color=None).props("unelevated").classes(f"{BTN2} w-full")
            ui.run_javascript(f"getHtmlElement({band.id}).focus()")

        async def send_feedback(fb, result_id, ok):
            try:
                await run.io_bound(api.feedback, api.FeedbackIn(result_id=result_id, is_correct=ok))
            except Exception:
                return
            fb.clear()
            with fb:
                ui.label(t()["thanks"]).classes("font-semibold text-[#0c6b45]")

        def empty():
            out.clear()
            with out, ui.element("div").classes(f"flex min-h-80 w-full flex-col items-center justify-center gap-3 rounded-3xl border-2 border-dashed border-[{LINE}] p-8 text-center text-[#4f5f5a] max-md:hidden"):
                ui.html(svg(SHIELD, "size-10 opacity-60"))
                ui.label(t()["here"]).classes("max-w-[24ch] text-base")

        def reset():
            empty()
            msg.value = ""
            msg.run_method("focus")

        set_lang("ceb")
        await ui.context.client.connected()
        paste.visible = await ui.run_javascript("!!(navigator.clipboard && navigator.clipboard.readText)")

    ui.run_with(app, title="BantayMensahe", favicon="🛡️", show_welcome_message=False)
