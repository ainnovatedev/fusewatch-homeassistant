const TEXTS = {
  nl: {
    tab_home: "Thuis",
    tab_live: "Live",
    menu: "Menu",
    agent: "Agent",
    battery: "Accu",
    mode_normal: "Volgt het huis",
    mode_hold: "Bewaart lading",
    mode_charge: "Laadt",
    mode_sell: "Verkoopt",
    mode_none: "Wordt niet aangestuurd",
    grid: "Net",
    house: "Huis",
    solar: "Zon",
    grid_in: "van het net",
    grid_out: "naar het net",
    battery_in: "laadt",
    battery_out: "levert",
    offline: "De agent is offline.",
    offline_since: "Laatst gemeten: {time}.",
    unreachable: "Er zijn nu geen gegevens van Fusewatch. Home Assistant probeert het vanzelf opnieuw.",
    needs_key: "De leessleutel werkt niet meer. Een beheerder kan een nieuwe invullen bij Instellingen, Apparaten en diensten.",
    cheap: "Stroom nu goedkoop",
    car: "Auto nu laden",
    yes: "Ja",
    no: "Nee",
    unknown: "Onbekend",
    price: "Stroomprijs",
    per_kwh: "per kWh",
    sell_price: "terugleveren {price}",
    today: "Vandaag",
    tomorrow: "Morgen",
    yesterday: "Gisteren",
    now: "nu",
    no_prices: "De prijzen zijn nu niet bekend.",
    no_tomorrow: "De prijzen van morgen zijn nog niet bekend.",
    chart: "Prijs per kwartier, {day}",
    costs: "Kosten per dag",
    cost_item: "Post",
    electricity_usage: "Stroom verbruik",
    electricity_feed_in: "Teruglevering",
    electricity_grid_operator: "Netbeheer stroom",
    electricity_fixed_costs: "Vaste kosten stroom",
    electricity_tax_reduction: "Vermindering energiebelasting",
    electricity_total: "Stroom samen",
    gas_usage: "Gas verbruik",
    gas_grid_operator: "Netbeheer gas",
    gas_fixed_costs: "Vaste kosten gas",
    gas_total: "Gas samen",
    total: "Totaal",
    approximate: "bij benadering",
    costs_source: "Volgens je P1-meter.",
    no_costs: "Kies je P1-meter bij de instellingen van de integratie. Dan zie je hier wat je stroom per dag kost.",
    automations: "Voor automatiseringen",
    automations_hint: "Gebruik deze sensoren in een automatisering, bijvoorbeeld om de vaatwasser te starten.",
    live_admins_only: "Alleen beheerders zien dit scherm. Een beheerder kan het voor iedereen openzetten bij de instellingen van de integratie.",
    live_failed: "Het scherm kan nu niet worden geopend. Probeer het later opnieuw.",
    retry: "Opnieuw proberen",
    loading: "Laden…",
    no_agents: "Er is nog geen agent. Voeg Fusewatch toe bij Apparaten en diensten.",
  },
  en: {
    tab_home: "Home",
    tab_live: "Live",
    menu: "Menu",
    agent: "Agent",
    battery: "Battery",
    mode_normal: "Follows the house",
    mode_hold: "Keeps its charge",
    mode_charge: "Charging",
    mode_sell: "Selling",
    mode_none: "Not controlled",
    grid: "Grid",
    house: "House",
    solar: "Solar",
    grid_in: "from the grid",
    grid_out: "to the grid",
    battery_in: "charging",
    battery_out: "supplying",
    offline: "The agent is offline.",
    offline_since: "Last measured: {time}.",
    unreachable: "There is no data from Fusewatch now. Home Assistant will try again by itself.",
    needs_key: "The read key no longer works. An administrator can enter a new one under Settings, Devices & services.",
    cheap: "Electricity cheap now",
    car: "Charge the car now",
    yes: "Yes",
    no: "No",
    unknown: "Unknown",
    price: "Electricity price",
    per_kwh: "per kWh",
    sell_price: "feed-in {price}",
    today: "Today",
    tomorrow: "Tomorrow",
    yesterday: "Yesterday",
    now: "now",
    no_prices: "The prices are not known now.",
    no_tomorrow: "The prices for tomorrow are not known yet.",
    chart: "Price per quarter of an hour, {day}",
    costs: "Costs per day",
    cost_item: "Item",
    electricity_usage: "Electricity used",
    electricity_feed_in: "Feed-in",
    electricity_grid_operator: "Grid operator, electricity",
    electricity_fixed_costs: "Fixed costs, electricity",
    electricity_tax_reduction: "Energy tax reduction",
    electricity_total: "Electricity total",
    gas_usage: "Gas used",
    gas_grid_operator: "Grid operator, gas",
    gas_fixed_costs: "Fixed costs, gas",
    gas_total: "Gas total",
    total: "Total",
    approximate: "approximate",
    costs_source: "According to your P1 meter.",
    no_costs: "Choose your P1 meter in the settings of the integration. Then you see here what your electricity costs per day.",
    automations: "For automations",
    automations_hint: "Use these sensors in an automation, for example to start the dishwasher.",
    live_admins_only: "Only administrators see this screen. An administrator can open it to everyone in the settings of the integration.",
    live_failed: "The screen cannot be opened now. Try again later.",
    retry: "Try again",
    loading: "Loading…",
    no_agents: "There is no agent yet. Add Fusewatch under Devices & services.",
  },
};

const QUARTER = 900;
const TABS = ["home", "live"];
const COST_ITEMS = {
  electricity: ["usage", "feed_in", "grid_operator", "fixed_costs", "tax_reduction"],
  gas: ["usage", "grid_operator", "fixed_costs"],
};
const AUTOMATION_KEYS = [
  "good_moment",
  "good_moment_car_charging",
  "best_moment_start",
  "best_moment_end",
  "minutes_until_best_moment",
  "price_now",
  "battery_soc",
];
// Same choices as Home Assistant's own number format setting.
const NUMBER_LOCALES = {
  comma_decimal: ["en-US", "en"],
  decimal_comma: ["de", "es", "it"],
  space_comma: ["fr", "sv", "cs"],
  quote_decimal: ["de-CH"],
  system: undefined,
};

const STYLE = `
:host {
  display: flex;
  flex-direction: column;
  /* Home Assistant pads the panel with the safe areas and gives it no height. */
  height: calc(100vh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px));
  height: calc(100dvh - var(--safe-area-inset-top, 0px) - var(--safe-area-inset-bottom, 0px));
  color: var(--primary-text-color);
  background: var(--primary-background-color);
  font-family: var(--ha-font-family-body, Roboto, sans-serif);
  font-size: 14px;
  line-height: 1.45;
  -webkit-text-size-adjust: 100%;
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
button, select { font: inherit; color: inherit; }
:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
header {
  flex: none;
  display: flex;
  align-items: center;
  gap: 8px;
  height: var(--header-height, 56px);
  padding: 0 12px;
  color: var(--app-header-text-color, var(--text-primary-color));
  background: var(--app-header-background-color, var(--primary-color));
  border-bottom: var(--app-header-border-bottom, none);
}
header :focus-visible { outline-color: currentColor; outline-offset: -4px; }
.menu {
  flex: none;
  width: 48px;
  height: 48px;
  margin-left: -12px;
  padding: 12px;
  border: 0;
  background: none;
  cursor: pointer;
}
.menu svg { display: block; width: 24px; height: 24px; fill: currentColor; }
[role="tablist"] { display: flex; align-self: stretch; }
[role="tab"] {
  min-width: 72px;
  padding: 3px 16px 0;
  border: 0;
  border-bottom: 3px solid transparent;
  background: none;
  font-size: 16px;
  opacity: .75;
  cursor: pointer;
}
[role="tab"][aria-selected="true"] { border-bottom-color: currentColor; font-weight: 500; opacity: 1; }
header select {
  min-width: 0;
  max-width: 50%;
  height: 40px;
  margin-left: auto;
  padding: 0 8px;
  border: 1px solid var(--divider-color);
  border-radius: 8px;
  background: transparent;
  text-overflow: ellipsis;
}
header option { color: var(--primary-text-color); background: var(--card-background-color); }
main { flex: 1; min-height: 0; overflow: auto; }
main.live { overflow: hidden; }
iframe { display: block; width: 100%; height: 100%; border: 0; }
.center { max-width: 440px; margin: 0 auto; padding: 48px 24px; text-align: center; font-size: 16px; }
.center button {
  margin-top: 16px;
  min-height: 44px;
  padding: 0 20px;
  border: 1px solid var(--divider-color);
  border-radius: 22px;
  background: var(--card-background-color);
  cursor: pointer;
}
.home {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  max-width: 1080px;
  margin: 0 auto;
  padding: 16px;
}
.wide { grid-column: 1 / -1; }
.card {
  min-width: 0;
  padding: 16px;
  border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color));
  border-radius: var(--ha-card-border-radius, 12px);
  background: var(--ha-card-background, var(--card-background-color));
}
h2 { margin: 0 0 8px; font-size: 16px; font-weight: 500; }
.muted { color: var(--secondary-text-color); }
p { margin: 0; overflow-wrap: anywhere; }
.notice { padding: 12px 16px; border: 2px solid var(--error-color); border-radius: var(--ha-card-border-radius, 12px); background: var(--card-background-color); }
.notice strong { font-weight: 600; }
.charge { display: flex; align-items: baseline; flex-wrap: wrap; gap: 0 12px; }
.big { font-size: 36px; line-height: 1.2; font-weight: 500; font-variant-numeric: tabular-nums; }
.state { font-size: 18px; }
.level { height: 8px; margin: 12px 0 16px; border-radius: 4px; background: var(--divider-color); overflow: hidden; }
.level i { display: block; height: 100%; border-radius: 4px; background: var(--primary-color); }
.powers { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 0; }
.powers dt { color: var(--secondary-text-color); }
.powers dd { margin: 0; }
.powers strong { display: block; font-size: 18px; font-weight: 500; white-space: nowrap; font-variant-numeric: tabular-nums; }
.powers small { color: var(--secondary-text-color); font-size: 12px; }
.moment { display: grid; grid-template-columns: 1fr auto; gap: 2px 16px; align-items: baseline; padding: 12px 0; }
.moment + .moment { border-top: 1px solid var(--divider-color); }
.moment:first-child { padding-top: 0; }
.moment:last-child { padding-bottom: 0; }
.moment h2 { margin: 0; }
.moment p { grid-column: 1 / -1; }
.answer { font-size: 20px; font-weight: 500; }
.answer.on { padding: 0 12px; border-radius: 16px; color: var(--text-primary-color); background: var(--primary-color); }
.reading { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 8px; min-height: 48px; }
.reading strong { font-size: 24px; font-weight: 500; font-variant-numeric: tabular-nums; }
.charts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px 24px; margin-top: 12px; }
.charts h3 { margin: 0 0 4px; font-size: 14px; font-weight: 500; }
.plot { position: relative; height: 150px; border-radius: 4px; cursor: crosshair; touch-action: pan-y; }
.plot svg { display: block; width: 100%; height: 100%; overflow: visible; }
.bar { fill: var(--primary-color); opacity: .6; }
.bar.past { opacity: .28; }
.bar.now { opacity: 1; }
.bar.chosen { fill: var(--primary-text-color); opacity: 1; }
.zero { stroke: var(--secondary-text-color); stroke-width: 1; vector-effect: non-scaling-stroke; }
.mark { position: absolute; top: -18px; transform: translateX(-50%); font-size: 12px; line-height: 16px; color: var(--primary-text-color); pointer-events: none; }
.mark::after { content: ""; position: absolute; top: 16px; left: 50%; height: 152px; border-left: 1px dashed var(--primary-text-color); opacity: .55; }
.hours { position: relative; height: 18px; margin-top: 2px; font-size: 12px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
.hours span { position: absolute; transform: translateX(-50%); }
.hours span:first-child { transform: none; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th, td { padding: 7px 0 7px 12px; text-align: right; vertical-align: top; font-weight: 400; white-space: nowrap; }
th:first-child { padding-left: 0; text-align: left; white-space: normal; overflow-wrap: anywhere; }
thead th { color: var(--secondary-text-color); }
thead small { display: block; font-size: 12px; }
tbody tr { border-top: 1px solid var(--divider-color); }
tr.sum th, tr.sum td { font-weight: 600; }
table + p { margin-top: 8px; }
.sensors { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 24px; margin-top: 8px; }
.sensors button {
  display: block;
  width: 100%;
  min-height: 48px;
  padding: 6px 0;
  border: 0;
  border-top: 1px solid var(--divider-color);
  background: none;
  text-align: left;
  cursor: pointer;
}
.sensors button:hover span { text-decoration: underline; }
.sensors small { display: block; color: var(--secondary-text-color); overflow-wrap: anywhere; }
@media (max-width: 800px) {
  .home { grid-template-columns: minmax(0, 1fr); gap: 12px; padding: 12px; }
  .charts { grid-template-columns: minmax(0, 1fr); gap: 24px; }
}
@media (max-width: 480px) {
  .powers { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .sensors { grid-template-columns: minmax(0, 1fr); }
}
`;

const SVG = "http://www.w3.org/2000/svg";

function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value !== undefined) node.setAttribute(name, value);
  }
  node.append(...children.filter((child) => child !== undefined));
  return node;
}

function svg(tag, attributes) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  return node;
}

const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const isKnown = (state) => state && !["unavailable", "unknown"].includes(state.state);

function numeric(state) {
  const value = isKnown(state) ? Number(state.state) : NaN;
  return Number.isFinite(value) ? value : undefined;
}

class FusewatchPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._agents = undefined;
    this._agentsFailed = false;
    this._unreachable = false;
    this._entryId = undefined;
    this._tab = "home";
    this._seen = [];
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    this._language = (hass.locale?.language || hass.language || "en").startsWith("nl") ? "nl" : "en";
    if (first) this._loadAgents();
    this._update();
  }

  set narrow(narrow) {
    this._narrow = narrow;
    this._update();
  }

  set route(route) {
    const asked = (route?.path || "").split("/")[1];
    this._tab = TABS.includes(asked) ? asked : "home";
    this._update();
  }

  connectedCallback() {
    if (this._hass) this._loadAgents();
    // The marker for now also moves when no entity changes.
    this._clock = setInterval(() => {
      if (this._unreachable || this._needsKey()) this._loadAgents();
      this._update();
    }, 15000);
  }

  disconnectedCallback() {
    clearInterval(this._clock);
  }

  _t(key, values = {}) {
    return TEXTS[this._language][key].replace(/\{(\w+)\}/g, (_, name) => values[name]);
  }

  async _loadAgents() {
    if (this._loadingAgents) return;
    this._loadingAgents = true;
    const neededKey = this._needsKey();
    try {
      this._agents = await this._hass.callWS({ type: "fusewatch/agents" });
      this._agentsFailed = false;
    } catch {
      this._agentsFailed = true;
    }
    this._loadingAgents = false;
    if (!this._agents?.some((agent) => agent.entry_id === this._entryId)) {
      this._entryId = this._agents?.[0]?.entry_id;
    }
    // An open Live screen still has the old key in its address.
    if (neededKey && !this._needsKey()) this._liveFor = undefined;
    this._update(true);
  }

  _needsKey() {
    return this._agents?.find((agent) => agent.entry_id === this._entryId)?.needs_key === true;
  }

  // Home Assistant sets hass on every change anywhere; only draw what concerns this agent.
  _update(force = false) {
    if (!this._hass) return;
    const states = this._states();
    const unreachable = !states.agent_online || states.agent_online.state === "unavailable";
    if (this._agents && !this._loadingAgents && unreachable !== this._unreachable) {
      this._unreachable = unreachable;
      this._loadAgents();
    }
    const seen = [
      this._language, this._narrow, this._tab, this._entryId, this._agents, this._agentsFailed,
      this._hass.dockedSidebar, this._hass.kioskMode, this._hass.locale, this._hass.config?.time_zone,
      Math.floor(Date.now() / 1000 / QUARTER), ...Object.values(states),
    ];
    const same = seen.length === this._seen.length && seen.every((item, i) => item === this._seen[i]);
    if (same && !force) return;
    this._seen = seen;
    this._draw(states);
  }

  _states() {
    const found = {};
    for (const entity of Object.values(this._hass.entities || {})) {
      if (entity.platform !== "fusewatch" || !entity.translation_key) continue;
      const device = this._hass.devices?.[entity.device_id];
      if (!device?.config_entries?.includes(this._entryId)) continue;
      const state = this._hass.states[entity.entity_id];
      if (state) found[entity.translation_key] = state;
    }
    return found;
  }

  _draw(states) {
    if (!this._main) {
      this._header = el("header");
      this._main = el("main", { id: "content", role: "tabpanel" });
      this.shadowRoot.append(el("style", {}, STYLE), this._header, this._main);
    }
    this._drawHeader();
    this._main.setAttribute("aria-label", this._t(`tab_${this._tab}`));
    this._main.classList.toggle("live", this._tab === "live");
    if (this._tab !== "live") this._liveFor = undefined;

    if (!this._agents) {
      this._message(this._t(this._agentsFailed ? "live_failed" : "loading"),
        this._agentsFailed ? () => this._loadAgents() : undefined);
    } else if (!this._entryId) {
      this._message(this._t("no_agents"));
    } else if (this._tab === "live") {
      this._drawLive();
    } else {
      this._drawHome(states);
    }
  }

  _message(text, retry) {
    const box = el("div", { class: "center" }, el("p", {}, text));
    if (retry) {
      const button = el("button", { type: "button" }, this._t("retry"));
      button.addEventListener("click", retry);
      box.append(button);
    }
    this._main.replaceChildren(box);
  }

  /* Header */

  _drawHeader() {
    const signature = JSON.stringify([
      this._language, this._narrow, this._tab, this._entryId, this._agents,
      this._hass.dockedSidebar, this._hass.kioskMode,
    ]);
    if (signature === this._headerSignature) return;
    this._headerSignature = signature;
    const focused = this.shadowRoot.activeElement?.id;

    const parts = [];
    if (!this._hass.kioskMode && (this._narrow || this._hass.dockedSidebar === "always_hidden")) {
      const icon = svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" });
      icon.append(svg("path", { d: "M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z" }));
      const menu = el("button", { id: "menu", class: "menu", type: "button", "aria-label": this._t("menu") }, icon);
      menu.addEventListener("click", () => this._fire("hass-toggle-menu"));
      parts.push(menu);
    }

    const tabs = el("div", { role: "tablist", "aria-label": "Fusewatch" });
    for (const name of TABS) {
      const selected = name === this._tab;
      const tab = el("button", {
        id: `tab-${name}`, type: "button", role: "tab", "aria-selected": selected,
        "aria-controls": "content", tabindex: selected ? 0 : -1,
      }, this._t(`tab_${name}`));
      tab.addEventListener("click", () => this._open(name));
      tab.addEventListener("keydown", (event) => {
        if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
        event.preventDefault();
        const other = TABS.find((item) => item !== name);
        this._open(other);
        this.shadowRoot.getElementById(`tab-${other}`)?.focus();
      });
      tabs.append(tab);
    }
    parts.push(tabs);

    if (this._agents?.length > 1) {
      const select = el("select", { id: "agent", "aria-label": this._t("agent") });
      for (const agent of this._agents) select.append(el("option", { value: agent.entry_id }, agent.name));
      select.value = this._entryId;
      select.addEventListener("change", () => {
        this._entryId = select.value;
        this._chosen = undefined;
        this._update();
      });
      parts.push(select);
    }
    this._header.replaceChildren(...parts);
    if (focused) this.shadowRoot.getElementById(focused)?.focus();
  }

  _open(tab) {
    if (tab === this._tab) return;
    this._tab = tab;
    history.replaceState(history.state, "", `/fusewatch/${tab}`);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: true } }));
    this._update();
  }

  _fire(type, detail = {}) {
    this.dispatchEvent(new CustomEvent(type, { detail, bubbles: true, composed: true }));
  }

  /* Live */

  async _drawLive() {
    const wanted = `${this._entryId} ${this._language}`;
    if (this._liveFor === wanted) return;
    this._liveFor = wanted;
    this._message(this._t("loading"));
    let url;
    let reason;
    try {
      ({ url } = await this._hass.callApi(
        "GET", `fusewatch/live_url/${this._entryId}?language=${this._language}`,
      ));
    } catch (error) {
      reason = error?.status_code === 403 ? "live_admins_only" : "live_failed";
    }
    // Another tab or agent may have been chosen while waiting.
    if (this._liveFor !== wanted) return;
    if (reason) {
      this._message(this._t(reason), reason === "live_failed" ? () => {
        this._liveFor = undefined;
        this._drawLive();
      } : undefined);
      return;
    }
    this._main.replaceChildren(el("iframe", { src: url, title: "Fusewatch Live", referrerpolicy: "no-referrer" }));
  }

  /* Home */

  _drawHome(states) {
    const scroll = this._main.scrollTop;
    const focused = this.shadowRoot.activeElement?.id;
    const grid = el("div", { class: "home" });
    grid.append(...[
      this._notice(states),
      this._batteryCard(states),
      this._momentCard(states),
      this._priceCard(states.price_now),
      this._costCard(states),
      this._sensorCard(states),
    ].filter(Boolean));
    this._main.replaceChildren(grid);
    this._main.scrollTop = scroll;
    if (focused) this.shadowRoot.getElementById(focused)?.focus({ preventScroll: true });
  }

  _notice(states) {
    const online = states.agent_online;
    if (online?.state === "off") {
      const box = el("div", { class: "notice wide", role: "status" }, el("strong", {}, this._t("offline")));
      if (isKnown(states.updated)) {
        box.append(" ", this._t("offline_since", { time: this._dateTime(new Date(states.updated.state)) }));
      }
      return box;
    }
    if (this._unreachable) {
      return el("div", { class: "notice wide", role: "status" }, this._t(this._needsKey() ? "needs_key" : "unreachable"));
    }
    return undefined;
  }

  _batteryCard(states) {
    const soc = numeric(states.battery_soc);
    const mode = isKnown(states.mode) ? states.mode.state : undefined;
    const card = el("section", { class: "card" }, el("h2", {}, this._t("battery")));
    card.append(el("div", { class: "charge" },
      el("span", { class: "big" }, soc === undefined ? "–" : `${this._number(soc, 0)}%`),
      mode && TEXTS[this._language][`mode_${mode}`]
        ? el("span", { class: "state" }, this._t(`mode_${mode}`)) : undefined));
    if (soc !== undefined) {
      const level = el("i");
      level.style.width = `${Math.min(Math.max(soc, 0), 100)}%`;
      card.append(el("div", { class: "level", "aria-hidden": "true" }, level));
    }
    const powers = el("dl", { class: "powers" });
    const direction = { grid: ["grid_in", "grid_out"], battery: ["battery_out", "battery_in"] };
    for (const name of ["grid", "house", "solar", "battery"]) {
      const watts = numeric(states[`${name}_power`]);
      if (!states[`${name}_power`]) continue;
      const word = watts && direction[name] ? this._t(direction[name][watts > 0 ? 0 : 1]) : undefined;
      const shown = watts === undefined ? "–" : `${this._number(direction[name] ? Math.abs(watts) : watts, 0)} W`;
      powers.append(el("div", {}, el("dt", {}, this._t(name)),
        el("dd", {}, el("strong", {}, shown), word ? el("small", {}, word) : undefined)));
    }
    card.append(powers);
    return card;
  }

  _momentCard(states) {
    const card = el("section", { class: "card" });
    const rows = [
      ["cheap", states.good_moment, states.best_moment_text],
      ["car", states.good_moment_car_charging, states.car_charging_text],
    ];
    for (const [title, moment, text] of rows) {
      if (!moment) continue;
      const on = moment.state === "on";
      // Without advice the sensor is also off, and then its text is unknown.
      const answer = on ? "yes" : moment.state === "off" && text?.state !== "unknown" ? "no" : "unknown";
      const row = el("div", { class: "moment" }, el("h2", {}, this._t(title)),
        el("span", { class: on ? "answer on" : "answer" }, this._t(answer)));
      if (isKnown(text)) row.append(el("p", { class: "muted" }, text.state));
      card.append(row);
    }
    return card.childElementCount ? card : undefined;
  }

  /* Prices */

  _priceCard(state) {
    const card = el("section", { class: "card wide" }, el("h2", {}, this._t("price")));
    const listed = isKnown(state) || state?.state === "unknown" ? state.attributes.prices : undefined;
    const prices = (Array.isArray(listed) ? listed : [])
      .filter((price) => isNumber(price?.start_ts) && isNumber(price.buy_eur_kwh))
      .sort((a, b) => a.start_ts - b.start_ts);
    const nowTs = Math.floor(Date.now() / 1000 / QUARTER) * QUARTER;
    const today = this._day(nowTs);
    const days = { today: [], tomorrow: [] };
    for (const price of prices) {
      const day = this._day(price.start_ts);
      if (day === today) days.today.push(price);
      else if (day > today) days.tomorrow.push(price);
    }
    if (!days.today.length && !days.tomorrow.length) {
      card.append(el("p", { class: "muted" }, this._t("no_prices")));
      return card;
    }

    const all = [...days.today, ...days.tomorrow];
    const scale = {
      top: Math.max(0.01, ...all.map((price) => price.buy_eur_kwh)),
      bottom: Math.min(0, ...all.map((price) => price.buy_eur_kwh)),
    };
    const reading = el("div", { class: "reading" });
    const charts = el("div", { class: "charts" });
    const bars = new Map();
    const show = (price) => {
      for (const [item, bar] of bars) bar.classList.toggle("chosen", item === price && item.start_ts !== nowTs);
      const [main, ...rest] = this._priceParts(price, nowTs, today);
      reading.replaceChildren(el("strong", {}, main), el("span", { class: "muted" }, rest.join(" · ")));
    };
    for (const [name, list] of Object.entries(days)) {
      const box = el("div", {}, el("h3", {}, this._t(name)));
      box.append(list.length
        ? this._chart(name, list, scale, nowTs, today, bars, show)
        : el("p", { class: "muted" }, this._t(name === "today" ? "no_prices" : "no_tomorrow")));
      charts.append(box);
    }
    const chosen = all.find((price) => price.start_ts === this._chosen)
      || all.find((price) => price.start_ts === nowTs) || all[0];
    show(chosen);
    card.append(reading, charts);
    return card;
  }

  _priceParts(price, nowTs, today) {
    const day = this._day(price.start_ts) === today ? "" : `${this._t("tomorrow").toLowerCase()} `;
    const isNow = price.start_ts === nowTs;
    const parts = [
      this._cents(price.buy_eur_kwh),
      this._t("per_kwh"),
      `${isNow ? `${this._t("now")}, ` : day}${this._time(price.start_ts)}–${this._time(price.start_ts + QUARTER)}`,
    ];
    if (isNumber(price.sell_eur_kwh)) {
      parts.push(this._t("sell_price", { price: this._cents(price.sell_eur_kwh) }));
    }
    return parts;
  }

  _chart(name, list, scale, nowTs, today, bars, show) {
    const first = list[0].start_ts;
    const slots = Math.round((list[list.length - 1].start_ts - first) / QUARTER) + 1;
    const range = scale.top - scale.bottom;
    const y = (value) => ((scale.top - value) / range) * 100;
    const plot = el("div", {
      id: `plot-${name}`, class: "plot", tabindex: 0, role: "slider",
      "aria-label": this._t("chart", { day: this._t(name).toLowerCase() }),
      "aria-valuemin": 0, "aria-valuemax": list.length - 1,
    });
    const drawing = svg("svg", { viewBox: `0 0 ${slots} 100`, preserveAspectRatio: "none", "aria-hidden": "true" });
    const hours = el("div", { class: "hours", "aria-hidden": "true" });
    for (const price of list) {
      const slot = (price.start_ts - first) / QUARTER;
      const value = price.buy_eur_kwh;
      const when = price.start_ts === nowTs ? " now" : price.start_ts < nowTs ? " past" : "";
      const bar = svg("rect", {
        class: `bar${when}`, x: slot + 0.1, width: 0.8,
        y: y(Math.max(value, 0)), height: Math.max(Math.abs(y(value) - y(0)), 0.5),
      });
      bars.set(price, bar);
      drawing.append(bar);
      const { hour, minute } = this._clockParts(price.start_ts);
      if (minute === 0 && hour % 6 === 0) {
        // "12:00 AM" is too wide for a phone; "12 AM" fits.
        const label = el("span", {}, this._time(price.start_ts).replace(/:00(?=\s)/, ""));
        label.style.left = `${(slot / slots) * 100}%`;
        hours.append(label);
      }
    }
    drawing.append(svg("line", { class: "zero", x1: 0, x2: slots, y1: y(0), y2: y(0) }));
    plot.append(drawing);
    if (list.some((price) => price.start_ts === nowTs)) {
      const mark = el("span", { class: "mark", "aria-hidden": "true" }, this._t("now"));
      mark.style.left = `${(((nowTs - first) / QUARTER + 0.5) / slots) * 100}%`;
      plot.append(mark);
    }

    let index = Math.max(0, list.findIndex((price) => price.start_ts === (this._chosen ?? nowTs)));
    const describe = () => {
      plot.setAttribute("aria-valuenow", index);
      plot.setAttribute("aria-valuetext", this._priceParts(list[index], nowTs, today).join(", "));
    };
    const choose = (next) => {
      index = Math.min(Math.max(next, 0), list.length - 1);
      this._chosen = list[index].start_ts;
      describe();
      show(list[index]);
    };
    describe();
    const point = (event) => {
      const box = plot.getBoundingClientRect();
      const ts = first + Math.floor(((event.clientX - box.left) / box.width) * slots) * QUARTER;
      const nearest = list.reduce((best, price, i) =>
        Math.abs(price.start_ts - ts) < Math.abs(list[best].start_ts - ts) ? i : best, 0);
      choose(nearest);
    };
    plot.addEventListener("pointerdown", point);
    plot.addEventListener("pointermove", point);
    plot.addEventListener("pointerleave", (event) => {
      // A finger leaves the screen after a tap; its reading should stay.
      if (event.pointerType === "mouse") this._readNow(show, bars, nowTs);
    });
    plot.addEventListener("keydown", (event) => {
      const next = {
        ArrowLeft: index - 1, ArrowDown: index - 1, ArrowRight: index + 1, ArrowUp: index + 1,
        PageDown: index - 4, PageUp: index + 4, Home: 0, End: list.length - 1,
      }[event.key];
      if (next === undefined) return;
      event.preventDefault();
      choose(next);
    });
    return el("div", {}, plot, hours);
  }

  _readNow(show, bars, nowTs) {
    this._chosen = undefined;
    const prices = [...bars.keys()];
    show(prices.find((price) => price.start_ts === nowTs) || prices[0]);
  }

  /* Costs */

  _costCard(states) {
    const card = el("section", { class: "card wide" }, el("h2", {}, this._t("costs")));
    const of = (part, day) => states[`${part}_cost_${day}`];
    const days = ["today", "yesterday"];
    if (!["electricity", "gas", "total"].some((part) => days.some((day) => of(part, day)))) {
      card.append(el("p", { class: "muted" }, this._t("no_costs")));
      return card;
    }

    const rows = [];
    const add = (key, values, sum) => {
      if (values.some(isNumber)) rows.push([key, values, sum]);
    };
    for (const [part, items] of Object.entries(COST_ITEMS)) {
      for (const item of items) {
        add(`${part}_${item}`, days.map((day) => {
          const amount = isKnown(of(part, day)) ? of(part, day).attributes[item] : undefined;
          // The attribute holds what feeding in yielded; in a list of costs that counts as negative.
          return item === "feed_in" && isNumber(amount) ? -amount : amount;
        }));
      }
      add(`${part}_total`, days.map((day) => numeric(of(part, day))), true);
    }
    add("total", days.map((day) => numeric(of("total", day))), true);

    const head = el("tr", {}, el("th", { scope: "col" }, this._t("cost_item")));
    for (const day of days) {
      const rough = ["electricity", "gas", "total"].some((part) => of(part, day)?.attributes.approximate === true);
      head.append(el("th", { scope: "col" }, this._t(day),
        rough ? el("small", {}, this._t("approximate")) : undefined));
    }
    const body = el("tbody");
    for (const [key, values, sum] of rows) {
      body.append(el("tr", { class: sum ? "sum" : undefined }, el("th", { scope: "row" }, this._t(key)),
        ...values.map((value) => el("td", {}, isNumber(value) ? this._euros(value) : "–"))));
    }
    card.append(el("table", {}, el("thead", {}, head), body),
      el("p", { class: "muted" }, this._t("costs_source")));
    return card;
  }

  /* Sensors */

  _sensorCard(states) {
    const list = el("div", { class: "sensors" });
    for (const key of AUTOMATION_KEYS) {
      const state = states[key];
      if (!state) continue;
      const name = this._hass.entities[state.entity_id]?.name || state.attributes.friendly_name || state.entity_id;
      const button = el("button", { id: `sensor-${key}`, type: "button" },
        el("span", {}, name), el("small", {}, state.entity_id));
      button.addEventListener("click", () => this._fire("hass-more-info", { entityId: state.entity_id }));
      list.append(button);
    }
    if (!list.childElementCount) return undefined;
    return el("section", { class: "card wide" }, el("h2", {}, this._t("automations")),
      el("p", { class: "muted" }, this._t("automations_hint")), list);
  }

  /* Formatting; times are those of the house, whatever the phone's time zone. */

  _number(value, digits, options = {}) {
    const choice = this._hass.locale?.number_format;
    const locale = choice in NUMBER_LOCALES ? NUMBER_LOCALES[choice] : this._hass.locale?.language || this._language;
    return new Intl.NumberFormat(locale, {
      minimumFractionDigits: digits, maximumFractionDigits: digits, useGrouping: choice !== "none", ...options,
    }).format(Math.abs(value) < 0.5 * 10 ** -digits ? 0 : value);
  }

  _euros(value) {
    return this._number(value, 2, { style: "currency", currency: "EUR" });
  }

  _cents(euros) {
    return `${this._number(euros * 100, 1)} ct`;
  }

  _format(date, options) {
    const choice = this._hass.locale?.time_format;
    const hourCycle = { 12: "h12", 24: "h23" }[choice];
    const locale = choice === "system" ? undefined : this._hass.locale?.language || this._language;
    return new Intl.DateTimeFormat(locale, { timeZone: this._hass.config.time_zone, hourCycle, ...options }).format(date);
  }

  _time(ts) {
    return this._format(new Date(ts * 1000), { hour: "numeric", minute: "2-digit" });
  }

  _dateTime(date) {
    return this._format(date, { weekday: "long", day: "numeric", month: "long", hour: "numeric", minute: "2-digit" });
  }

  _clockParts(ts) {
    const text = new Intl.DateTimeFormat("en-GB", {
      timeZone: this._hass.config.time_zone, hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    }).format(new Date(ts * 1000));
    const [hour, minute] = text.split(":").map(Number);
    return { hour, minute };
  }

  _day(ts) {
    return new Intl.DateTimeFormat("en-CA", {
      timeZone: this._hass.config.time_zone, year: "numeric", month: "2-digit", day: "2-digit",
    }).format(new Date(ts * 1000));
  }
}

if (!customElements.get("fusewatch-panel")) customElements.define("fusewatch-panel", FusewatchPanel);
