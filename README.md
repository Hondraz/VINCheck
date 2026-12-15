<p align="center">
  <img src="icon.svg" alt="VINCheck" width="120">
</p>

<h1 align="center">🚗 VINCheck</h1>

<p align="center">
  <strong>EN:</strong> Enter a VIN, ORV or TP and see the car — simple, mobile-first, with photo reading.<br>
  <strong>CZ:</strong> Zadej VIN, ORV nebo TP a uvidíš auto — jednoduše, hlavně na mobilu, i z fotky.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Docker-2496ED.svg?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/GHCR-image-blue.svg?logo=github&logoColor=white" alt="GHCR">
  <img src="https://img.shields.io/badge/UI-EN%20%2F%20CZ-red.svg" alt="UI: English / Czech">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License">
</p>

---

## 🇬🇧 English

One field recognises whether you typed a **VIN**, an **ORV** (registration
certificate number) or a **TP** (technical certificate number) — or pick the
type yourself. You can also photograph the VIN plate or the document; the
photo is read **in your browser** (barcode detection / OCR) and never uploaded.

The result is plain language: make and model, year, fuel, engine, power,
colour, body, technical inspection validity, number of owners, import hint
and warnings — plus emissions/CO₂, consumption, dimensions, weights, trailer
limits, tyres, top speed and document numbers from the same register record.
Cars outside the Czech register fall back to the free NHTSA vPIC VIN decoder.
Possible recall campaigns for the model come from the EU Safety Gate weekly
reports (European Commission, CC0 open data), cached on the server and
refreshed weekly; they are matched by brand/model/period, not by VIN, so
verify by VIN with the manufacturer. An indicative price estimate from age
and power is shown as a wide range, clearly labelled as not a valuation. Factory equipment is shown when a lawful provider is configured;
otherwise the page simply says the equipment could not be determined.

Basic data comes from the official Czech vehicle register API
(Datové kostky, Ministry of Transport). Register for a free API key at
<https://dataovozidlech.cz/registraceapi> and put it in the server environment
only — never in the frontend or in git. You can also paste it in the web UI under **Settings**, protected by `ADMIN_PASSWORD` or the setup token generated into the data directory (`setup-token.txt`). Without a key the app runs in a
clearly labelled demo mode with sample data. Results are cached and requests
rate-limited to respect the API limit of 27 queries per minute.

### Run it

```bash
cp .env.example .env   # fill in DATAOVOZIDLECH_API_KEY
docker compose up -d   # http://localhost:8092
```

On Unraid, add the template repository
`https://github.com/Hondraz/unraid-templates` in **Apps → Settings →
Template repositories** and install **VINCheck**.

### Configuration

| Variable | Meaning |
| --- | --- |
| `DATAOVOZIDLECH_API_KEY` | Register API key (server only). Empty = demo mode. Can also be set in web UI Settings. |
| `ADMIN_PASSWORD` | Password protecting web UI Settings. Empty = setup token in data directory. |
| `EQUIPMENT_API_URL` | Optional lawful factory-equipment provider URL, may contain `{vin}`. Expected JSON: `{"equipment": ["...", "..."]}` |
| `EQUIPMENT_API_KEY` | Optional bearer token for the equipment provider. |
| `PORT` | Port, default `8092`. |
| `DATA_DIR` | Cache directory, default `/data`. |
| `SAFETY_GATE_FROM_YEAR` | Oldest EU Safety Gate weekly reports to cache, default `2010`. |

## 🇨🇿 Česky

Jedno pole pozná, jestli jsi zadal **VIN**, **ORV** nebo **TP** — nebo si typ
vybereš sám. VIN štítek nebo doklad můžeš i vyfotit; fotka se čte **v tvém
prohlížeči** (čárový kód / OCR) a nikam se neposílá.

Výsledek je v lidské řeči: značka a model, rok, palivo, motor, výkon, barva,
karoserie, platnost STK, počet vlastníků, dovoz a varování — plus emise/CO₂,
spotřeba, rozměry, hmotnosti, přívěs, pneu, max. rychlost a čísla dokladů
ze stejného záznamu registru. Auta mimo český registr se dekódují přes
bezplatné NHTSA vPIC. Možné svolávací akce pro model jsou z týdenních zpráv
EU Safety Gate (Evropská komise, otevřená data CC0), cachované na serveru a
aktualizované týdně; párují se podle značky/modelu/období, ne podle VIN,
takže si je ověř podle VIN u výrobce. Orientační odhad ceny podle stáří a
výkonu se ukazuje jako široké rozpětí a není to ocenění. Výbava z výroby
se ukáže, když je nastavený legální poskytovatel; jinak stránka prostě napíše,
že se nepodařilo zjistit výbavu vozidla.

Základní data jsou z oficiálního API registru vozidel (Datové kostky,
Ministerstvo dopravy). API klíč si zdarma zaregistruj na
<https://dataovozidlech.cz/registraceapi> a dej ho jen do prostředí serveru —
nikdy do frontendu ani do gitu. Vložit ho můžeš i ve webovém UI v **Nastavení**, chráněném `ADMIN_PASSWORD` nebo setup tokenem vygenerovaným do datového adresáře (`setup-token.txt`). Bez klíče běží aplikace v jasně označeném
demo režimu s ukázkovými daty. Výsledky se cachují a dotazy omezují kvůli
limitu API 27 dotazů za minutu.

### Spuštění

```bash
cp .env.example .env   # vyplň DATAOVOZIDLECH_API_KEY
docker compose up -d   # http://localhost:8092
```

Na Unraidu přidej repozitář šablon
`https://github.com/Hondraz/unraid-templates` v **Apps → Settings →
Template repositories** a nainstaluj **VINCheck**.

---

<p align="center"><em>Building, hosting, learning. / Stavím, provozuju, učím se.</em></p>
