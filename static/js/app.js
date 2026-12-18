/* FullConvert — toutes les conversions se font dans le navigateur.
   Le serveur Django n'est appelé que pour autoriser et compter (quota). */
(() => {
  "use strict";
  const root = document.getElementById("converter");
  if (!root) return;

  const $ = (id) => document.getElementById(id);
  const V = root.dataset;
  const csrf = root.querySelector("[name=csrfmiddlewaretoken]").value;
  const ext = (f) => (f.name.includes(".") ? f.name.split(".").pop() : "").toLowerCase();
  const base = (f) => f.name.replace(/\.[^.]+$/, "") || "fichier";
  const abs = (u) => new URL(u, location.href).href;
  const mb = (n) => n / 1024 / 1024;
  const fmt = (n) => (n < 1024 * 1024 ? Math.max(1, Math.round(n / 1024)) + " Ko" : mb(n).toFixed(1) + " Mo");

  // ---------- chargement paresseux des bibliothèques ----------
  const loaded = {};
  const load = (url) =>
    (loaded[url] ||= new Promise((res, rej) => {
      const s = document.createElement("script");
      s.src = url;
      s.onload = res;
      s.onerror = () => rej(new Error("Impossible de charger un module de conversion. Vérifiez votre connexion."));
      document.head.appendChild(s);
    }));

  // ---------- formats ----------
  const IMG = ["jpg", "jpeg", "png", "webp", "bmp", "gif", "heic", "heif", "svg", "avif"];
  const VIDEO = ["mp4", "mov", "webm", "mkv", "avi", "m4v", "3gp", "flv", "wmv", "mpeg", "mpg"];
  const AUDIO = ["mp3", "wav", "ogg", "m4a", "flac", "aac", "opus", "wma", "amr"];
  const SHEET = ["xlsx", "xls", "ods", "csv", "tsv"];
  const TEXT = ["txt", "md", "html", "htm"];
  const UNSUPPORTED = {
    pptx: "Les présentations PowerPoint ne sont pas encore prises en charge.",
    ppt: "Les présentations PowerPoint ne sont pas encore prises en charge.",
    doc: "L'ancien format Word (.doc) n'est pas pris en charge : enregistrez-le en .docx.",
  };

  function category(e) {
    if (IMG.includes(e)) return "image";
    if (e === "pdf") return "pdf";
    if (e === "docx" || SHEET.includes(e) || TEXT.includes(e)) return "office";
    if (VIDEO.includes(e) || AUDIO.includes(e)) return "media";
    return null;
  }

  function targetsFor(files) {
    const e = ext(files[0]);
    const many = files.length > 1;
    const not = (list) => list.filter((t) => t.v !== e && !(e === "jpeg" && t.v === "jpg"));
    if (IMG.includes(e)) {
      const t = not([
        { v: "jpg", l: "JPG" }, { v: "png", l: "PNG" }, { v: "webp", l: "WEBP" },
        { v: "pdf", l: many ? "PDF (un fichier par image)" : "PDF" },
      ]);
      if (many) t.push({ v: "pdf-merge", l: "Un seul PDF avec toutes les images", merge: true });
      return t;
    }
    if (e === "pdf") {
      if (many) return [{ v: "pdf-merge", l: "Fusionner en un seul PDF", merge: true }];
      return [
        { v: "png", l: "Images PNG (une par page)" }, { v: "jpg", l: "Images JPG (une par page)" },
        { v: "txt", l: "Texte (.txt)" }, { v: "pdf-split", l: "Découper : un PDF par page" },
      ];
    }
    if (e === "docx") return [{ v: "pdf", l: "PDF" }, { v: "html", l: "Page web (.html)" }, { v: "txt", l: "Texte (.txt)" }];
    if (SHEET.includes(e))
      return not([
        { v: "xlsx", l: "Excel (.xlsx)" }, { v: "ods", l: "OpenDocument (.ods)" }, { v: "csv", l: "CSV" },
        { v: "json", l: "JSON" }, { v: "html", l: "Tableau HTML" }, { v: "pdf", l: "PDF" },
      ]);
    if (TEXT.includes(e)) {
      const t = [{ v: "pdf", l: "PDF" }];
      if (e === "html" || e === "htm") t.push({ v: "txt", l: "Texte (.txt)" });
      else t.push({ v: "html", l: "Page web (.html)" });
      return t;
    }
    if (VIDEO.includes(e))
      return not([
        { v: "mp4", l: "Vidéo MP4" }, { v: "webm", l: "Vidéo WEBM" }, { v: "gif", l: "GIF animé (10 premières secondes)" },
        { v: "mp3", l: "Son seul en MP3" }, { v: "wav", l: "Son seul en WAV" },
      ]);
    if (AUDIO.includes(e))
      return not([
        { v: "mp3", l: "MP3" }, { v: "wav", l: "WAV" }, { v: "ogg", l: "OGG" }, { v: "m4a", l: "M4A" }, { v: "flac", l: "FLAC" },
      ]);
    return [];
  }

  // ---------- état et interface ----------
  let files = [];
  let outputs = [];
  let preferred = []; // formats proposés en premier par l'outil choisi dans le catalogue
  const drop = $("drop"), input = $("file"), sel = $("target");

  function showError(msg) { $("error").hidden = !msg; $("error").innerHTML = msg || ""; }
  function setProgress(p, text) {
    $("progress").hidden = p === null;
    if (p !== null) { $("bar").style.width = Math.round(p * 100) + "%"; $("status").textContent = text || ""; }
  }
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function setFiles(list) {
    clearResults();
    showError("");
    files = Array.from(list || []);
    if (!files.length) return reset();
    const e0 = ext(files[0]);
    if (UNSUPPORTED[e0]) { reset(); return showError(UNSUPPORTED[e0]); }
    const cats = new Set(files.map((f) => category(ext(f))));
    if (cats.has(null)) { reset(); return showError("Format non reconnu : " + esc(files.find((f) => !category(ext(f))).name)); }
    if (cats.size > 1 || (files.length > 1 && new Set(files.map((f) => category(ext(f)) === "office" ? ext(f) : category(ext(f)))).size > 1)) {
      reset(); return showError("Déposez des fichiers d'un même type à la fois.");
    }
    $("files").innerHTML = files.map((f) => `<div class="file"><span>${esc(f.name)}</span><span>${fmt(f.size)}</span></div>`).join("");
    $("files").hidden = false;
    const t = targetsFor(files);
    sel.innerHTML = t.map((o) => `<option value="${o.v}"${o.merge ? " data-merge=1" : ""}>${esc(o.l)}</option>`).join("");
    // Outil choisi dans le catalogue : présélectionner le premier format compatible.
    const wanted = preferred.find((v) => t.some((o) => o.v === v));
    if (wanted) sel.value = wanted;
    $("controls").hidden = false;
  }
  function clearResults() {
    outputs.forEach((o) => o.url && URL.revokeObjectURL(o.url));
    outputs = [];
    $("results").innerHTML = "";
  }
  function reset() {
    files = []; input.value = "";
    $("files").hidden = true; $("controls").hidden = true;
    setProgress(null); clearResults();
  }

  input.addEventListener("change", () => setFiles(input.files));
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("is-over"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("is-over"); }));
  drop.addEventListener("drop", (e) => setFiles(e.dataTransfer.files));
  $("reset").addEventListener("click", () => { reset(); showError(""); });
  $("go").addEventListener("click", run);

  // ---------- autorisation (quota côté serveur) ----------
  async function authorize(cat, target, merge) {
    const r = await fetch(V.authorizeUrl, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
      body: JSON.stringify({
        category: cat,
        source: ext(files[0]),
        target,
        size_mb: Math.max(...files.map((f) => mb(f.size))),
        files: merge ? 1 : files.length,
      }),
    });
    let data = {};
    try { data = await r.json(); } catch (_) { /* réponse non JSON */ }
    if (data.usage) updateQuota(data.usage);
    if (!r.ok || !data.ok) {
      const msg = data.error || "Le service est momentanément indisponible.";
      throw new Error(msg + (r.status === 403 ? ' <a href="/tarifs/">Voir les formules</a>' : ""));
    }
  }
  function updateQuota(u) {
    $("quota").textContent = (u.daily === null
      ? "Formule Pro · conversions illimitées"
      : `${u.remaining} conversion${u.remaining > 1 ? "s" : ""} restante${u.remaining > 1 ? "s" : ""} aujourd'hui sur ${u.daily}`) + ` · ${u.max_mb} Mo max par fichier`;
  }

  async function run() {
    if (!files.length) return;
    const target = sel.value;
    const merge = !!sel.selectedOptions[0]?.dataset.merge;
    const cat = category(ext(files[0]));
    clearResults(); showError("");
    $("go").disabled = true;
    try {
      setProgress(0.02, "Vérification…");
      await authorize(cat, target, merge);
      const res = await convert(cat, target);
      showResults(res);
      setProgress(1, "Terminé ✔");
    } catch (err) {
      console.error(err);
      setProgress(null);
      showError(err && err.message ? err.message : "La conversion a échoué.");
    } finally {
      $("go").disabled = false;
    }
  }

  function showResults(list) {
    outputs = list.map((o) => ({ ...o, url: URL.createObjectURL(o.blob) }));
    let html = outputs.map((o) => `<div class="result"><span>${esc(o.name)} · ${fmt(o.blob.size)}</span><a href="${o.url}" download="${esc(o.name)}">Télécharger</a></div>`).join("");
    if (outputs.length > 1) html += `<button class="btn" type="button" id="zipall">Tout télécharger (ZIP)</button>`;
    $("results").innerHTML = html;
    const z = $("zipall");
    if (z) z.addEventListener("click", async () => {
      z.disabled = true;
      await load(V.vJszip);
      const zip = new JSZip();
      outputs.forEach((o) => zip.file(o.name, o.blob));
      const blob = await zip.generateAsync({ type: "blob" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = "conversions.zip"; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 10000);
      z.disabled = false;
    });
  }

  // ---------- aiguillage ----------
  async function convert(cat, target) {
    if (cat === "image") return convertImages(target);
    if (cat === "pdf") return convertPdf(target);
    if (cat === "office") return convertOffice(target);
    if (cat === "media") return convertMedia(target);
    throw new Error("Conversion non prise en charge.");
  }
  const step = (i, n, label) => setProgress(0.05 + 0.9 * (i / n), `${label} ${i + 1}/${n}…`);

  // ---------- images ----------
  async function loadImage(f) {
    let blob = f;
    const e = ext(f);
    if (e === "heic" || e === "heif") {
      await load(V.vHeic);
      blob = await heic2any({ blob: f, toType: "image/png" });
      if (Array.isArray(blob)) blob = blob[0];
    }
    const url = URL.createObjectURL(blob);
    const img = new Image();
    try {
      await new Promise((res, rej) => { img.onload = res; img.onerror = () => rej(new Error("Image illisible : " + f.name)); img.src = url; });
    } finally { setTimeout(() => URL.revokeObjectURL(url), 0); }
    return img;
  }
  async function imageBlob(f, mime) {
    const img = await loadImage(f);
    const c = document.createElement("canvas");
    c.width = img.naturalWidth || 1024; c.height = img.naturalHeight || 1024;
    const ctx = c.getContext("2d");
    if (mime === "image/jpeg") { ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height); }
    ctx.drawImage(img, 0, 0, c.width, c.height);
    const blob = await new Promise((r) => c.toBlob(r, mime, 0.92));
    if (!blob || blob.type !== mime) throw new Error("Votre navigateur ne sait pas créer ce format. Essayez Chrome ou Firefox.");
    return { blob, width: c.width, height: c.height };
  }
  async function imagesToPdf(list) {
    await load(V.vPdflib);
    const doc = await PDFLib.PDFDocument.create();
    for (let i = 0; i < list.length; i++) {
      step(i, list.length, "Image");
      const { blob, width, height } = await imageBlob(list[i], "image/jpeg");
      const jpg = await doc.embedJpg(await blob.arrayBuffer());
      const page = doc.addPage([width * 0.75, height * 0.75]);
      page.drawImage(jpg, { x: 0, y: 0, width: width * 0.75, height: height * 0.75 });
    }
    return new Blob([await doc.save()], { type: "application/pdf" });
  }
  async function convertImages(target) {
    if (target === "pdf-merge") return [{ name: base(files[0]) + "-images.pdf", blob: await imagesToPdf(files) }];
    const out = [];
    for (let i = 0; i < files.length; i++) {
      step(i, files.length, "Image");
      if (target === "pdf") out.push({ name: base(files[i]) + ".pdf", blob: await imagesToPdf([files[i]]) });
      else {
        const mime = { jpg: "image/jpeg", png: "image/png", webp: "image/webp" }[target];
        out.push({ name: `${base(files[i])}.${target}`, blob: (await imageBlob(files[i], mime)).blob });
      }
    }
    return out;
  }

  // ---------- PDF ----------
  async function pdfjs() {
    await load(V.vPdfjs);
    pdfjsLib.GlobalWorkerOptions.workerSrc = V.vPdfjsWorker;
    return pdfjsLib;
  }
  async function convertPdf(target) {
    if (target === "pdf-merge") {
      await load(V.vPdflib);
      const outDoc = await PDFLib.PDFDocument.create();
      for (let i = 0; i < files.length; i++) {
        step(i, files.length, "PDF");
        const src = await PDFLib.PDFDocument.load(await files[i].arrayBuffer(), { ignoreEncryption: true });
        (await outDoc.copyPages(src, src.getPageIndices())).forEach((p) => outDoc.addPage(p));
      }
      return [{ name: base(files[0]) + "-fusion.pdf", blob: new Blob([await outDoc.save()], { type: "application/pdf" }) }];
    }
    const f = files[0];
    if (target === "pdf-split") {
      await load(V.vPdflib);
      const src = await PDFLib.PDFDocument.load(await f.arrayBuffer(), { ignoreEncryption: true });
      const n = src.getPageCount(), out = [];
      for (let i = 0; i < n; i++) {
        step(i, n, "Page");
        const d = await PDFLib.PDFDocument.create();
        const [p] = await d.copyPages(src, [i]);
        d.addPage(p);
        out.push({ name: `${base(f)}-page-${String(i + 1).padStart(3, "0")}.pdf`, blob: new Blob([await d.save()], { type: "application/pdf" }) });
      }
      return out;
    }
    const lib = await pdfjs();
    let doc;
    try { doc = await lib.getDocument({ data: new Uint8Array(await f.arrayBuffer()) }).promise; }
    catch (e) { throw new Error(e && e.name === "PasswordException" ? "Ce PDF est protégé par un mot de passe." : "PDF illisible ou endommagé."); }
    if (target === "txt") {
      let text = "";
      for (let i = 1; i <= doc.numPages; i++) {
        step(i - 1, doc.numPages, "Page");
        const tc = await (await doc.getPage(i)).getTextContent();
        text += tc.items.map((it) => it.str + (it.hasEOL ? "\n" : "")).join("") + "\n\n";
      }
      if (!text.trim()) throw new Error("Aucun texte trouvé : ce PDF est probablement une image scannée.");
      return [{ name: base(f) + ".txt", blob: new Blob([text], { type: "text/plain;charset=utf-8" }) }];
    }
    const mime = target === "png" ? "image/png" : "image/jpeg", out = [];
    for (let i = 1; i <= doc.numPages; i++) {
      step(i - 1, doc.numPages, "Page");
      const page = await doc.getPage(i);
      const vp = page.getViewport({ scale: 2 });
      const c = document.createElement("canvas");
      c.width = Math.floor(vp.width); c.height = Math.floor(vp.height);
      const ctx = c.getContext("2d");
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
      await page.render({ canvasContext: ctx, viewport: vp }).promise;
      const blob = await new Promise((r) => c.toBlob(r, mime, 0.92));
      out.push({ name: `${base(f)}-page-${String(i).padStart(3, "0")}.${target}`, blob });
      c.width = c.height = 0;
    }
    return out;
  }

  // ---------- bureautique ----------
  function sanitize(html) {
    const d = new DOMParser().parseFromString(html, "text/html");
    d.querySelectorAll("script,iframe,object,embed,link,meta,base,form").forEach((n) => n.remove());
    d.querySelectorAll("*").forEach((n) => {
      for (const a of Array.from(n.attributes)) {
        const v = a.value.trim().toLowerCase();
        if (a.name.startsWith("on") || ((a.name === "href" || a.name === "src") && v.startsWith("javascript:"))) n.removeAttribute(a.name);
      }
    });
    const styles = Array.from(d.querySelectorAll("style")).map((s) => s.outerHTML).join("");
    return styles + d.body.innerHTML;
  }
  const DOC_CSS = "body{font:12pt/1.5 Georgia,serif;color:#111}table{border-collapse:collapse;width:100%;margin:8px 0}td,th{border:1px solid #bbb;padding:4px 6px;font:10pt Arial,sans-serif;text-align:left}th{background:#f1f1f1}img{max-width:100%}h1,h2,h3{font-family:Arial,sans-serif}pre{white-space:pre-wrap;font:10.5pt/1.45 Consolas,monospace}";
  const wrapHtml = (title, body) => `<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>${esc(title)}</title><style>${DOC_CSS}</style></head><body>${body}</body></html>`;

  async function htmlToPdf(bodyHtml, landscape) {
    await load(V.vHtml2pdf);
    const holder = document.createElement("div");
    holder.style.cssText = "position:fixed;left:-10000px;top:0;";
    const el = document.createElement("div");
    el.style.cssText = `width:${landscape ? 1050 : 720}px;background:#fff;padding:8px;`;
    el.innerHTML = `<style>${DOC_CSS.replace(/body\{/, ".pdfdoc{")}</style><div class="pdfdoc">${sanitize(bodyHtml)}</div>`;
    holder.appendChild(el);
    document.body.appendChild(holder);
    try {
      return await html2pdf().set({
        margin: 10,
        image: { type: "jpeg", quality: 0.95 },
        html2canvas: { scale: 2, useCORS: true, backgroundColor: "#fff" },
        jsPDF: { unit: "mm", format: "a4", orientation: landscape ? "landscape" : "portrait" },
        pagebreak: { mode: ["css", "legacy"], avoid: ["tr", "img"] },
      }).from(el).outputPdf("blob");
    } finally { holder.remove(); }
  }

  function markdown(md) {
    const inline = (s) => esc(s)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\*([^*]+)\*/g, "<em>$1</em>")
      .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2">$1</a>');
    let html = "", list = null, code = false, para = [];
    const flush = () => { if (para.length) { html += `<p>${inline(para.join(" "))}</p>`; para = []; } if (list) { html += `</${list}>`; list = null; } };
    for (const line of md.split(/\r?\n/)) {
      if (line.startsWith("```")) { flush(); html += code ? "</pre>" : "<pre>"; code = !code; continue; }
      if (code) { html += esc(line) + "\n"; continue; }
      let m;
      if ((m = line.match(/^(#{1,6})\s+(.*)/))) { flush(); html += `<h${m[1].length}>${inline(m[2])}</h${m[1].length}>`; }
      else if ((m = line.match(/^\s*[-*+]\s+(.*)/)) || (m = line.match(/^\s*\d+[.)]\s+(.*)/))) {
        const t = /^\s*\d/.test(line) ? "ol" : "ul";
        if (para.length) flush();
        if (list !== t) { if (list) html += `</${list}>`; html += `<${t}>`; list = t; }
        html += `<li>${inline(m[1])}</li>`;
      } else if (!line.trim()) flush();
      else { if (list) flush(); para.push(line); }
    }
    flush();
    if (code) html += "</pre>";
    return html;
  }

  async function readSheet(f) {
    await load(V.vXlsx);
    const e = ext(f);
    if (e === "csv" || e === "tsv") return XLSX.read(await f.text(), { type: "string", FS: e === "tsv" ? "\t" : undefined });
    return XLSX.read(new Uint8Array(await f.arrayBuffer()), { type: "array" });
  }

  async function convertOffice(target) {
    const out = [];
    for (let i = 0; i < files.length; i++) {
      step(i, files.length, "Fichier");
      const f = files[i], e = ext(f), name = base(f);
      if (e === "docx") {
        await load(V.vMammoth);
        const buf = await f.arrayBuffer();
        if (target === "txt") {
          const r = await mammoth.extractRawText({ arrayBuffer: buf });
          out.push({ name: name + ".txt", blob: new Blob([r.value], { type: "text/plain;charset=utf-8" }) });
        } else {
          const r = await mammoth.convertToHtml({ arrayBuffer: buf });
          if (target === "html") out.push({ name: name + ".html", blob: new Blob([wrapHtml(name, r.value)], { type: "text/html;charset=utf-8" }) });
          else out.push({ name: name + ".pdf", blob: await htmlToPdf(r.value) });
        }
      } else if (SHEET.includes(e)) {
        const wb = await readSheet(f);
        if (target === "xlsx" || target === "ods") {
          const data = XLSX.write(wb, { bookType: target, type: "array" });
          out.push({ name: `${name}.${target}`, blob: new Blob([data], { type: target === "xlsx" ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" : "application/vnd.oasis.opendocument.spreadsheet" }) });
        } else if (target === "csv") {
          wb.SheetNames.forEach((s) => {
            const csv = "\ufeff" + XLSX.utils.sheet_to_csv(wb.Sheets[s]);
            out.push({ name: wb.SheetNames.length > 1 ? `${name}-${s}.csv` : `${name}.csv`, blob: new Blob([csv], { type: "text/csv;charset=utf-8" }) });
          });
        } else if (target === "json") {
          const obj = {};
          wb.SheetNames.forEach((s) => { obj[s] = XLSX.utils.sheet_to_json(wb.Sheets[s], { defval: null }); });
          const data = wb.SheetNames.length === 1 ? obj[wb.SheetNames[0]] : obj;
          out.push({ name: name + ".json", blob: new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }) });
        } else {
          const body = wb.SheetNames.map((s) => `<h2>${esc(s)}</h2>` + XLSX.utils.sheet_to_html(wb.Sheets[s], { header: "", footer: "" })).join("");
          if (target === "html") out.push({ name: name + ".html", blob: new Blob([wrapHtml(name, body)], { type: "text/html;charset=utf-8" }) });
          else out.push({ name: name + ".pdf", blob: await htmlToPdf(body, true) });
        }
      } else {
        const text = await f.text();
        const body = e === "md" ? markdown(text) : e === "txt" ? `<pre>${esc(text)}</pre>` : text;
        if (target === "pdf") out.push({ name: name + ".pdf", blob: await htmlToPdf(body) });
        else if (target === "html") out.push({ name: name + ".html", blob: new Blob([wrapHtml(name, body)], { type: "text/html;charset=utf-8" }) });
        else {
          const plain = new DOMParser().parseFromString(text, "text/html").body.innerText || new DOMParser().parseFromString(text, "text/html").body.textContent;
          out.push({ name: name + ".txt", blob: new Blob([plain], { type: "text/plain;charset=utf-8" }) });
        }
      }
    }
    return out;
  }

  // ---------- audio / vidéo (ffmpeg.wasm) ----------
  let ff = null, onFfProgress = () => {};
  async function ffmpeg() {
    if (ff) return ff;
    setProgress(0.04, "Chargement du moteur audio/vidéo (≈ 30 Mo, une seule fois)…");
    await load(V.vFfmpeg);
    const inst = new FFmpegWASM.FFmpeg();
    inst.on("progress", ({ progress }) => onFfProgress(progress));
    await inst.load({ coreURL: abs(V.vFfmpegCore), wasmURL: abs(V.vFfmpegWasm) });
    ff = inst;
    return ff;
  }
  const MEDIA_ARGS = {
    mp4: ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart"],
    webm: ["-c:v", "libvpx", "-b:v", "1M", "-deadline", "realtime", "-cpu-used", "8", "-c:a", "libvorbis"],
    gif: ["-t", "10", "-vf", "fps=12,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", "-loop", "0"],
    mp3: ["-vn", "-c:a", "libmp3lame", "-q:a", "2"],
    wav: ["-vn", "-c:a", "pcm_s16le"],
    ogg: ["-vn", "-c:a", "libvorbis", "-q:a", "5"],
    m4a: ["-vn", "-c:a", "aac", "-b:a", "192k"],
    flac: ["-vn", "-c:a", "flac"],
  };
  const MEDIA_MIME = { mp4: "video/mp4", webm: "video/webm", gif: "image/gif", mp3: "audio/mpeg", wav: "audio/wav", ogg: "audio/ogg", m4a: "audio/mp4", flac: "audio/flac" };

  async function convertMedia(target) {
    const engine = await ffmpeg();
    const out = [];
    for (let i = 0; i < files.length; i++) {
      const f = files[i], n = files.length;
      const label = n > 1 ? `Conversion ${i + 1}/${n}` : "Conversion";
      onFfProgress = (p) => setProgress(0.05 + 0.9 * ((i + Math.min(Math.max(p, 0), 1)) / n), `${label}… ${Math.round(Math.min(Math.max(p, 0), 1) * 100)} %`);
      onFfProgress(0);
      const inName = "in." + ext(f), outName = "out." + target;
      await engine.writeFile(inName, new Uint8Array(await f.arrayBuffer()));
      let code;
      try { code = await engine.exec(["-i", inName, ...MEDIA_ARGS[target], outName]); }
      catch (_) { code = -1; }
      if (code !== 0) {
        try { await engine.deleteFile(inName); } catch (_) {}
        throw new Error(`Impossible de convertir ${esc(f.name)}. Le fichier est peut-être trop lourd pour le navigateur ou dans un format inhabituel.`);
      }
      const data = await engine.readFile(outName);
      await engine.deleteFile(inName); await engine.deleteFile(outName);
      out.push({ name: `${base(f)}.${target}`, blob: new Blob([data.buffer], { type: MEDIA_MIME[target] }) });
    }
    return out;
  }
  // ---------- catalogue d'outils ----------
  const DEFAULT_TITLE = $("tool-title") ? $("tool-title").textContent : "";
  const DEFAULT_HINT = $("tool-hint") ? $("tool-hint").textContent : "";

  function selectTool(btn) {
    preferred = btn ? btn.dataset.target.split(" ") : [];
    input.accept = btn ? btn.dataset.accept : "";
    if ($("tool-title")) $("tool-title").textContent = btn ? btn.dataset.title : DEFAULT_TITLE;
    if ($("tool-hint")) $("tool-hint").textContent = btn ? btn.dataset.desc : DEFAULT_HINT;
    if ($("tool-clear")) $("tool-clear").hidden = !btn;
    document.querySelectorAll(".tool").forEach((b) => b.classList.toggle("is-selected", b === btn));
    reset(); showError("");
  }

  document.querySelectorAll(".tool").forEach((btn) =>
    btn.addEventListener("click", () => {
      selectTool(btn);
      root.scrollIntoView({ behavior: "smooth", block: "start" });
      input.click();
    })
  );
  if ($("tool-clear")) $("tool-clear").addEventListener("click", () => selectTool(null));

  document.querySelectorAll(".tab").forEach((tab) =>
    tab.addEventListener("click", () => {
      const fam = tab.dataset.family;
      document.querySelectorAll(".tab").forEach((t) => {
        t.classList.toggle("is-active", t === tab);
        t.setAttribute("aria-selected", t === tab ? "true" : "false");
      });
      document.querySelectorAll(".tool").forEach((b) => { b.hidden = fam !== "all" && b.dataset.family !== fam; });
    })
  );
})();
