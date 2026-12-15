"use strict";
const T = {
  cs: {
    tagline: "Zadej VIN, ORV nebo TP a uvidíš auto.",
    label: "VIN / ORV / TP", auto: "Automaticky", go: "Prověřit auto",
    photo: "📷 Vyfotit VIN nebo doklad",
    demo: "Demo režim: čeká se na API klíč k registru vozidel, výsledek je ukázkový.",
    detected: t => t ? `Poznáno jako ${t.toUpperCase()}.` : "",
    invalid: "To nevypadá jako VIN, ORV ani TP. Zkontroluj znaky.",
    checkDigit: "Kontrolní číslice VIN nesedí, překontroluj znaky (u evropských VIN to ale nemusí vadit).",
    notFound: "Auto se nenašlo.", busy: "Chvilku počkej a zkus to znovu.",
    rate: "Moc dotazů, zkus to za minutu.", upstream: "Registr teď neodpovídá, zkus to později.",
    ocrWorking: "Čtu fotku…", ocrFail: "Z fotky se to nepodařilo přečíst, napiš to ručně.",
    ocrDone: t => `Přečteno z fotky jako ${t.toUpperCase()}, zkontroluj a prověř.`,
    year: "Rok", fuel: "Palivo", engine: "Motor", power: "Výkon", color: "Barva",
    body: "Karoserie", stk: "STK do", owners: "Vlastníci", operators: "Provozovatelé",
    firstReg: "První registrace", firstCz: "V ČR od", status: "Stav", seats: "Místa",
    equipment: "Výbava z výroby",
    noEquipment: "Nepodařilo se zjistit výbavu vozidla.",
    category: "Kategorie", euro: "Emise", co2: "CO₂ město/mimo/kombi",
    consumption: "Spotřeba l/100 km", dimensions: "Rozměry d×š×v",
    wheelbase: "Rozvor", weight: "Provozní hmotnost", weightMax: "Největší hmotnost",
    trailer: "Přívěs brzděný/nebrzděný", train: "Jízdní souprava",
    tyres: "Pneu / ráfky", topSpeed: "Max. rychlost", axles: "Nápravy",
    tpNumber: "Číslo TP", orvNumber: "Číslo ORV",
    evidence: "Evidenční prohlídka", manufacturer: "Výrobce", plant: "Země výroby",
    price: "Orientační odhad ceny",
    priceNote: "Jen orientační odhad podle stáří a výkonu, bez nájezdu, stavu a výbavy. Není to ocenění.",
    recalls: "Možné svolávací akce",
    recallsNote: "Možná akce pro tento model podle EU Safety Gate, ne podle VIN. Ověř si ji podle VIN u výrobce.",
    recallsNone: "V datech EU Safety Gate se pro tento model žádná akce nenašla.",
    recallsLoading: "Data svolávacích akcí se ještě stahují, výsledek nemusí být úplný.",
    sourceNhtsa: "Auto není v českém registru, údaje jsou z dekódování VIN (NHTSA vPIC).",
    warnings: {
      stk_expired: "STK je propadlá.",
      imported: "Auto bylo dovezené, v ČR je registrované později než poprvé.",
      many_owners: "Auto mělo hodně vlastníků.",
      documents_withheld: "Doklady nebo značky jsou zadržené.",
      not_in_operation: "Auto není vedené jako provozované."
    }
  },
  en: {
    tagline: "Enter a VIN, ORV or TP and see the car.",
    label: "VIN / ORV / TP", auto: "Automatic", go: "Check the car",
    photo: "📷 Photograph VIN or document",
    demo: "Demo mode: waiting for the vehicle register API key, the result is a sample.",
    detected: t => t ? `Detected as ${t.toUpperCase()}.` : "",
    invalid: "That does not look like a VIN, ORV or TP. Check the characters.",
    checkDigit: "The VIN check digit does not match, double-check the characters (EU VINs may not use it).",
    notFound: "Car not found.", busy: "Wait a moment and try again.",
    rate: "Too many requests, try again in a minute.", upstream: "The register is not responding, try later.",
    ocrWorking: "Reading the photo…", ocrFail: "Could not read it from the photo, type it manually.",
    ocrDone: t => `Read from the photo as ${t.toUpperCase()}, check it and run the check.`,
    year: "Year", fuel: "Fuel", engine: "Engine", power: "Power", color: "Colour",
    body: "Body", stk: "Inspection until", owners: "Owners", operators: "Operators",
    firstReg: "First registration", firstCz: "In Czechia since", status: "Status", seats: "Seats",
    equipment: "Factory equipment",
    noEquipment: "Could not determine the vehicle's equipment.",
    category: "Category", euro: "Emissions", co2: "CO₂ city/highway/combined",
    consumption: "Consumption l/100 km", dimensions: "Dimensions l×w×h",
    wheelbase: "Wheelbase", weight: "Operating weight", weightMax: "Maximum weight",
    trailer: "Trailer braked/unbraked", train: "Vehicle combination",
    tyres: "Tyres / rims", topSpeed: "Top speed", axles: "Axles",
    tpNumber: "TP number", orvNumber: "ORV number",
    evidence: "Registration inspection", manufacturer: "Manufacturer", plant: "Plant country",
    price: "Indicative price estimate",
    priceNote: "Rough estimate from age and power only, without mileage, condition or equipment. Not a valuation.",
    recalls: "Possible recall campaigns",
    recallsNote: "Possible campaign for this model from EU Safety Gate, not matched by VIN. Verify by VIN with the manufacturer.",
    recallsNone: "No campaign for this model was found in EU Safety Gate data.",
    recallsLoading: "Recall data is still downloading, results may be incomplete.",
    sourceNhtsa: "The car is not in the Czech register; data comes from VIN decoding (NHTSA vPIC).",
    warnings: {
      stk_expired: "The technical inspection has expired.",
      imported: "The car was imported; it was registered in Czechia later than first registered.",
      many_owners: "The car has had many owners.",
      documents_withheld: "Documents or plates are withheld.",
      not_in_operation: "The car is not recorded as in operation."
    }
  }
};
let lang = localStorage.getItem("vincheck-lang") || (navigator.language.startsWith("cs") ? "cs" : "en");
let forcedType = "auto";
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const normalize = v => (v || "").toUpperCase().replace(/[^A-Z0-9]/g, "");

function detect(v) {
  if (/^[A-HJ-NPR-Z0-9]{17}$/.test(v)) return "vin";
  if (/^[A-Z]{3}[0-9]{6}$/.test(v)) return "orv";
  if (/^[A-Z]{2}[0-9]{6}$/.test(v)) return "tp";
  return null;
}
function vinCheckDigitOk(vin) {
  const values = {};
  "0123456789".split("").forEach((c, i) => values[c] = i);
  "ABCDEFGH".split("").forEach((c, i) => values[c] = i + 1);
  "JKLMN".split("").forEach((c, i) => values[c] = i + 1);
  values.P = 7; values.R = 9;
  "STUVWXYZ".split("").forEach((c, i) => values[c] = i + 2);
  const weights = [8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2];
  const rest = vin.split("").reduce((a, c, i) => a + values[c] * weights[i], 0) % 11;
  return vin[8] === (rest === 10 ? "X" : String(rest));
}

function applyLang() {
  const t = T[lang];
  document.documentElement.lang = lang;
  $("tagline").textContent = t.tagline;
  $("label").textContent = t.label;
  $("go").textContent = t.go;
  $("photoBtn").textContent = t.photo;
  $("lang").textContent = lang === "cs" ? "EN" : "CS";
  document.querySelector('[data-type="auto"]').textContent = t.auto;
  updateDetected();
}
$("lang").onclick = () => {
  lang = lang === "cs" ? "en" : "cs";
  localStorage.setItem("vincheck-lang", lang);
  applyLang();
};
document.querySelectorAll(".types button").forEach(b => b.onclick = () => {
  forcedType = b.dataset.type;
  document.querySelectorAll(".types button").forEach(x => x.classList.toggle("on", x === b));
  updateDetected();
});
function updateDetected() {
  const v = normalize($("q").value);
  const type = forcedType !== "auto" ? forcedType : detect(v);
  let msg = T[lang].detected(type);
  if (type === "vin" && v.length === 17 && !vinCheckDigitOk(v)) msg += " " + T[lang].checkDigit;
  $("detected").textContent = msg;
}
$("q").addEventListener("input", updateDetected);

fetch("/api/health").then(r => r.json()).then(h => {
  if (h.demo) { $("demo").hidden = false; $("demo").textContent = T[lang].demo; }
}).catch(() => {});

function fmtDate(s) {
  if (!s) return null;
  const d = new Date(s + "T00:00:00");
  return isNaN(d) ? s : d.toLocaleDateString(lang === "cs" ? "cs-CZ" : "en-GB");
}
function fmtNum(n) {
  return n === null || n === undefined ? null
    : Number(n).toLocaleString(lang === "cs" ? "cs-CZ" : "en-GB");
}
function fmtTriple(a, unit) {
  if (!Array.isArray(a)) return null;
  const parts = a.map(x => x === null || x === undefined ? "–" : String(x).replace(".", ","));
  return parts.join(" / ") + (unit ? " " + unit : "");
}
function render(data) {
  const t = T[lang], v = data.vehicle || {};
  const title = [v.brand, v.model, v.variant].filter(Boolean).join(" ") || "—";
  const engine = [v.engine_volume_ccm ? (v.engine_volume_ccm / 1000).toFixed(1).replace(".", ",") + " l" : null,
                  v.engine_type].filter(Boolean).join(" · ");
  const dims = Array.isArray(v.dimensions_mm)
    ? v.dimensions_mm.map(x => x ? fmtNum(x) : "–").join(" × ") + " mm" : null;
  const trailer = (v.trailer_braked_kg || v.trailer_unbraked_kg)
    ? `${fmtNum(v.trailer_braked_kg) || "–"} / ${fmtNum(v.trailer_unbraked_kg) || "–"} kg` : null;
  const cells = [
    [t.year, v.year], [t.fuel, v.fuel], [t.engine, engine || null],
    [t.power, v.power_kw ? v.power_kw + " kW" : null],
    [t.color, v.color], [t.body, v.body], [t.category, v.category],
    [t.euro, v.euro], [t.co2, fmtTriple(v.co2, "g/km")],
    [t.consumption, fmtTriple(v.consumption)],
    [t.stk, fmtDate(v.stk_until)],
    [t.owners, v.owners], [t.operators, v.operators],
    [t.firstReg, fmtDate(v.first_registration)],
    [t.firstCz, fmtDate(v.first_registration_cz)],
    [t.status, v.status], [t.seats, v.seats],
    [t.dimensions, dims],
    [t.wheelbase, v.wheelbase_mm ? fmtNum(v.wheelbase_mm) + " mm" : null],
    [t.weight, v.weight_operating_kg ? fmtNum(v.weight_operating_kg) + " kg" : null],
    [t.weightMax, v.weight_max_kg ? fmtNum(v.weight_max_kg) + " kg" : null],
    [t.trailer, trailer],
    [t.train, v.train_weight_kg ? fmtNum(v.train_weight_kg) + " kg" : null],
    [t.tyres, Array.isArray(v.tyres) ? v.tyres.join("; ") : null],
    [t.topSpeed, v.top_speed_kmh ? v.top_speed_kmh + " km/h" : null],
    [t.axles, v.axles], [t.tpNumber, v.tp_number], [t.orvNumber, v.orv_number],
    [t.evidence, fmtDate(v.evidence_inspection)],
    [t.manufacturer, v.manufacturer], [t.plant, v.plant_country]
  ].filter(([, val]) => val !== null && val !== undefined && val !== "");
  const warns = (v.warnings || []).map(w => t.warnings[w]).filter(Boolean);
  const eq = Array.isArray(data.equipment) && data.equipment.length
    ? `<ul class="equipment">${data.equipment.map(e => `<li>${esc(e)}</li>`).join("")}</ul>`
    : `<p class="noeq">${esc(t.noEquipment)}</p>`;
  const price = data.price_estimate
    ? `<h3>${esc(t.price)}</h3>
       <p class="price">${fmtNum(data.price_estimate.low)} – ${fmtNum(data.price_estimate.high)} Kč</p>
       <p class="note">${esc(t.priceNote)}</p>` : "";
  const rec = data.recalls || {};
  const recItems = Array.isArray(rec.items) ? rec.items : [];
  const recalls = `<h3>${esc(t.recalls)}</h3>` + (recItems.length
    ? `<ul class="recalls">${recItems.map(r => `<li>
         <strong>${esc([r.brand, r.model].filter(Boolean).join(" "))}</strong>
         <span class="note">${esc([r.case, r.date, r.risk].filter(Boolean).join(" · "))}</span>
         ${r.danger ? `<div>${esc(r.danger)}</div>` : ""}
         ${r.production ? `<div class="note">${esc(r.production)}</div>` : ""}
       </li>`).join("")}</ul>
       <p class="note">${esc(t.recallsNote)} ${esc(rec.source || "")}</p>`
    : `<p class="noeq">${esc(t.recallsNone)}</p>`)
    + (rec.data_complete ? "" : `<p class="note">${esc(t.recallsLoading)}</p>`);
  $("result").innerHTML = `
    <h2>${esc(title)}</h2>
    <p class="sub">${esc([v.year, v.fuel, v.color].filter(Boolean).join(" · "))}</p>
    ${data.source === "nhtsa" ? `<p class="note">${esc(t.sourceNhtsa)}</p>` : ""}
    <div class="grid">${cells.map(([k, val]) =>
      `<div class="cell"><small>${esc(k)}</small><strong>${esc(val)}</strong></div>`).join("")}</div>
    ${warns.length ? `<div class="warn"><ul>${warns.map(w => `<li>${esc(w)}</li>`).join("")}</ul></div>` : ""}
    ${price}
    ${recalls}
    <h3>${esc(t.equipment)}</h3>${eq}`;
  $("result").hidden = false;
  $("result").scrollIntoView({behavior: "smooth", block: "start"});
}

$("form").addEventListener("submit", async e => {
  e.preventDefault();
  const t = T[lang];
  const value = normalize($("q").value);
  const type = forcedType !== "auto" ? forcedType : detect(value);
  $("error").hidden = true;
  if (!type || detect(value) !== type) {
    $("error").textContent = t.invalid; $("error").hidden = false; return;
  }
  $("go").disabled = true;
  try {
    const r = await fetch(`/api/check?q=${encodeURIComponent(value)}&type=${type}`);
    const data = await r.json();
    if (!r.ok) {
      $("error").textContent = {not_found: t.notFound, busy: t.busy,
        rate_limited: t.rate, invalid_identifier: t.invalid}[data.error] || t.upstream;
      $("error").hidden = false;
      return;
    }
    if (data.demo) { $("demo").hidden = false; $("demo").textContent = t.demo; }
    render(data);
  } catch {
    $("error").textContent = t.upstream; $("error").hidden = false;
  } finally {
    $("go").disabled = false;
  }
});

// --- Photo OCR: everything stays in the browser, the photo is never uploaded.
function candidatesFromText(text) {
  const cleaned = (text || "").toUpperCase().replace(/[^A-Z0-9]/g, " ");
  const tokens = cleaned.split(/\s+/).filter(Boolean);
  const joined = tokens.join("");
  const found = [];
  const push = v => { const type = detect(v); if (type && !found.some(f => f.value === v)) found.push({value: v, type}); };
  for (const token of tokens) {
    push(token);
    // common OCR confusions inside VINs
    push(token.replace(/O/g, "0").replace(/[IQ]/g, "1"));
  }
  for (let i = 0; i + 17 <= joined.length; i++) push(joined.slice(i, i + 17));
  // prefer a VIN whose check digit matches, then any VIN, then ORV/TP
  found.sort((a, b) =>
    (b.type === "vin" && vinCheckDigitOk(b.value)) - (a.type === "vin" && vinCheckDigitOk(a.value)) ||
    (b.type === "vin") - (a.type === "vin"));
  return found;
}

async function ocrImage(file) {
  // 1) Native barcode/QR detection when available (some documents/plates).
  if ("BarcodeDetector" in window) {
    try {
      const bitmap = await createImageBitmap(file);
      const codes = await new BarcodeDetector().detect(bitmap);
      for (const code of codes) {
        const found = candidatesFromText(code.rawValue);
        if (found.length) return found[0];
      }
    } catch { /* fall through to OCR */ }
  }
  // 2) Tesseract.js, loaded on demand; the image never leaves the device.
  if (!window.Tesseract) {
    await new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = "https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js";
      s.onload = resolve; s.onerror = reject;
      document.head.appendChild(s);
    });
  }
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(2, 2200 / Math.max(bitmap.width, bitmap.height) || 1);
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  const ctx = canvas.getContext("2d");
  ctx.filter = "grayscale(1) contrast(1.4)";
  ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  const {data} = await Tesseract.recognize(canvas, "eng", {
    tessedit_char_whitelist: "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"
  });
  const found = candidatesFromText(data.text);
  return found[0] || null;
}

$("photo").addEventListener("change", async e => {
  const file = e.target.files[0];
  if (!file) return;
  $("ocrStatus").textContent = T[lang].ocrWorking;
  try {
    const found = await ocrImage(file);
    if (!found) { $("ocrStatus").textContent = T[lang].ocrFail; return; }
    $("q").value = found.value;
    forcedType = "auto";
    document.querySelectorAll(".types button").forEach(x =>
      x.classList.toggle("on", x.dataset.type === "auto"));
    updateDetected();
    $("ocrStatus").textContent = T[lang].ocrDone(found.type);
  } catch {
    $("ocrStatus").textContent = T[lang].ocrFail;
  } finally {
    e.target.value = "";
  }
});

applyLang();

// --- Settings (protected by admin password / setup token) ---
const SETTINGS_T = {
  cs: {title:"⚙️ Nastavení", password:"Heslo správce nebo setup token z appdata",
       login:"Přihlásit", save:"Uložit nastavení", saved:"Uloženo.",
       bad:"Špatné heslo.", keySet:"API klíč je nastavený, prázdné pole ho nezmění."},
  en: {title:"⚙️ Settings", password:"Admin password or setup token from appdata",
       login:"Log in", save:"Save settings", saved:"Saved.",
       bad:"Wrong password.", keySet:"API key is set; an empty field keeps it."}
};
function applySettingsLang() {
  const t = SETTINGS_T[lang];
  $("settingsTitle").textContent = t.title;
  $("passwordLabel").textContent = t.password;
  $("loginBtn").textContent = t.login;
  $("saveBtn").textContent = t.save;
}
const _applyLang = applyLang;
applyLang = function() { _applyLang(); applySettingsLang(); };
applySettingsLang();

async function loadSettings() {
  const r = await fetch("/api/settings");
  if (!r.ok) return false;
  const d = await r.json();
  $("loginBox").hidden = true;
  $("settingsBox").hidden = false;
  $("eqUrl").value = d.equipment_api_url || "";
  if (d.api_key_set) $("settingsStatus").textContent = SETTINGS_T[lang].keySet;
  return true;
}
$("loginBtn").onclick = async () => {
  const r = await fetch("/api/settings/login", {method:"POST",
    headers:{"Content-Type":"application/json"},
    body: JSON.stringify({password: $("adminPassword").value})});
  if (!r.ok) { $("settingsStatus").textContent = SETTINGS_T[lang].bad; return; }
  $("adminPassword").value = "";
  await loadSettings();
};
$("saveBtn").onclick = async () => {
  const body = {equipment_api_url: $("eqUrl").value.trim()};
  if ($("apiKey").value.trim()) body.dataovozidlech_api_key = $("apiKey").value.trim();
  if ($("eqKey").value.trim()) body.equipment_api_key = $("eqKey").value.trim();
  const r = await fetch("/api/settings", {method:"POST",
    headers:{"Content-Type":"application/json"}, body: JSON.stringify(body)});
  $("settingsStatus").textContent = r.ok ? SETTINGS_T[lang].saved : SETTINGS_T[lang].bad;
  if (r.ok) { $("apiKey").value = ""; $("eqKey").value = ""; location.reload(); }
};
loadSettings();
