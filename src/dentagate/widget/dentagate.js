/*!
 * Dentagate widget v0.1.0 — embeddable intraoral photo quality gate.
 *
 * Script mode (your site already has a Firebase ID token):
 *
 *   <script src="https://YOUR-GATE-HOST/widget.js"></script>
 *   <div id="dentagate"></div>
 *   <script>
 *     Dentagate.mount("#dentagate", {
 *       apiBase: "https://YOUR-GATE-HOST",
 *       getToken: async () => await firebase.auth().currentUser.getIdToken()
 *     });
 *   </script>
 *
 * Iframe mode (no token handling; the gate page handles sign-in itself):
 *
 *   <script src="https://YOUR-GATE-HOST/widget.js"></script>
 *   <div id="dentagate"></div>
 *   <script>Dentagate.embed("#dentagate", { src: "https://YOUR-GATE-HOST/embed" });</script>
 */
(function (global) {
  "use strict";

  var VERSION = "0.1.0";
  var CSS_ID = "dentagate-widget-css";

  var CSS = `
.dg-card{--dg-bg:#ffffff;--dg-fg:#0f172a;--dg-sub:#64748b;--dg-line:#e2e8f0;--dg-brand:#0f766e;--dg-brand2:#0891b2;
  box-sizing:border-box;max-width:560px;width:100%;font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;
  color:var(--dg-fg);background:var(--dg-bg);border:1px solid var(--dg-line);border-radius:18px;
  box-shadow:0 18px 40px rgba(15,23,42,.08);overflow:hidden}
.dg-card *{box-sizing:border-box}
.dg-head{display:flex;align-items:center;gap:10px;padding:16px 18px;border-bottom:1px solid var(--dg-line);
  background:linear-gradient(135deg,rgba(15,118,110,.08),rgba(8,145,178,.08))}
.dg-logo{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;color:#fff;font-weight:800;
  background:linear-gradient(135deg,var(--dg-brand),var(--dg-brand2));font-size:15px}
.dg-head h3{margin:0;font-size:15px;font-weight:700;letter-spacing:-.01em}
.dg-head p{margin:1px 0 0;font-size:11.5px;color:var(--dg-sub)}
.dg-body{padding:16px 18px 18px}
.dg-drop{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;text-align:center;
  padding:26px 16px;border:1.5px dashed #cbd5e1;border-radius:14px;cursor:pointer;background:#f8fafc;transition:.15s}
.dg-drop:hover,.dg-drop.dg-over{border-color:var(--dg-brand);background:#f0fdfa}
.dg-drop b{font-size:13.5px}
.dg-drop span{font-size:11.5px;color:var(--dg-sub);line-height:1.4}
.dg-drop input{display:none}
.dg-preview{display:none;margin-top:12px;border-radius:12px;overflow:hidden;border:1px solid var(--dg-line);position:relative}
.dg-preview img{display:block;width:100%;max-height:240px;object-fit:contain;background:#0b1220}
.dg-status{display:none;margin-top:12px;font-size:12.5px;color:var(--dg-sub);align-items:center;gap:8px}
.dg-status.dg-show{display:flex}
.dg-spin{width:14px;height:14px;border:2px solid #cbd5e1;border-top-color:var(--dg-brand);border-radius:50%;
  animation:dg-spin .8s linear infinite}
@keyframes dg-spin{to{transform:rotate(360deg)}}
.dg-result{display:none;margin-top:14px;border-radius:14px;border:1px solid var(--dg-line);padding:14px;background:#f8fafc}
.dg-result.dg-show{display:block}
.dg-result.dg-ok{border-color:#99f6e4;background:#f0fdfa}
.dg-result.dg-no{border-color:#fecdd3;background:#fff1f2}
.dg-verdict{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--dg-brand)}
.dg-no .dg-verdict{color:#be123c}
.dg-grade{display:flex;align-items:baseline;gap:8px;margin:6px 0 2px}
.dg-grade b{font-size:26px;letter-spacing:-.02em}
.dg-grade span{font-size:13px;color:var(--dg-sub)}
.dg-msg{margin:6px 0 0;font-size:12.5px;line-height:1.5}
.dg-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.dg-chip{font-size:11px;padding:4px 8px;border-radius:999px;background:#ffe4e6;color:#9f1239;font-weight:600}
.dg-advice{margin-top:10px;padding:11px 12px;border-radius:11px;background:#fff;border:1px solid var(--dg-line);
  font-size:12.5px;line-height:1.5}
.dg-advice small{display:block;margin-top:6px;color:var(--dg-sub);font-size:10.5px}
.dg-bars{display:grid;gap:4px;margin-top:10px}
.dg-bar{display:grid;grid-template-columns:56px 1fr 38px;gap:8px;align-items:center;font-size:10.5px;color:var(--dg-sub)}
.dg-bar i{display:block;height:5px;border-radius:999px;background:#e2e8f0;overflow:hidden;font-style:normal}
.dg-bar i b{display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,var(--dg-brand),var(--dg-brand2))}
.dg-bar em{font-style:normal;text-align:right;font-variant-numeric:tabular-nums}
.dg-foot{margin-top:10px;font-size:10.5px;color:var(--dg-sub);line-height:1.4}
.dg-btn{margin-top:12px;width:100%;padding:10px 12px;border:0;border-radius:11px;cursor:pointer;color:#fff;font-weight:700;
  font-size:13px;background:linear-gradient(135deg,var(--dg-brand),var(--dg-brand2))}
.dg-btn:disabled{opacity:.6;cursor:wait}
`;

  function injectCss() {
    if (document.getElementById(CSS_ID)) return;
    var style = document.createElement("style");
    style.id = CSS_ID;
    style.textContent = CSS;
    document.head.appendChild(style);
  }

  function resolve(target) {
    if (typeof target === "string") {
      var node = document.querySelector(target);
      if (!node) throw new Error("Dentagate: target not found: " + target);
      return node;
    }
    if (!target) throw new Error("Dentagate: target element is required");
    return target;
  }

  function h(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }

  function mount(target, options) {
    injectCss();
    var opts = Object.assign({ apiBase: "", title: "Dentagate", subtitle: "Intraoral photo quality check",
      maxMB: 10, onResult: null }, options || {});
    var root = resolve(target);
    root.innerHTML = "";

    var card = h("div", "dg-card");
    var head = h("div", "dg-head");
    var logo = h("div", "dg-logo", "D");
    var headText = h("div");
    headText.appendChild(h("h3", null, opts.title));
    headText.appendChild(h("p", null, opts.subtitle));
    head.appendChild(logo);
    head.appendChild(headText);

    var body = h("div", "dg-body");
    var drop = h("label", "dg-drop");
    var input = document.createElement("input");
    input.type = "file";
    input.accept = "image/*";
    input.setAttribute("capture", "environment");
    drop.appendChild(h("b", null, "Take or choose a photo"));
    drop.appendChild(h("span", null, "Open mouth and teeth, filling the frame. JPG or PNG, up to " + opts.maxMB + " MB."));
    drop.appendChild(input);

    var preview = h("div", "dg-preview");
    var img = document.createElement("img");
    img.alt = "Selected photo";
    preview.appendChild(img);

    var status = h("div", "dg-status");
    var spin = h("div", "dg-spin");
    var statusText = h("span", null, "");
    status.appendChild(spin);
    status.appendChild(statusText);

    var result = h("div", "dg-result");
    var again = h("button", "dg-btn", "Check another photo");
    again.type = "button";
    again.style.display = "none";

    var foot = h("div", "dg-foot", "Research prototype · not a medical device · results are not a diagnosis");

    body.appendChild(drop);
    body.appendChild(preview);
    body.appendChild(status);
    body.appendChild(result);
    body.appendChild(again);
    body.appendChild(foot);
    card.appendChild(head);
    card.appendChild(body);
    root.appendChild(card);

    var busy = false;

    function setStatus(text) {
      statusText.textContent = text || "";
      status.classList.toggle("dg-show", !!text);
    }

    function reset() {
      input.value = "";
      preview.style.display = "none";
      img.removeAttribute("src");
      result.className = "dg-result";
      result.innerHTML = "";
      again.style.display = "none";
      setStatus("");
      drop.style.display = "";
    }

    function renderRejected(data) {
      result.className = "dg-result dg-show dg-no";
      result.appendChild(h("div", "dg-verdict", "Not accepted"));
      var chips = h("div", "dg-chips");
      (data.reasons || []).forEach(function (r) {
        var label = { no_teeth: "No teeth/gums", blur: "Blurry", lighting: "Lighting", alignment: "Framing" }[r] || r;
        chips.appendChild(h("span", "dg-chip", label));
      });
      result.appendChild(chips);
      result.appendChild(h("p", "dg-msg", data.message || "Please retake the photo."));
    }

    function renderAccepted(data) {
      var g = data.grade;
      result.className = "dg-result dg-show dg-ok";
      result.appendChild(h("div", "dg-verdict", "Accepted"));
      if (!g) {
        result.appendChild(h("p", "dg-msg", "The photo passed the quality check. Grading is not enabled on this server."));
        return;
      }
      var grade = h("div", "dg-grade");
      grade.appendChild(h("b", null, "MGI " + g.mgi));
      grade.appendChild(h("span", null, g.label || ""));
      result.appendChild(grade);
      if (g.advice) {
        var advice = h("div", "dg-advice");
        advice.appendChild(document.createTextNode(g.advice));
        if (g.advice_note) advice.appendChild(h("small", null, g.advice_note));
        result.appendChild(advice);
      }
      if (g.probs && g.probs.length) {
        var bars = h("div", "dg-bars");
        g.probs.forEach(function (p, i) {
          var row = h("div", "dg-bar");
          row.appendChild(h("span", null, "MGI " + i));
          var track = h("i");
          var fill = h("b");
          fill.style.width = Math.max(0, Math.min(100, p * 100)).toFixed(1) + "%";
          track.appendChild(fill);
          row.appendChild(track);
          row.appendChild(h("em", null, Math.round(p * 100) + "%"));
          bars.appendChild(row);
        });
        result.appendChild(bars);
      }
    }

    async function token() {
      if (typeof opts.getToken === "function") return await opts.getToken();
      if (typeof opts.token === "string") return opts.token;
      return null;
    }

    async function send(file) {
      busy = true;
      again.style.display = "none";
      result.className = "dg-result";
      setStatus("Checking photo…");
      try {
        var form = new FormData();
        form.append("file", file, file.name || "photo.jpg");
        var headers = {};
        var t = await token();
        if (t) headers.Authorization = "Bearer " + t;
        var res = await fetch((opts.apiBase || "") + "/api/check", {
          method: "POST", body: form, headers: headers, credentials: "same-origin"
        });
        var data = await res.json().catch(function () { return {}; });
        if (!res.ok) throw new Error(data.error || data.detail || ("HTTP " + res.status));
        if (data.accepted) renderAccepted(data); else renderRejected(data);
        again.style.display = "block";
        if (typeof opts.onResult === "function") opts.onResult(data);
        if (data.accepted && typeof opts.onAccepted === "function") {
          // Forward the original file to your own pipeline after the gate passes.
          try { opts.onAccepted(file, data); } catch (e) { if (window.console) console.error(e); }
        }
      } catch (err) {
        result.className = "dg-result dg-show dg-no";
        result.appendChild(h("div", "dg-verdict", "Error"));
        result.appendChild(h("p", "dg-msg", (err && err.message) ? err.message : String(err)));
        again.style.display = "block";
      } finally {
        setStatus("");
        busy = false;
      }
    }

    function handleFile(file) {
      if (!file || busy) return;
      if (!/^image\//.test(file.type || "")) { setStatus("Please choose an image file."); return; }
      if (file.size > opts.maxMB * 1024 * 1024) { setStatus("Photo is larger than " + opts.maxMB + " MB."); return; }
      img.src = URL.createObjectURL(file);
      preview.style.display = "block";
      drop.style.display = "none";
      send(file);
    }

    input.addEventListener("change", function () { handleFile(input.files && input.files[0]); });
    ["dragenter", "dragover"].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("dg-over"); });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("dg-over"); });
    });
    drop.addEventListener("drop", function (e) {
      var file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      handleFile(file);
    });
    again.addEventListener("click", reset);

    return { element: card, reset: reset, check: function (file) { handleFile(file); } };
  }

  async function gate(file, options) {
    var opts = Object.assign({ apiBase: "", token: null, getToken: null }, options || {});
    if (!file) throw new Error("Dentagate: a File or Blob is required");
    var form = new FormData();
    form.append("file", file, file.name || "photo.jpg");
    var headers = {};
    var t = typeof opts.getToken === "function" ? await opts.getToken() : opts.token;
    if (t) headers.Authorization = "Bearer " + t;
    var res = await fetch((opts.apiBase || "") + "/api/gate", {
      method: "POST", body: form, headers: headers, credentials: "same-origin"
    });
    var data = await res.json().catch(function () { return {}; });
    if (!res.ok) throw new Error(data.error || data.detail || ("HTTP " + res.status));
    return data;
  }

  function embed(target, options) {    var opts = Object.assign({ src: "/embed", height: 720, title: "Dentagate" }, options || {});
    var root = resolve(target);
    root.innerHTML = "";
    var frame = document.createElement("iframe");
    frame.src = opts.src;
    frame.title = opts.title;
    frame.loading = "lazy";
    frame.style.width = "100%";
    frame.style.height = (typeof opts.height === "number" ? opts.height + "px" : opts.height);
    frame.style.border = "0";
    frame.style.borderRadius = "18px";
    frame.style.boxShadow = "0 18px 40px rgba(15,23,42,.08)";
    frame.style.background = "#fff";
    frame.allow = "camera; clipboard-write";
    root.appendChild(frame);
    return frame;
  }

  global.Dentagate = { version: VERSION, mount: mount, embed: embed, gate: gate };
})(typeof window !== "undefined" ? window : this);
