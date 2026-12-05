// Runs the hackbrief Python package in Pyodide, off the main thread.
importScripts("https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js");
let ready = null;

let cfg = { url: "", key: "", model: "" };
function syncChat(messagesJson, toolsJson) {
  // Synchronous XHR is allowed in workers; the Python agent loop expects a blocking call.
  if (!cfg.url || !cfg.key) return JSON.stringify({ _error: "no model endpoint and key set" });
  const body = { model: cfg.model, messages: JSON.parse(messagesJson), temperature: 0 };
  const tools = JSON.parse(toolsJson);
  if (tools) body.tools = tools;
  for (let attempt = 0; attempt < 3; attempt++) {
    const x = new XMLHttpRequest();
    x.open("POST", cfg.url, false);
    x.setRequestHeader("Content-Type", "application/json");
    x.setRequestHeader("Authorization", "Bearer " + cfg.key);
    try { x.send(JSON.stringify(body)); } catch (e) { continue; }
    if (x.status === 200) {
      const d = JSON.parse(x.responseText);
      const m = d.choices[0].message; m._model = d.model || cfg.model;
      return JSON.stringify(m);
    }
    if (![429, 500, 502, 503, 504].includes(x.status)) return JSON.stringify({ _error: "HTTP " + x.status });
  }
  return JSON.stringify({ _error: "model unavailable" });
}
self.syncChat = syncChat;

async function boot() {
  postMessage({ type: "status", text: "Loading Python (about 8 MB, once)..." });
  const py = await loadPyodide();
  await py.loadPackage("tzdata");
  const names = (await (await fetch("py/files.txt")).text()).trim().split("\n");
  py.FS.mkdirTree("/home/pyodide/hackbrief");
  for (const n of names) {
    const src = await (await fetch("py/hackbrief/" + n)).text();
    py.FS.writeFile("/home/pyodide/hackbrief/" + n, src);
  }
  py.runPython(`
import sys, json
sys.path.insert(0, "/home/pyodide")
from js import syncChat
from hackbrief import agent, report
from hackbrief.llm import LLMError

def web_chat(messages, tools=None):
    msg = json.loads(syncChat(json.dumps(messages), json.dumps(tools)))
    if "_error" in msg:
        raise LLMError(msg["_error"])
    return msg

def run(text, tz, use_model):
    title = text.strip().splitlines()[0][:120] if text.strip() else ""
    b = agent.brief(text, title, "", tz, use_model=use_model, chat_fn=web_chat)
    return json.dumps({"brief": b.to_dict(), "report": report.text_report(b),
                       "checklist": report.checklist(b), "ics": report.ics(b)})
`);
  postMessage({ type: "status", text: "Ready." });
  return py;
}

onmessage = async (e) => {
  try {
    ready = ready || boot();
    const py = await ready;
    if (e.data.type !== "run") return;
    cfg = e.data.cfg || cfg;
    postMessage({ type: "status", text: e.data.useModel ? "Reading the page with the model and tools..." : "Reading the page with rules..." });
    const run = py.globals.get("run");
    const out = run(e.data.text, e.data.tz, e.data.useModel);
    postMessage({ type: "result", data: JSON.parse(out) });
  } catch (err) {
    postMessage({ type: "error", text: String(err) });
  }
};
