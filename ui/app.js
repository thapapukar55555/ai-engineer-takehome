"use strict";
const form = document.querySelector("#chat-form");
const input = document.querySelector("#question");
const send = document.querySelector("#send");
const clear = document.querySelector("#clear");
const messages = document.querySelector("#messages");
const welcome = document.querySelector("#welcome");
const notice = document.querySelector("#notice");
const scroller = document.querySelector("#scroll");
let config = null, history = [], busy = false;

function element(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}
function scrollDown() { scroller.scrollTo({top: scroller.scrollHeight, behavior: "smooth"}); }
function message(role, text) {
  const row = element("article", `message ${role}`);
  if (role !== "user") row.append(element("span", "avatar", "p."));
  const bubble = element("div", "bubble");
  if (role !== "user") bubble.append(element("p", "speaker", "PULSE FRONT DESK"));
  bubble.append(element("p", "reply", text));
  row.append(bubble); messages.append(row); scrollDown();
  return row;
}
function diagnostics(row, result) {
  const detail = element("details", "details");
  const sources = result.sources || [];
  detail.append(element("summary", "", sources.length ? `Sources & reply details · ${new Set(sources.map(s => s.doc_id)).size} document(s)` : "Reply details"));
  const body = element("div", "detail-body");
  const fields = Object.entries(result.lead_fields || {}).filter(([,v]) => v !== null);
  body.append(element("p", "", "Details from this message: " + (fields.map(([k,v]) => `${k.replaceAll("_", " ")}: ${v}`).join(" · ") || "none")));
  body.append(element("p", "", `${result.api_calls} API request(s)${result.api_calls === 0 ? " · local answer" : ""}${result.mock && result.api_calls ? " · simulated" : ""} · ${Number(result.latency_s).toFixed(2)} s · ${result.tokens === null ? "token usage unavailable" : `${result.tokens} tokens`}`));
  body.append(element("p", "", `Status: ${result.status} · Language mode: ${result.language_mode}${result.route ? ` · Route: ${result.route}` : ""}`));
  body.append(element("p", "", `Configured model: ${config.model} (${config.provider})`));
  if (result.validation_error) body.append(element("p", "", `A draft was withheld: ${result.validation_error}`));
  for (const source of sources) {
    const item = element("details", "source");
    item.append(element("summary", "", source.doc_id));
    item.append(element("pre", "", source.quote)); body.append(item);
  }
  detail.append(body); row.querySelector(".bubble").append(detail);
}
function setBusy(value) {
  busy = value; send.disabled = value || !config; input.disabled = value || !config;
  clear.disabled = value;
  document.querySelectorAll("[data-question]").forEach(b => b.disabled = value || !config);
  send.textContent = value ? "Thinking…" : "Send message";
}
function resize() { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 150) + "px"; }
form.addEventListener("submit", async event => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text || busy || !config) return;
  welcome.hidden = true;
  message("user", text); input.value = ""; resize(); setBusy(true);
  const pending = message("bot", "Checking the knowledge base…");
  pending.querySelector(".reply").classList.add("loading");
  try {
    const response = await fetch("/api/chat", {method:"POST", headers:{"Content-Type":"application/json", "X-Chat-Token":config.token}, body:JSON.stringify({message:text, history})});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "The reply could not be completed.");
    pending.querySelector(".reply").textContent = result.reply;
    diagnostics(pending, result);
    history = [...history, {role:"customer", text:Array.from(text).slice(0,1200).join("")},
      {role:"bot", text:Array.from(result.reply).slice(0,1200).join("")}].slice(-8);
    notice.textContent = config.mock ? "Offline preview · AI replies are placeholders; local rules still work." : "";
  } catch (error) {
    pending.classList.add("error");
    pending.querySelector(".reply").textContent = error.message;
    input.value = text; resize();
  } finally {
    pending.querySelector(".reply").classList.remove("loading");
    setBusy(false); input.focus(); scrollDown();
  }
});
input.addEventListener("input", resize);
input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {event.preventDefault(); form.requestSubmit();}
});
document.querySelectorAll("[data-question]").forEach(button => button.addEventListener("click", () => {
  if (busy || !config) return;
  input.value = button.dataset.question; resize(); form.requestSubmit();
}));
clear.addEventListener("click", () => {
  if (busy) return;
  history = []; messages.replaceChildren(); welcome.hidden = false; input.value = ""; resize();
  notice.textContent = config?.mock ? "Offline preview · AI replies are placeholders; local rules still work." : "";
  scroller.scrollTop = 0; input.focus();
});
async function connect() {
  try {
    const response = await fetch("/api/config");
    if (!response.ok) throw new Error("Cannot connect to the local engine. Reload this page.");
    config = await response.json();
    notice.textContent = config.mock ? "Offline preview · AI replies are placeholders; local rules still work." : "";
    notice.className = config.mock ? "notice mock" : "notice";
    document.querySelector("#mode").textContent = config.mock ? "OFFLINE / MOCK" : `LIVE · ${config.provider.toUpperCase()}`;
    document.querySelector("#privacy").textContent = config.mock ? "No model requests. Chat stays in memory; refreshing clears it." : `Questions and recent context are sent to ${config.provider === "groq" ? "Groq" : "OpenRouter"}. No transcript is saved by this app.`;
    setBusy(false);
  } catch (error) {notice.textContent = error.message; notice.className = "notice error"; setBusy(false);}
}
setBusy(false); connect();
