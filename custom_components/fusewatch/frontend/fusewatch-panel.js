const TEXTS = {
  nl: {
    menu: "Menu",
    agent: "Agent",
    battery: "Accu",
    normal: "huis op accu",
    hold: "lading vasthouden",
    charge: "laden uit het net",
    sell: "verkopen aan het net",
    none: "geen plan",
    sun_charges: "zon laadt de accu",
    rests: "accu rust",
    not_controlled: "accu wordt niet aangestuurd",
    now: "nu",
    until: "tot {time}",
    from: "vanaf {time} {what}",
    then: "daarna {what}",
    from_time: "vanaf {time}",
    later: "Straks",
    flow: "Stroom nu",
    last_flow: "Laatst gemeten stroom",
    from_grid: "Uit net",
    to_grid: "Naar net",
    from_battery: "Uit de accu",
    to_battery: "In de accu",
    phases: "Fasen",
    no_phase: "geen betrouwbare meting",
    no_phases: "Er is geen recente meting per fase.",
    room: "ruim",
    tight: "krap",
    full: "vol",
    main_fuse: "Hoofdzekering {fuse} A",
    main_fuse_guarded: "Hoofdzekering {fuse} A, bewaakt tot {limit} A",
    main_fuse_limit: "Hoofdzekering {fuse} A, grens {limit} A",
    main_fuse_assumed: "Hoofdzekering: aangenomen {fuse} A",
    per_kwh: "per kWh",
    grid: "Net",
    house: "Huis",
    solar: "Zon",
    offline: "De agent is niet bereikbaar.",
    offline_since: "Laatste meting: {time}.",
    unreachable: "Er zijn nu geen gegevens van Fusewatch. Home Assistant probeert het vanzelf opnieuw.",
    needs_key: "De leessleutel werkt niet meer. Een beheerder kan een nieuwe invullen bij Instellingen, Apparaten en diensten.",
    cheap: "Stroom nu goedkoop",
    car: "Auto nu laden",
    yes: "Ja",
    no: "Nee",
    unknown: "Onbekend",
    price: "Stroomprijs",
    sell_price: "terugleveren {price}",
    today: "Vandaag",
    tomorrow: "Morgen",
    yesterday: "Gisteren",
    no_prices: "De prijzen zijn nu niet bekend.",
    no_tomorrow: "De prijzen van morgen zijn nog niet bekend.",
    chart: "Prijs per kwartier, {day}",
    cheapest_today: "Goedkoopst vanaf nu",
    dearest_today: "Duurst vanaf nu",
    flat_today: "Vanaf nu steeds {price}",
    cheapest_tomorrow: "Goedkoopst",
    dearest_tomorrow: "Duurst",
    flat_tomorrow: "De hele dag {price}",
    cheapest_forecast: "Verwacht goedkoopst",
    dearest_forecast: "Verwacht duurst",
    flat_forecast: "Verwacht de hele dag {price}",
    price_from: "vanaf {price}",
    price_up_to: "tot {price}",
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
    load_failed: "Het scherm kan nu niet worden geopend. Probeer het later opnieuw.",
    no_access: "Je mag de Fusewatch-sensoren niet bekijken. Vraag de beheerder van Home Assistant om toegang.",
    retry: "Opnieuw proberen",
    loading: "Laden…",
    today_kwh: "vandaag {amount}",
    today_in: "vandaag {amount} in",
    today_out: "{amount} uit",
    forecast: "verwachting, de echte prijzen zijn er nog niet",
    forecast_chart: "Verwachte prijs per uur, morgen",
    expected: "verwacht {price}",
    between: "tussen {low} en {high}",
    charge_measured: "accu {percent} gemeten",
    charge_expected: "accu {percent} verwacht",
    solar_share: "{percent} uit zon",
    solar_measured: "Zon gemeten",
    line_measured: "Lading gemeten (% rechts)",
    line_expected: "Lading verwacht (% rechts)",
    gain_today: "Accuwinst vandaag",
    gain_month: "Accuwinst deze maand",
    gain_year: "Accuwinst dit jaar",
    provisional: "voorlopig",
    gain_carried: "Lading die naar morgen gaat: {amount}. Die zit er al in.",
    gain_apart: "Telt niet mee in het totaal hierboven.",
    day: "Verloop van vandaag",
    day_chart: "Gemeten verloop van vandaag",
    measured_at: "Gemeten om {time}",
    charge_level: "Lading",
    no_agents: "Er is nog geen agent. Voeg Fusewatch toe bij Apparaten en diensten.",
  },
  en: {
    menu: "Menu",
    agent: "Agent",
    battery: "Battery",
    normal: "home on battery",
    hold: "hold the charge",
    charge: "charge from the grid",
    sell: "sell to the grid",
    none: "no plan",
    sun_charges: "solar charges the battery",
    rests: "battery at rest",
    not_controlled: "battery is not controlled",
    now: "now",
    until: "until {time}",
    from: "from {time} {what}",
    then: "then {what}",
    from_time: "from {time}",
    later: "Coming up",
    flow: "Power now",
    last_flow: "Last measured power",
    from_grid: "From grid",
    to_grid: "To grid",
    from_battery: "From battery",
    to_battery: "To battery",
    phases: "Phases",
    no_phase: "no reliable measurement",
    no_phases: "There is no recent measurement per phase.",
    room: "room",
    tight: "tight",
    full: "full",
    main_fuse: "Main fuse {fuse} A",
    main_fuse_guarded: "Main fuse {fuse} A, guarded up to {limit} A",
    main_fuse_limit: "Main fuse {fuse} A, limit {limit} A",
    main_fuse_assumed: "Main fuse: assumed {fuse} A",
    per_kwh: "per kWh",
    grid: "Grid",
    house: "Home",
    solar: "Solar",
    offline: "The agent cannot be reached.",
    offline_since: "Last measurement: {time}.",
    unreachable: "There is no data from Fusewatch now. Home Assistant will try again by itself.",
    needs_key: "The read key no longer works. An administrator can enter a new one under Settings, Devices & services.",
    cheap: "Electricity cheap now",
    car: "Charge the car now",
    yes: "Yes",
    no: "No",
    unknown: "Unknown",
    price: "Electricity price",
    sell_price: "feed-in {price}",
    today: "Today",
    tomorrow: "Tomorrow",
    yesterday: "Yesterday",
    no_prices: "The prices are not known now.",
    no_tomorrow: "The prices for tomorrow are not known yet.",
    chart: "Price per quarter of an hour, {day}",
    cheapest_today: "Cheapest from now on",
    dearest_today: "Priciest from now on",
    flat_today: "From now on always {price}",
    cheapest_tomorrow: "Cheapest",
    dearest_tomorrow: "Priciest",
    flat_tomorrow: "{price} all day",
    cheapest_forecast: "Expected cheapest",
    dearest_forecast: "Expected priciest",
    flat_forecast: "Expected {price} all day",
    price_from: "from {price}",
    price_up_to: "up to {price}",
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
    load_failed: "The screen cannot be opened now. Try again later.",
    no_access: "You may not view the Fusewatch sensors. Ask the administrator of Home Assistant for access.",
    retry: "Try again",
    loading: "Loading…",
    today_kwh: "today {amount}",
    today_in: "today {amount} in",
    today_out: "{amount} out",
    forecast: "forecast, the real prices are not there yet",
    forecast_chart: "Expected price per hour, tomorrow",
    expected: "expected {price}",
    between: "between {low} and {high}",
    charge_measured: "battery {percent} measured",
    charge_expected: "battery {percent} expected",
    solar_share: "{percent} from solar",
    solar_measured: "Measured solar",
    line_measured: "Charge measured (% on the right)",
    line_expected: "Charge expected (% on the right)",
    gain_today: "Battery gain today",
    gain_month: "Battery gain this month",
    gain_year: "Battery gain this year",
    provisional: "provisional",
    gain_carried: "Charge carried over to tomorrow: {amount}. That is already included.",
    gain_apart: "Does not count towards the total above.",
    day: "Today so far",
    day_chart: "Measured course of today",
    measured_at: "Measured at {time}",
    charge_level: "Charge",
    no_agents: "There is no agent yet. Add Fusewatch under Devices & services.",
  },
};

const QUARTER = 900;
const HOUR = 3600;
const LIVE_EVERY_MS = 60000;
const MODES = ["normal", "hold", "charge", "sell"];
// What a bar can stand for, with its text; `live.plan` has its own words for the same things.
const KINDS = {
  normal: "normal", sun: "sun_charges", hold: "hold", charge: "charge", sell: "sell", rest: "rests", none: "none",
};
const PLAN_KINDS = { house: "normal", solar: "sun", hold: "hold", charge: "charge", sell: "sell", idle: "rest" };
const DAY_ROWS = { solar: "solar_w", house: "house_w", grid: "grid_w", battery: "battery_w", charge_level: "battery_soc" };
const DAY_TOTALS = {
  solar_today_kwh: "solar", house_today_kwh: "house", grid_import_today_kwh: "from_grid",
  grid_export_today_kwh: "to_grid", battery_charge_today_kwh: "to_battery", battery_discharge_today_kwh: "from_battery",
};
// More steps ahead than this is a list nobody reads.
const STEPS_MAX = 6;
// The history has a point every 5 minutes or so; a longer silence is a gap.
const GAP_S = 900;
// Below this the battery or a line counts as still, as on Live.
const IDLE_W = 50;
// Older figures per phase are not those of now.
const PHASES_MAX_AGE_S = 300;
const LEVELS = ["room", "tight", "full"];
const GUARDED = ["protected", "charging_only"];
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
/* Fusewatch colours, the same as on Live: first the drawing, then the bars. */
:host {
  --fw-card: #fffdf8; --fw-ink: #1d1b17; --fw-mute: #786f62; --fw-track: #ebe5d8;
  --fw-solar: #dd8f00; --fw-grid: #3a76b6; --fw-house: #0f9772; --fw-battery: #7357d2;
  --fw-charge: #a48ff7; --fw-sell: #6fa9e2; --fw-normal: #34c28f; --fw-hold: #f472b6; --fw-none: #5d7189;
  --fw-solar-battery: #f8b63d; --fw-solar-house: #fce3ad;
  --fw-room: #3f9b62; --fw-tight: #e08300; --fw-full: #c8402a;
}
:host(.dark) {
  --fw-card: #191c22; --fw-ink: #edf0f5; --fw-mute: #98a1ad; --fw-track: #2c323c;
  --fw-solar: #f8b63d; --fw-grid: #6fa9e2; --fw-house: #3fc99d; --fw-battery: #a48ff7;
  --fw-none: #6a6358;
  --fw-room: #4fbf7c; --fw-tight: #f5a524; --fw-full: #f06a4f;
}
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
h1 { margin: 0; font-size: 20px; font-weight: 400; }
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
.page {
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
.card.flow { background: var(--fw-card); }
.flow svg { display: block; width: 100%; max-width: 400px; margin: 0 auto; overflow: visible; }
.solar { --c: var(--fw-solar); } .grid { --c: var(--fw-grid); }
.house { --c: var(--fw-house); } .battery { --c: var(--fw-battery); }
.node { fill: var(--fw-card); stroke: var(--c, var(--fw-ink)); stroke-width: 2; }
.icon { fill: none; stroke: var(--c, var(--fw-ink)); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.watts { font-size: 23px; font-weight: 700; fill: var(--fw-ink); }
.label { font-size: 12.5px; font-weight: 500; letter-spacing: .07em; fill: var(--fw-mute); }
.middle { text-anchor: middle; }
.total { font-size: 12px; fill: var(--fw-mute); font-variant-numeric: tabular-nums; }
.soc { font-size: 21px; font-weight: 700; fill: var(--c); }
.tube { stroke: var(--c); stroke-linecap: round; }
.idle .tube { stroke: var(--fw-track); }
.dots { stroke: #fff; stroke-linecap: round; stroke-dasharray: 0 18; animation: stream linear infinite; }
.reverse .dots { animation-direction: reverse; }
.track, .filled { fill: none; stroke: var(--fw-track); stroke-width: 7; }
.filled { stroke: var(--c); stroke-linecap: round; }
.dim .watts { fill: var(--fw-mute); }
.dim .filled, .dim .soc { opacity: .5; }
@keyframes stream { to { stroke-dashoffset: -18; } }
@media (prefers-reduced-motion: reduce) { .dots { animation: none; } }
.phases { max-width: 400px; margin: 16px auto 0; padding-top: 12px; border-top: 1px solid var(--fw-track); color: var(--fw-ink); }
.phases .muted { color: var(--fw-mute); }
.phases ul { margin: 0 0 12px; padding: 0; list-style: none; }
.phase { display: grid; grid-template-columns: 1fr auto; gap: 2px 12px; padding: 6px 0; font-variant-numeric: tabular-nums; }
.phase strong { margin-right: 4px; font-weight: 600; }
.gauge { grid-column: 1 / -1; height: 10px; border-radius: 5px; overflow: hidden; background: var(--fw-track); }
.load { --c: var(--fw-mute); height: 100%; background: var(--c); }
.load.room { --c: var(--fw-room); } .load.tight { --c: var(--fw-tight); } .load.full { --c: var(--fw-full); }
.load.feeding { background: repeating-linear-gradient(135deg, var(--c) 0 4px, transparent 4px 8px); }
.phase .flowing { text-align: right; }
.fuse { font-size: 13px; }
.advice { display: flex; flex-direction: column; justify-content: center; }
.doing { display: flex; align-items: center; gap: 8px; font-size: 20px; font-weight: 500; }
.swatch { flex: none; display: inline-block; width: 12px; height: 12px; border-radius: 3px; background: var(--mode); }
.moment { display: grid; grid-template-columns: 1fr auto; gap: 2px 16px; align-items: baseline; padding: 12px 0; }
.moment + .moment { border-top: 1px solid var(--divider-color); }
.moment:first-child { padding-top: 0; }
.moment:last-child { padding-bottom: 0; }
.moment h2 { margin: 0; }
.moment p { grid-column: 1 / -1; }
.answer { font-size: 20px; font-weight: 500; }
.answer.on { padding: 0 12px; border-radius: 16px; color: var(--text-primary-color); background: var(--primary-color); }
.changed { margin-top: 4px; }
.steps { grid-column: 1 / -1; display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; margin: 4px 0 0; padding: 0; list-style: none; }
.step { display: grid; grid-column: 1 / -1; grid-template-columns: subgrid; font-variant-numeric: tabular-nums; }
.step .swatch { margin-right: 8px; }
.reading { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 10px; }
.reading strong { font-size: 20px; font-weight: 500; font-variant-numeric: tabular-nums; }
.charts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px 24px; margin-top: 12px; }
.charts h3 { margin: 0 0 4px; font-size: 14px; font-weight: 500; }
.charts h3 span { font-size: 12px; font-weight: 400; }
.extremes { display: grid; grid-template-columns: 1fr auto; gap: 0 12px; font-variant-numeric: tabular-nums; }
.extremes strong { font-weight: 500; text-align: right; }
.scaled { position: relative; padding-right: 36px; }
.priced { position: relative; margin-top: 26px; padding-left: 42px; }
.priced.scaled { padding-right: 42px; }
.scale { position: absolute; top: 0; right: 0; height: 150px; font-size: 11px; line-height: 14px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
.cents { right: auto; left: 0; width: 36px; }
.scale span { position: absolute; right: 0; transform: translateY(-50%); white-space: nowrap; }
.plot { position: relative; height: 150px; border-radius: 4px; cursor: crosshair; touch-action: pan-y; }
.plot svg { display: block; width: 100%; height: 100%; overflow: visible; }
.normal { --mode: var(--fw-normal); } .hold { --mode: var(--fw-hold); } .charge { --mode: var(--fw-charge); }
.sun { --mode: var(--fw-solar); }
.sell { --mode: var(--fw-sell); } .rest { --mode: var(--fw-none); } .none { --mode: var(--fw-mute); }
.bar { fill: var(--mode); }
.bar.past { opacity: .4; }
.bar.chosen { fill: var(--primary-text-color); opacity: 1; }
.bar.forecast { fill: var(--fw-mute); fill-opacity: .12; stroke: var(--fw-mute); stroke-width: 1; stroke-dasharray: 3 2; vector-effect: non-scaling-stroke; }
.bar.forecast.chosen { fill-opacity: .4; }
.band { display: none; fill: var(--primary-text-color); opacity: .45; }
.bar.chosen + .band { display: inline; }
.solar-part { fill: var(--fw-solar-battery); }
.solar-part.for-house { fill: var(--fw-solar-house); }
.bar.chosen + .solar-parts { opacity: .3; }
.charge-line, .halo { fill: none; stroke: var(--primary-text-color); stroke-width: 2; stroke-linejoin: round; vector-effect: non-scaling-stroke; pointer-events: none; }
.halo { stroke: var(--card-background-color); stroke-width: 5; opacity: .6; }
.expected { stroke-dasharray: 5 4; }
.legend { display: flex; flex-wrap: wrap; gap: 4px 16px; margin-top: 12px; color: var(--secondary-text-color); font-size: 12px; }
.legend span { display: inline-flex; align-items: center; gap: 6px; }
.swatch.solar-parts { background: linear-gradient(var(--fw-solar-house) 60%, var(--fw-solar-battery) 60%); }
.sample { width: 18px; border-top: 2px solid var(--primary-text-color); }
.sample.dashed { border-top-style: dashed; }
.level { stroke: var(--divider-color); stroke-width: 1; vector-effect: non-scaling-stroke; }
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
.gain { display: grid; grid-template-columns: 1fr auto; gap: 2px 16px; align-items: baseline; margin-top: 16px; padding: 12px; border: 1px solid var(--divider-color); border-radius: 8px; }
.gain h3 { margin: 0; font-size: 14px; font-weight: 500; }
.gain strong { text-align: right; font-size: 16px; font-weight: 500; font-variant-numeric: tabular-nums; }
.gain strong.muted { font-weight: 400; }
.gain p { grid-column: 1 / -1; }
.day-totals { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 12px; margin-top: 12px; }
.day-totals span { display: block; color: var(--secondary-text-color); }
.day-totals strong { font-size: 16px; font-weight: 500; font-variant-numeric: tabular-nums; }
.reading-time { margin-top: 20px; font-size: 16px; }
.reading-time strong { font-weight: 500; font-variant-numeric: tabular-nums; }
.day { margin-top: -4px; border-radius: 4px; cursor: crosshair; touch-action: pan-y; }
.row { --c: var(--fw-battery); margin-top: 12px; }
.row.solar { --c: var(--fw-solar); } .row.grid { --c: var(--fw-grid); } .row.house { --c: var(--fw-house); }
.row-head { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.row-head .swatch { background: var(--c); }
.row-head strong { font-weight: 500; font-variant-numeric: tabular-nums; }
.day .scaled { padding-right: 52px; }
.row .scale { height: 64px; }
.track-plot { position: relative; height: 64px; }
.track-plot svg { display: block; width: 100%; height: 100%; overflow: visible; }
.run { fill: none; stroke: var(--c); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; vector-effect: non-scaling-stroke; }
.area { fill: var(--c); opacity: .18; }
.cursor { position: absolute; top: -3px; bottom: -3px; border-left: 1px dashed var(--primary-text-color); opacity: .7; pointer-events: none; }
summary { cursor: pointer; font-size: 16px; font-weight: 500; }
summary + p { margin-top: 8px; }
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
  .page { grid-template-columns: minmax(0, 1fr); gap: 12px; padding: 12px; }
  .charts { grid-template-columns: minmax(0, 1fr); gap: 24px; }
  /* Room for a longer sentence, so the bars stay put under a finger. */
  .reading { align-content: flex-start; min-height: 70px; }
  .reading strong { flex-basis: 100%; }
}
@media (max-width: 480px) {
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

const ICONS = {
  solar: "M12 7.8a4.2 4.2 0 1 0 0 8.4 4.2 4.2 0 0 0 0-8.4M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6",
  house: "M3.5 10.5 12 3.8l8.5 6.7M5.5 9v11h13V9M10 20v-5.5h4V20",
  grid: "M8.2 21 12 3l3.8 18M5 7.5h14M6.2 12h11.6M9.4 15.5l5.9 5.5M14.6 15.5 8.7 21",
  battery: "M5.2 7h11.6a2.2 2.2 0 0 1 2.2 2.2v5.6a2.2 2.2 0 0 1-2.2 2.2H5.2A2.2 2.2 0 0 1 3 14.8V9.2A2.2 2.2 0 0 1 5.2 7M21 10.5v3",
  agent: "M6 3h12a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2M8 8v4M12 8v4M16 8v4M7.5 16h9",
};
// The drawing of Live: where each circle, its line (drawn the way positive power runs) and its text are.
const NODES = {
  solar: { x: 179, y: 42, line: [179, 74, 179, 128], text: [228, 46], anchor: "start", totals: { solar_today_kwh: "today_kwh" } },
  house: { x: 52, y: 158, line: [149, 158, 84, 158], text: [52, 220], anchor: "middle", totals: { house_today_kwh: "today_kwh" } },
  grid: {
    x: 300, y: 158, line: [268, 158, 209, 158], text: [300, 220], anchor: "middle",
    totals: { grid_import_today_kwh: "today_in", grid_export_today_kwh: "today_out" },
  },
  battery: { x: 179, y: 310, line: [179, 264, 179, 188], text: [228, 314], anchor: "start" },
};
const DIRECTIONS = { grid: ["from_grid", "to_grid"], battery: ["from_battery", "to_battery"] };

const capital = (text) => text.charAt(0).toUpperCase() + text.slice(1);
const isNumber = (value) => typeof value === "number" && Number.isFinite(value);
const isKnown = (state) => state && !["unavailable", "unknown"].includes(state.state);

const list = (value) => (Array.isArray(value) ? value : []);
const quartersOf = ({ start_ts: ts, length }) => Array.from({ length: length / QUARTER }, (_, i) => ts + i * QUARTER);

// What Live says beyond the figures: the drawing and the plan already show those, with the sentence before them.
function beyondFigures(headline) {
  const sentences = typeof headline === "string" ? headline.match(/\S.*?(?:[.!?](?=\s|$)|$)/g) || [] : [];
  while (sentences.some((sentence) => /\d/.test(sentence))) sentences.shift();
  return sentences.join(" ");
}

// The first round number at or above the value, as on Live.
function roundUp(value) {
  const step = 10 ** Math.floor(Math.log10(value));
  return [1, 1.5, 2, 3, 5, 7.5, 10].find((times) => value <= times * step) * step;
}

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
    this._refused = false;
    this._unreachable = false;
    this._entryId = undefined;
    this._live = undefined;
    this._showDay = true;
    this._showSensors = false;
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

  connectedCallback() {
    if (this._hass) this._loadAgents();
    // The marker for now also moves when no entity changes.
    this._clock = setInterval(() => {
      if (this._unreachable || this._needsKey()) this._loadAgents();
      this._update();
    }, 15000);
    this._liveClock = setInterval(() => this._loadLive(), LIVE_EVERY_MS);
  }

  disconnectedCallback() {
    clearInterval(this._clock);
    clearInterval(this._liveClock);
  }

  _t(key, values = {}) {
    return TEXTS[this._language][key].replace(/\{(\w+)\}/g, (_, name) => values[name]);
  }

  async _loadAgents() {
    if (this._loadingAgents) return;
    this._loadingAgents = true;
    try {
      this._agents = await this._hass.callWS({ type: "fusewatch/agents" });
      this._agentsFailed = false;
      this._refused = false;
    } catch (error) {
      this._agentsFailed = true;
      this._refused = error?.code === "unauthorized";
      if (this._refused) this._agents = undefined;
    }
    this._loadingAgents = false;
    if (!this._agents?.some((agent) => agent.entry_id === this._entryId)) {
      this._choose(this._agents?.[0]?.entry_id);
    }
    this._update(true);
    this._loadLive();
  }

  _choose(entryId) {
    this._entryId = entryId;
    this._live = undefined;
    this._chosen = undefined;
    this._moment = undefined;
  }

  // Older versions of the integration do not know this command; then the page goes without.
  async _loadLive() {
    const entryId = this._entryId;
    if (!entryId) return;
    let answer;
    try {
      answer = await this._hass.callWS({ type: "fusewatch/live", entry_id: entryId });
    } catch {
      return;
    }
    if (entryId !== this._entryId) return;
    this._live = answer?.live || answer?.fuse ? answer : undefined;
    this._update();
  }

  // Data that came in before midnight says nothing about today.
  _liveData() {
    const { live, received_ts: received } = this._live || {};
    if (!live) return {};
    if (!isNumber(received) || this._day(received) === this._day(Date.now() / 1000)) return live;
    return Object.fromEntries(Object.entries(live).filter(([key]) => !/_today_|carry_over|battery_gain_/.test(key)));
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
      this._language, this._narrow, this._entryId, this._agents, this._agentsFailed, this._live, this._phasesCurrent(states),
      this._hass.dockedSidebar, this._hass.kioskMode, this._hass.themes?.darkMode, this._hass.locale, this._hass.config?.time_zone,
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
      this._main = el("main");
      this.shadowRoot.append(el("style", {}, STYLE), this._header, this._main);
    }
    this._drawHeader();
    this.classList.toggle("dark", this._hass.themes?.darkMode === true);

    if (this._refused) {
      this._message(this._t("no_access"));
    } else if (!this._agents) {
      this._message(this._t(this._agentsFailed ? "load_failed" : "loading"),
        this._agentsFailed ? () => this._loadAgents() : undefined);
    } else if (!this._entryId) {
      this._message(this._t("no_agents"));
    } else {
      this._drawPage(states);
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
      this._language, this._narrow, this._entryId, this._agents,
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

    parts.push(el("h1", {}, "Fusewatch"));

    if (this._agents?.length > 1) {
      const select = el("select", { id: "agent", "aria-label": this._t("agent") });
      for (const agent of this._agents) select.append(el("option", { value: agent.entry_id }, agent.name));
      select.value = this._entryId;
      select.addEventListener("change", () => {
        this._choose(select.value);
        this._update();
        this._loadLive();
      });
      parts.push(select);
    }
    this._header.replaceChildren(...parts);
    if (focused) this.shadowRoot.getElementById(focused)?.focus();
  }

  _fire(type, detail = {}) {
    this.dispatchEvent(new CustomEvent(type, { detail, bubbles: true, composed: true }));
  }

  /* Page */

  _drawPage(states) {
    const scroll = this._main.scrollTop;
    const focused = this.shadowRoot.activeElement?.id;
    const grid = el("div", { class: "page" });
    grid.append(...[
      this._notice(states),
      this._flowCard(states),
      this._adviceCard(states),
      this._priceCard(states),
      this._costCard(states),
      this._dayCard(),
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

  /* Power now */

  _flowCard(states) {
    const live = states.agent_online?.state !== "off" && !this._unreachable;
    const drawing = svg("svg", { class: live ? "" : "dim", viewBox: "0 4 358 356", role: "img" });
    const spoken = [];
    const data = this._liveData();
    for (const [name, node] of Object.entries(NODES)) {
      const watts = numeric(states[`${name}_power`]);
      const running = live && Math.abs(watts ?? 0) >= IDLE_W;
      drawing.append(this._line(name, node, running ? watts : 0));

      const group = svg("g", { class: name });
      const soc = name === "battery" ? numeric(states.battery_soc) : undefined;
      if (name === "battery") {
        const ring = { cx: node.x, cy: node.y, r: 40, pathLength: 100, transform: `rotate(-90 ${node.x} ${node.y})` };
        const filled = Math.min(Math.max(soc ?? 0, 0), 100);
        group.append(svg("circle", { class: "track", ...ring }));
        if (filled) group.append(svg("circle", { class: "filled", ...ring, "stroke-dasharray": `${filled} 100` }));
        const percent = svg("text", { class: "soc middle", x: node.x, y: node.y + 14 });
        percent.append(soc === undefined ? "–" : `${this._number(soc, 0)}%`);
        group.append(percent, this._icon(name, node.x, node.y - 15, 22));
      } else {
        group.append(svg("circle", { class: "node", cx: node.x, cy: node.y, r: 30 }), this._icon(name, node.x, node.y, 30));
      }
      const shown = watts === undefined ? "–" : this._watts(DIRECTIONS[name] ? Math.abs(watts) : watts);
      const label = this._t(running && DIRECTIONS[name] ? DIRECTIONS[name][watts > 0 ? 0 : 1] : name);
      const [x, y] = node.text;
      const place = node.anchor === "middle" ? " middle" : "";
      const value = svg("text", { class: `watts${place}`, x, y });
      value.append(shown);
      const caption = svg("text", { class: `label${place}`, x, y: y + 19 });
      caption.append(label.toUpperCase());
      group.append(value, caption);
      const extra = Object.entries(node.totals || {}).filter(([key]) => isNumber(data[key]))
        .map(([key, text]) => this._t(text, { amount: this._kwh(data[key]) }));
      if (name === "battery" && !this._unreachable) {
        const inside = [
          isNumber(data.battery_kwh) ? this._kwh(data.battery_kwh) : "",
          isNumber(data.battery_temp_c) ? `${this._number(data.battery_temp_c, 0)} °C` : "",
        ].filter(Boolean).join(" · ");
        if (inside) extra.push(inside);
      }
      extra.forEach((text, i) => {
        const line = svg("text", { class: `total${place}`, x, y: y + 37 + i * 16 });
        line.append(text);
        group.append(line);
      });
      drawing.append(group);
      spoken.push([`${label} ${shown}${soc === undefined ? "" : ` (${this._number(soc, 0)}%)`}`, ...extra].join(", "));
    }
    drawing.append(svg("rect", { class: "node", x: 149, y: 128, width: 60, height: 60, rx: 14 }),
      this._icon("agent", 179, 158, 30));
    drawing.setAttribute("aria-label", `${this._t(live ? "flow" : "last_flow")}: ${spoken.join("; ")}`);
    return el("section", { class: "card flow" }, drawing, this._phases(states));
  }

  _phasesCurrent(states) {
    const measured = this._live?.fuse?.measured_ts;
    return states.agent_online?.state !== "off" && isNumber(measured) && Date.now() / 1000 - measured <= PHASES_MAX_AGE_S;
  }

  _phases(states) {
    const data = this._live?.fuse;
    const phases = list(data?.phases).filter(Boolean);
    if (this._unreachable || (!phases.length && !data?.protection_text)) return undefined;
    const current = this._phasesCurrent(states);
    const block = el("div", { class: "phases" }, el("h2", {}, this._t("phases")));
    if (phases.length) {
      block.append(current
        ? el("ul", { role: "list" }, ...phases.map((phase) => this._phase(phase, data.limit_a ?? data.assumed_fuse_a ?? data.fuse_a)))
        : el("p", { class: "muted" }, this._t("no_phases")));
    }
    const line = [this._fuseText(data, current || !phases.length), data.protection_text].filter(Boolean).join(" · ");
    if (line) block.append(el("p", { class: "fuse muted" }, line));
    return block;
  }

  _phase({ name, amp, watt, level }, limit) {
    const row = el("li", { class: "phase" });
    if (!isNumber(amp)) {
      row.append(el("strong", {}, String(name)), el("span", { class: "muted" }, this._t("no_phase")));
      return row;
    }
    const known = LEVELS.includes(level);
    const feeding = watt < 0;
    row.append(
      el("span", {}, el("strong", {}, `${name} `), `${this._number(amp, 1)} A`,
        known ? el("span", { class: "muted" }, ` ${this._t(level)}`) : undefined),
    );
    if (isNumber(watt)) {
      const direction = watt ? `${this._t(feeding ? "to_grid" : "from_grid").toLowerCase()} ` : "";
      row.append(el("span", { class: "flowing" }, `${direction}${this._watts(Math.abs(watt))}`));
    }
    if (limit > 0) {
      const load = el("div", { class: `load${known ? ` ${level}` : ""}${feeding ? " feeding" : ""}` });
      load.style.width = `${Math.min(amp / limit, 1) * 100}%`;
      row.append(el("div", { class: "gauge", "aria-hidden": "true" }, load));
    }
    return row;
  }

  // Only says that the limit is guarded when the portal says so.
  _fuseText({ fuse_a: fuse, limit_a: limit, assumed_fuse_a: assumed, protection }, current) {
    if (isNumber(assumed)) return this._t("main_fuse_assumed", { fuse: this._number(assumed, 0) });
    if (!isNumber(fuse)) return "";
    if (!isNumber(limit)) return this._t("main_fuse", { fuse: this._number(fuse, 0) });
    return this._t(current && GUARDED.includes(protection) ? "main_fuse_guarded" : "main_fuse_limit", {
      fuse: this._number(fuse, 0), limit: this._number(limit, Number.isInteger(limit) ? 0 : 1),
    });
  }

  _line(name, node, watts) {
    const [x1, y1, x2, y2] = node.line;
    const group = svg("g", { class: `${name}${watts ? "" : " idle"}${watts < 0 ? " reverse" : ""}` });
    // Thicker and faster with more power; 10 kW is the most it shows.
    const part = Math.min(1, Math.sqrt(Math.abs(watts) / 10000));
    const width = 3 + 13 * part;
    group.append(svg("line", { class: "tube", x1, y1, x2, y2, "stroke-width": width }));
    if (watts) {
      const dots = svg("line", { class: "dots", x1, y1, x2, y2, "stroke-width": Math.max(2.4, width * 0.36) });
      const duration = 18 / (14 + 52 * part);
      dots.style.animationDuration = `${duration}s`;
      // Every drawing is a new one; this lets the dots go on where they were.
      dots.style.animationDelay = `${-((Date.now() / 1000) % duration)}s`;
      group.append(dots);
    }
    return group;
  }

  _icon(name, x, y, size) {
    const scale = size / 24;
    return svg("path", {
      class: "icon", d: ICONS[name], transform: `translate(${x - size / 2} ${y - size / 2}) scale(${scale})`,
    });
  }

  /* Plan and advice */

  _plan(states) {
    return new Map(list(isKnown(states.mode) ? states.mode.attributes.quarters : undefined)
      .filter((quarter) => isNumber(quarter?.start_ts) && MODES.includes(quarter.mode))
      .map((quarter) => [quarter.start_ts, quarter.mode]));
  }

  // The colour of each quarter. The past is what was measured; ahead, the schedule that was sent
  // decides, and the plan only tells what following the house comes down to.
  _kinds(plan, nowTs) {
    const kinds = new Map(plan);
    for (const { start_ts: ts, state } of list(this._liveData().plan).filter(Boolean)) {
      const kind = PLAN_KINDS[state];
      if (!kind) continue;
      const follows = ["normal", "sun", "rest"].includes(kind) && plan.get(ts) === "normal";
      if (ts < nowTs || follows || (plan.size && !plan.has(ts))) kinds.set(ts, kind);
    }
    return kinds;
  }

  // Per quarter that is over; less than half a percent is not worth drawing.
  _solar(nowTs) {
    const solar = new Map();
    for (const part of list(this._liveData().solar_measured)) {
      if (!isNumber(part?.start_ts) || part.start_ts >= nowTs) continue;
      if (!isNumber(part.battery) || !isNumber(part.house)) continue;
      const battery = Math.min(1, Math.max(0, part.battery));
      const house = Math.min(1 - battery, Math.max(0, part.house));
      if (battery + house >= 0.005) solar.set(part.start_ts, { battery, house });
    }
    return solar;
  }

  // The charge in % at the end of each quarter: measured before now, expected from now on.
  _charges(nowTs) {
    const data = this._liveData();
    const charges = { measured: new Map(), expected: new Map(), start: undefined };
    for (const point of list(data.history)) {
      if (!isNumber(point?.battery_soc) || !isNumber(point.start_ts)) continue;
      const quarter = Math.floor(point.start_ts / QUARTER) * QUARTER;
      if (quarter < nowTs) charges.measured.set(quarter, point.battery_soc);
    }
    for (const quarter of list(data.plan)) {
      if (!isNumber(quarter?.start_ts)) continue;
      if (quarter.start_ts < nowTs) {
        if (isNumber(quarter.soc_measured)) charges.measured.set(quarter.start_ts, quarter.soc_measured);
      } else if (isNumber(quarter.soc_end)) {
        charges.expected.set(quarter.start_ts, quarter.soc_end);
        if (quarter.start_ts === nowTs && isNumber(quarter.soc_start)) charges.start = quarter.soc_start;
      }
    }
    return charges;
  }

  // What the battery does now, until when, and what comes next.
  _doing(states) {
    if (states.agent_online?.state === "off") return undefined;
    const plan = this._plan(states);
    const nowTs = Math.floor(Date.now() / 1000 / QUARTER) * QUARTER;
    const mode = plan.get(nowTs) ?? (isKnown(states.mode) ? states.mode.state : undefined);
    if (mode === "none") return { mode, what: this._t("not_controlled") };
    if (!MODES.includes(mode)) return undefined;

    let end = nowTs;
    while (plan.get(end) === mode) end += QUARTER;
    const next = plan.get(end);
    const time = next && this._time(end);
    const until = next && this._t("until", {
      // A bare time more than half a day ahead could be taken for today.
      time: this._day(end) !== this._day(nowTs) && end - nowTs > 43200
        ? `${this._t("tomorrow").toLowerCase()} ${time}` : time,
    });

    // Following the house also means: charge from the sun, or rest when empty.
    const watts = states.agent_online?.state === "on" ? numeric(states.battery_power) : undefined;
    if (mode === "normal" && watts < IDLE_W) {
      const charging = watts <= -IDLE_W;
      return {
        mode: charging ? "sun" : "rest",
        what: this._t(charging ? "sun_charges" : "rests"),
        then: next && this._t("from", { time, what: this._t(next) }),
      };
    }
    return { mode, what: this._t(mode), until, then: next && this._t("then", { what: this._t(next) }) };
  }

  // What comes after the step that runs now, from the same source as the colours in the chart.
  _steps(states) {
    if (states.agent_online?.state === "off" || states.mode?.state === "none") return [];
    const nowTs = Math.floor(Date.now() / 1000 / QUARTER) * QUARTER;
    const kinds = this._kinds(this._plan(states), nowTs);
    const quarters = list(this._liveData().plan)
      .filter((quarter) => isNumber(quarter?.start_ts) && quarter.start_ts >= nowTs)
      .sort((a, b) => a.start_ts - b.start_ts);
    const steps = [];
    for (const { start_ts: ts, state } of quarters) {
      const kind = kinds.get(ts) ?? PLAN_KINDS[state];
      const last = steps[steps.length - 1];
      if (!kind) continue;
      if (last?.end === ts && last.kind === kind) last.end += QUARTER;
      else steps.push({ kind, start: ts, end: ts + QUARTER });
    }
    // Where the plan ends is not where the last step ends.
    if (steps.length) steps[steps.length - 1].end = undefined;
    return steps.filter(({ start }) => start > nowTs).slice(0, STEPS_MAX);
  }

  _stepTime({ start, end }) {
    const day = this._day(start) === this._day(Date.now() / 1000) ? "" : `${this._t("tomorrow").toLowerCase()} `;
    const time = this._time(start);
    return `${day}${end ? `${time}–${this._time(end)}` : this._t("from_time", { time })}`;
  }

  _adviceCard(states) {
    const card = el("section", { class: "card advice" });
    const doing = this._doing(states);
    const current = states.agent_online?.state === "on";
    const { headline, plan_changed_ts: changedTs, plan_changed_text: changed } = current ? this._liveData() : {};
    const warning = beyondFigures(headline);
    const steps = this._steps(states);
    if (warning) card.append(el("div", { class: "moment" }, el("p", {}, warning)));
    // Live tells this for an hour; data that stopped coming in must not stretch that.
    const changedLine = changed && Date.now() / 1000 - changedTs < HOUR
      ? el("p", { class: "muted changed" }, String(changed)) : undefined;
    if (doing) {
      const now = capital(this._t("now"));
      card.append(el("div", { class: "moment" },
        el("h2", {}, doing.until ? `${now} ${doing.until}` : now),
        el("p", { class: "doing" }, el("i", { class: `swatch ${doing.mode}` }), capital(doing.what)),
        doing.then && !steps.length ? el("p", { class: "muted" }, doing.then) : undefined, changedLine));
    } else if (changedLine) {
      card.append(el("div", { class: "moment" }, changedLine));
    }
    if (steps.length) {
      card.append(el("div", { class: "moment" }, el("h2", {}, this._t("later")),
        el("ul", { class: "steps" }, ...steps.map((step) => el("li", { class: "step" },
          el("span", {}, el("i", { class: `swatch ${step.kind}` }), this._stepTime(step)),
          el("span", {}, this._t(KINDS[step.kind])))))));
    }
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

  _priceCard(states) {
    const state = states.price_now;
    const card = el("section", { class: "card wide" }, el("h2", {}, this._t("price")));
    const listed = isKnown(state) || state?.state === "unknown" ? state.attributes.prices : undefined;
    const usable = (prices, length) => list(prices)
      .filter((price) => isNumber(price?.start_ts) && isNumber(price.buy_eur_kwh))
      .map((price) => ({ ...price, length }))
      .sort((a, b) => a.start_ts - b.start_ts);
    const nowTs = Math.floor(Date.now() / 1000 / QUARTER) * QUARTER;
    const today = this._day(nowTs);
    const days = { today: [], tomorrow: [] };
    for (const price of usable(listed, QUARTER)) {
      const day = this._day(price.start_ts);
      if (day === today) days.today.push(price);
      else if (day > today) days.tomorrow.push(price);
    }
    if (!days.tomorrow.length) {
      days.tomorrow = usable(this._liveData().price_forecast, HOUR)
        .filter((price) => this._day(price.start_ts) > today)
        .map((price) => ({ ...price, forecast: true }));
    }
    if (!days.today.length && !days.tomorrow.length) {
      card.append(el("p", { class: "muted" }, this._t("no_prices")));
      return card;
    }

    const plan = this._plan(states);
    const kinds = this._kinds(plan, nowTs);
    const charges = this._charges(nowTs);
    const solar = this._solar(nowTs);
    const all = [...days.today, ...days.tomorrow];
    const values = all.flatMap((price) => [price.buy_eur_kwh, price.low_eur_kwh, price.high_eur_kwh]).filter(isNumber);
    const scale = this._priceScale(values);
    const reading = el("div", { class: "reading" });
    const charts = el("div", { class: "charts" });
    const bars = new Map();
    const describe = (price) => this._priceParts(price, nowTs, today, kinds.get(price.start_ts), charges, solar);
    const show = (price) => {
      for (const [item, bar] of bars) bar.classList.toggle("chosen", item === price && item.start_ts !== nowTs);
      const [main, rest] = describe(price);
      reading.replaceChildren(el("strong", {}, main), el("span", { class: "muted" }, rest));
    };
    for (const [name, prices] of Object.entries(days)) {
      const title = el("h3", {}, this._t(name));
      if (prices[0]?.forecast) title.append(el("span", { class: "muted" }, ` · ${this._t("forecast")}`));
      charts.append(el("div", {}, title, this._extremes(name, prices, nowTs), prices.length
        ? this._chart(name, prices, scale, nowTs, kinds, charges, solar, bars, show, describe)
        : el("p", { class: "muted" }, this._t(name === "today" ? "no_prices" : "no_tomorrow"))));
    }
    const chosen = all.find((price) => price.start_ts === this._chosen)
      || all.find((price) => price.start_ts === nowTs) || all[0];
    show(chosen);
    card.append(reading, charts);

    const real = all.filter((price) => !price.forecast);
    const pastKnown = real.some((price) => price.start_ts < nowTs && kinds.has(price.start_ts));
    const shown = new Set(real.filter((price) => (price.start_ts < nowTs ? pastKnown : plan.size))
      .map((price) => kinds.get(price.start_ts) ?? "none"));
    const legend = Object.keys(KINDS).filter((kind) => shown.has(kind))
      .map((kind) => el("span", {}, el("i", { class: `swatch ${kind}` }), capital(this._t(KINDS[kind]))));
    if (real.some((price) => price.buy_eur_kwh && this._solarShare(price, solar))) {
      legend.push(el("span", {}, el("i", { class: "swatch solar-parts" }), this._t("solar_measured")));
    }
    for (const [line, style] of [["measured", "sample"], ["expected", "sample dashed"]]) {
      if (real.some((price) => charges[line].has(price.start_ts))) {
        legend.push(el("span", {}, el("i", { class: style }), this._t(`line_${line}`)));
      }
    }
    if (legend.length) card.append(el("div", { class: "legend" }, ...legend));
    return card;
  }

  // From a round number of cents below the lowest price to one above the highest, never without zero.
  _priceScale(values) {
    const [low, high] = [Math.min(0, ...values) * 100, Math.max(0.01, ...values) * 100];
    const rough = (high - low) / 5;
    const unit = 10 ** Math.floor(Math.log10(rough));
    const step = [1, 2, 5, 10].find((times) => rough <= times * unit + 1e-9) * unit;
    const [first, last] = [Math.floor(low / step + 1e-9), Math.ceil(high / step - 1e-9)];
    const levels = Array.from({ length: last - first + 1 }, (_, i) => ((last - i) * step) / 100);
    return { levels, top: levels[0], bottom: levels[levels.length - 1], digits: step < 1 ? 1 : 0 };
  }

  // The cheapest and the dearest hours in words; of today only what is still to come.
  _extremes(name, prices, nowTs) {
    const ahead = prices.filter((price) => price.start_ts + price.length > nowTs);
    if (!ahead.length) return undefined;
    const kind = ahead[0].forecast ? "forecast" : name;
    const values = ahead.map((price) => price.buy_eur_kwh);
    const [low, high] = [Math.min(...values), Math.max(...values)];
    if (this._cents(low) === this._cents(high)) {
      return el("p", { class: "extremes" }, this._t(`flat_${kind}`, { price: this._cents(low) }));
    }
    // Hours that hardly differ from the best or the worst price belong to it.
    const near = (high - low) / 10;
    const row = (label, value, bound) => {
      const fits = (price) => price && Math.abs(price.buy_eur_kwh - value) <= near;
      let from = values.indexOf(value);
      let to = from;
      while (fits(ahead[from - 1]) && ahead[from - 1].start_ts + ahead[from - 1].length === ahead[from].start_ts) from -= 1;
      while (fits(ahead[to + 1]) && ahead[to].start_ts + ahead[to].length === ahead[to + 1].start_ts) to += 1;
      const price = this._cents(value);
      const same = ahead.slice(from, to + 1).every((item) => this._cents(item.buy_eur_kwh) === price);
      const start = ahead[from].start_ts;
      const time = `${start === nowTs ? this._t("now") : this._time(start)}–${this._time(ahead[to].start_ts + ahead[to].length)}`;
      return [el("span", { class: "muted" }, this._t(`${label}_${kind}`)),
        el("strong", {}, `${time} · ${same ? price : this._t(bound, { price })}`)];
    };
    return el("div", { class: "extremes" },
      ...row("cheapest", low, "price_from"), ...row("dearest", high, "price_up_to"));
  }

  // The sentence for one quarter, and what is said more quietly behind it.
  _priceParts(price, nowTs, today, kind, charges, solar) {
    const cents = this._cents(price.buy_eur_kwh);
    const parts = [price.forecast ? this._t("expected", { price: cents }) : cents];
    if (price.start_ts === nowTs) {
      parts[0] = `${capital(this._t("now"))} ${parts[0]}`;
    } else {
      const day = this._day(price.start_ts) === today ? "" : `${this._t("tomorrow")} `;
      parts.unshift(`${day}${this._time(price.start_ts)}–${this._time(price.start_ts + price.length)}`);
    }
    if (price.forecast) {
      const band = isNumber(price.low_eur_kwh) && isNumber(price.high_eur_kwh)
        ? [this._t("between", { low: this._cents(price.low_eur_kwh), high: this._cents(price.high_eur_kwh) })] : [];
      return [parts.join(" · "), [...band, this._t("per_kwh")].join(" · ")];
    }
    const rest = [price.start_ts !== nowTs && kind ? this._t(KINDS[kind]) : this._t("per_kwh")];
    if (isNumber(price.sell_eur_kwh)) {
      rest.push(this._t("sell_price", { price: this._cents(price.sell_eur_kwh) }));
    }
    const share = this._solarShare(price, solar);
    if (share) rest.push(this._t("solar_share", { percent: `${this._number(share * 100, 0)}%` }));
    for (const line of price.start_ts === nowTs ? [] : ["measured", "expected"]) {
      const percent = charges[line].get(price.start_ts);
      if (percent !== undefined) rest.push(this._t(`charge_${line}`, { percent: `${this._number(percent, 0)}%` }));
    }
    return [parts.join(" · "), rest.join(" · ")];
  }

  _chart(name, prices, scale, nowTs, kinds, charges, solar, bars, show, describe) {
    const first = prices[0].start_ts;
    const last = prices[prices.length - 1];
    const slots = Math.round((last.start_ts + last.length - first) / QUARTER);
    const range = scale.top - scale.bottom;
    const y = (value) => ((scale.top - value) / range) * 100;
    const plot = el("div", {
      id: `plot-${name}`, class: "plot", tabindex: 0, role: "slider",
      "aria-label": last.forecast ? this._t("forecast_chart") : this._t("chart", { day: this._t(name).toLowerCase() }),
      "aria-valuemin": 0, "aria-valuemax": prices.length - 1,
    });
    const drawing = svg("svg", { viewBox: `0 0 ${slots} 100`, preserveAspectRatio: "none", "aria-hidden": "true" });
    const hours = el("div", { class: "hours", "aria-hidden": "true" });
    for (const level of scale.levels) {
      drawing.append(svg("line", { class: "level", x1: 0, x2: slots, y1: y(level), y2: y(level) }));
    }
    for (const price of prices) {
      const slot = (price.start_ts - first) / QUARTER;
      const value = price.buy_eur_kwh;
      const when = price.start_ts === nowTs ? " now" : price.start_ts < nowTs ? " past" : "";
      const place = { x: slot + 0.1, width: price.length / QUARTER - 0.2 };
      const bar = svg("rect", {
        class: `bar ${price.forecast ? "forecast" : `${kinds.get(price.start_ts) ?? "none"}${when}`}`, ...place,
        y: y(Math.max(value, 0)), height: Math.max(Math.abs(y(value) - y(0)), 0.5),
      });
      bars.set(price, bar);
      drawing.append(bar);
      const parts = price.forecast ? [] : this._solarParts(price, first, y, solar);
      if (parts.length) {
        const group = svg("g", { class: "solar-parts" });
        group.append(...parts);
        drawing.append(group);
      }
      if (price.forecast && isNumber(price.low_eur_kwh) && isNumber(price.high_eur_kwh)) {
        const top = y(price.high_eur_kwh);
        drawing.append(svg("rect", { class: "band", ...place, y: top, height: Math.max(y(price.low_eur_kwh) - top, 0.5) }));
      }
      const { hour, minute } = this._clockParts(price.start_ts);
      if (minute === 0 && hour % 6 === 0) hours.append(this._hourLabel(price.start_ts, slot / slots));
    }
    drawing.append(svg("line", { class: "zero", x1: 0, x2: slots, y1: y(0), y2: y(0) }));
    const lines = last.forecast ? [] : this._chargeLines(prices, charges, nowTs);
    for (const d of Object.values(lines)) drawing.append(svg("path", { class: "halo", d }));
    for (const [line, d] of Object.entries(lines)) drawing.append(svg("path", { class: `charge-line ${line}`, d }));
    plot.append(drawing);
    if (prices.some((price) => price.start_ts === nowTs)) {
      const mark = el("span", { class: "mark", "aria-hidden": "true" }, this._t("now"));
      mark.style.left = `${(((nowTs - first) / QUARTER + 0.5) / slots) * 100}%`;
      plot.append(mark);
    }

    let index = Math.max(0, prices.findIndex((price) => price.start_ts === (this._chosen ?? nowTs)));
    const speak = () => {
      plot.setAttribute("aria-valuenow", index);
      plot.setAttribute("aria-valuetext", describe(prices[index]).join(", "));
    };
    const choose = (next) => {
      index = Math.min(Math.max(next, 0), prices.length - 1);
      this._chosen = prices[index].start_ts;
      speak();
      show(prices[index]);
    };
    speak();
    const point = (event) => {
      const box = plot.getBoundingClientRect();
      const ts = first + ((event.clientX - box.left) / box.width) * slots * QUARTER;
      choose(prices.reduce((best, price, i) => (price.start_ts <= ts ? i : best), 0));
    };
    this._pointing(plot, point, () => this._readNow(show, bars, nowTs));
    this._stepping(plot, () => index, prices.length - 1, choose);
    const charged = Object.keys(lines).length > 0;
    return el("div", { class: charged ? "priced scaled" : "priced" }, plot, hours,
      this._scale(scale.levels.map((level) => [`${this._number(level * 100, scale.digits)} ct`, y(level)]), "cents"),
      charged ? this._scale([[this._t("battery").toLowerCase(), -11], ["100%", 0], ["50%", 50], ["0%", 100]], "percents") : undefined);
  }

  // From zero towards the price: first what went into the battery, then what the house used.
  _solarParts(price, first, y, solar) {
    const height = y(price.buy_eur_kwh) - y(0);
    const from = (price.start_ts - first) / QUARTER;
    const to = from + price.length / QUARTER;
    const parts = [];
    for (const ts of height ? quartersOf(price) : []) {
      if (!solar.has(ts)) continue;
      const { battery, house } = solar.get(ts);
      const slot = (ts - first) / QUARTER;
      const x = Math.max(slot, from + 0.1);
      const width = Math.min(slot + 1, to - 0.1) - x;
      for (const [style, start, part] of [["solar-part", 0, battery], ["solar-part for-house", battery, house]]) {
        if (!part) continue;
        const ends = [y(0) + height * start, y(0) + height * (start + part)];
        parts.push(svg("rect", { class: style, x, width, y: Math.min(...ends), height: Math.abs(ends[1] - ends[0]) }));
      }
    }
    return parts;
  }

  // The part of what the house and the battery needed that came from the sun.
  _solarShare(price, solar) {
    const known = quartersOf(price).filter((ts) => solar.has(ts)).map((ts) => solar.get(ts));
    return known.length ? known.reduce((sum, { battery, house }) => sum + battery + house, 0) / known.length : 0;
  }

  // One path for each line, on the height of the chart from 0 to 100%. A missing quarter stays open.
  _chargeLines(prices, charges, nowTs) {
    const first = prices[0].start_ts;
    const lines = {};
    for (const line of ["measured", "expected"]) {
      let d = "";
      let previous;
      for (const { start_ts: ts } of prices) {
        const percent = charges[line].get(ts);
        if (percent === undefined) continue;
        const slot = (ts - first) / QUARTER;
        const start = line === "expected" && ts === nowTs ? charges.start : undefined;
        if (start !== undefined) d += `M${slot} ${100 - start}`;
        d += `${previous === ts - QUARTER || start !== undefined ? "L" : "M"}${slot + 1} ${100 - percent}`;
        previous = ts;
      }
      if (d) lines[line] = d;
    }
    return lines;
  }

  _scale(labels, side) {
    const scale = el("div", { class: side ? `scale ${side}` : "scale", "aria-hidden": "true" });
    for (const [text, top] of labels) {
      const label = el("span", {}, text);
      label.style.top = `${top}%`;
      scale.append(label);
    }
    return scale;
  }

  _hourLabel(ts, part) {
    // "12:00 AM" is too wide for a phone; "12 AM" fits.
    const label = el("span", {}, this._time(ts).replace(/:00(?=\s)/, ""));
    label.style.left = `${part * 100}%`;
    return label;
  }

  _pointing(node, point, leave) {
    node.addEventListener("pointerdown", point);
    node.addEventListener("pointermove", point);
    node.addEventListener("pointerleave", (event) => {
      // A finger leaves the screen after a tap; its reading should stay.
      if (event.pointerType === "mouse") leave();
    });
  }

  _stepping(node, index, last, choose) {
    node.addEventListener("keydown", (event) => {
      const next = {
        ArrowLeft: index() - 1, ArrowDown: index() - 1, ArrowRight: index() + 1, ArrowUp: index() + 1,
        PageDown: index() - 4, PageUp: index() + 4, Home: 0, End: last,
      }[event.key];
      if (next === undefined) return;
      event.preventDefault();
      choose(next);
    });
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
      card.append(el("p", { class: "muted" }, this._t("no_costs")), ...this._gain(false));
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
      el("p", { class: "muted" }, this._t("costs_source")), ...this._gain(true));
    return card;
  }

  // Already part of what electricity costs, so never a row in the table.
  _gain(hasTotal) {
    const data = this._liveData();
    const rows = ["today", "month", "year"].map((period) => [period, data[`battery_gain_${period}_eur`]])
      .filter(([, gain]) => isNumber(gain));
    if (!rows.length) return [];
    // Grey and provisional as on Live, as long as part of it is charge that is not used yet.
    const carried = data.battery_carry_over_eur;
    const open = rows[0][0] === "today" && isNumber(carried);
    const notes = [
      open ? this._t("gain_carried", { amount: this._euros(carried) }) : "", hasTotal ? this._t("gain_apart") : "",
    ].filter(Boolean).join(" ");
    return [el("div", { class: "gain" }, ...rows.flatMap(([period, gain]) => {
      const provisional = open && period === "today";
      return [el("h3", {}, this._t(`gain_${period}`)), el("strong", { class: provisional ? "muted" : undefined },
        `${this._euros(gain)}${provisional ? ` ${this._t("provisional")}` : ""}`)];
    }), notes ? el("p", { class: "muted" }, notes) : undefined)];
  }

  /* Today so far */

  _dayCard() {
    const data = this._liveData();
    const totals = Object.entries(DAY_TOTALS).filter(([key]) => isNumber(data[key]))
      .map(([key, name]) => el("div", {}, el("span", {}, this._t(name)), el("strong", {}, this._kwh(data[key]))));
    const chart = this._dayChart(data);
    if (!totals.length && !chart.length) return undefined;
    const details = el("details", this._showDay ? { open: "" } : {},
      el("summary", { id: "day-summary" }, this._t("day")),
      totals.length ? el("div", { class: "day-totals" }, ...totals) : undefined, ...chart);
    details.addEventListener("toggle", () => { this._showDay = details.open; });
    return el("section", { class: "card wide" }, details);
  }

  _dayChart(data) {
    const today = this._day(Date.now() / 1000);
    const points = list(data.history)
      .filter((point) => isNumber(point?.start_ts) && this._day(point.start_ts) === today)
      .sort((a, b) => a.start_ts - b.start_ts);
    const rows = Object.entries(DAY_ROWS).filter(([, key]) => points.some((point) => isNumber(point[key])));
    if (points.length < 2 || !rows.length) return [];

    const start = this._midnight(points[0].start_ts);
    const end = Math.ceil((points[points.length - 1].start_ts + 1) / HOUR) * HOUR;
    const part = (ts) => (ts - start) / (end - start);
    const reading = el("strong");
    const day = el("div", {
      id: "day", class: "day", tabindex: 0, role: "slider", "aria-label": this._t("day_chart"),
      "aria-valuemin": 0, "aria-valuemax": points.length - 1,
    });
    const drawn = rows.map(([name, key]) => this._dayRow(name, key, points, part));
    const hours = el("div", { class: "hours", "aria-hidden": "true" });
    const step = [1, 2, 3, 6].find((size) => (end - start) / HOUR / size <= 5) * HOUR;
    for (let ts = start; ts < end; ts += HOUR) {
      const { hour } = this._clockParts(ts);
      if (hour % (step / HOUR) === 0) hours.append(this._hourLabel(ts, part(ts)));
    }
    day.append(...drawn.map((row) => row.node), el("div", { class: "scaled" }, hours));

    let index;
    const choose = (next) => {
      index = Math.min(Math.max(next, 0), points.length - 1);
      const time = this._time(points[index].start_ts);
      reading.replaceChildren(this._t("measured_at", { time }));
      const spoken = drawn.map((row) => row.show(points[index]));
      day.setAttribute("aria-valuenow", index);
      day.setAttribute("aria-valuetext", [time, ...spoken].join(", "));
    };
    const pick = (next) => {
      choose(next);
      this._moment = points[index].start_ts;
    };
    const kept = points.findIndex((point) => point.start_ts === this._moment);
    choose(kept < 0 ? points.length - 1 : kept);
    this._pointing(day, (event) => {
      const box = drawn[0].plot.getBoundingClientRect();
      const ts = start + ((event.clientX - box.left) / box.width) * (end - start);
      pick(points.reduce((best, point, i) =>
        (Math.abs(point.start_ts - ts) < Math.abs(points[best].start_ts - ts) ? i : best), 0));
    }, () => {
      this._moment = undefined;
      choose(points.length - 1);
    });
    this._stepping(day, () => index, points.length - 1, pick);

    return [el("div", { class: "reading-time" }, reading), day];
  }

  // Each has its own scale: next to a battery of 15 kW a house of 400 W would be a flat line.
  _dayRow(name, key, points, part) {
    const percent = key === "battery_soc";
    const values = points.map((point) => point[key]).filter(isNumber);
    const low = Math.min(...values);
    const high = Math.max(500, ...values);
    const below = percent || low > -IDLE_W ? 0 : Math.max(500, -low);
    // With a third of the longest side on the other one, the figures stay clear of the zero.
    const top = percent ? 100 : roundUp(Math.max(high, roundUp(below || 1) / 3));
    const bottom = below ? -roundUp(Math.max(below, top / 3)) : 0;
    const y = (value) => ((top - Math.max(value, bottom)) / (top - bottom)) * 100;
    const x = (ts) => part(ts) * 1000;

    const runs = [];
    let previous;
    for (const point of points) {
      if (!isNumber(point[key])) {
        previous = undefined;
        continue;
      }
      if (previous === undefined || point.start_ts - previous > GAP_S) runs.push([]);
      runs[runs.length - 1].push(point);
      previous = point.start_ts;
    }
    const drawing = svg("svg", { viewBox: "0 0 1000 100", preserveAspectRatio: "none", "aria-hidden": "true" });
    for (const run of runs) {
      const line = run.map((point) => `${x(point.start_ts).toFixed(1)} ${y(point[key]).toFixed(1)}`).join("L");
      const [from, to] = [run[0], run[run.length - 1]].map((point) => x(point.start_ts).toFixed(1));
      drawing.append(svg("path", { class: "area", d: `M${from} ${y(0)}L${line}L${to} ${y(0)}Z` }),
        // A single measurement between two gaps is a dot.
        svg("path", { class: "run", d: `M${line}${run.length === 1 ? "h0" : ""}` }));
    }
    drawing.append(svg("line", { class: "zero", x1: 0, x2: 1000, y1: y(0), y2: y(0) }));
    const cursor = el("span", { class: "cursor", "aria-hidden": "true" });
    const plot = el("div", { class: "track-plot" }, drawing, cursor);
    const digits = (value) => (value % 1000 === 0 ? 0 : value % 100 === 0 ? 1 : 2);
    const label = (value) => (percent ? `${value}%` : `${this._number(value / 1000, digits(value))} kW`);
    const marks = [[label(top), 0], [percent ? "0%" : "0", y(0)]];
    if (bottom) marks.push([label(bottom), 100]);

    const reading = el("strong");
    const node = el("div", { class: `row ${name}` },
      el("div", { class: "row-head" }, el("i", { class: "swatch" }), this._t(name), reading),
      el("div", { class: "scaled" }, plot, this._scale(marks)));
    const show = (point) => {
      const value = point[key];
      const ways = DIRECTIONS[name];
      const text = !isNumber(value) ? "–" : percent ? `${this._number(value, 0)}%`
        : ways && Math.abs(value) >= IDLE_W
          ? `${this._t(ways[value > 0 ? 0 : 1]).toLowerCase()} ${this._watts(Math.abs(value))}` : this._watts(value);
      reading.replaceChildren(text);
      cursor.style.left = `${part(point.start_ts) * 100}%`;
      return `${this._t(name)} ${text}`;
    };
    return { node, plot, show };
  }

  /* Sensors */

  _sensorCard(states) {
    const sensors = el("div", { class: "sensors" });
    for (const key of AUTOMATION_KEYS) {
      const state = states[key];
      if (!state) continue;
      const name = this._hass.entities[state.entity_id]?.name || state.attributes.friendly_name || state.entity_id;
      const button = el("button", { id: `sensor-${key}`, type: "button" },
        el("span", {}, name), el("small", {}, state.entity_id));
      button.addEventListener("click", () => this._fire("hass-more-info", { entityId: state.entity_id }));
      sensors.append(button);
    }
    if (!sensors.childElementCount) return undefined;
    const details = el("details", this._showSensors ? { open: "" } : {},
      el("summary", { id: "sensors" }, this._t("automations")),
      el("p", { class: "muted" }, this._t("automations_hint")), sensors);
    details.addEventListener("toggle", () => { this._showSensors = details.open; });
    return el("section", { class: "card wide" }, details);
  }

  /* Formatting; times are those of the house, whatever the phone's time zone. */

  _number(value, digits, options = {}) {
    const choice = this._hass.locale?.number_format;
    const locale = choice in NUMBER_LOCALES ? NUMBER_LOCALES[choice] : this._hass.locale?.language || this._language;
    return new Intl.NumberFormat(locale, {
      minimumFractionDigits: digits, maximumFractionDigits: digits, useGrouping: choice !== "none", ...options,
    }).format(Math.abs(value) < 0.5 * 10 ** -digits ? 0 : value);
  }

  _watts(value) {
    return Math.abs(value) < 1000 ? `${this._number(value, 0)} W` : `${this._number(value / 1000, 1)} kW`;
  }

  _kwh(value) {
    return `${this._number(value, value < 100 ? 1 : 0)} kWh`;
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

  _midnight(ts) {
    const { hour, minute } = this._clockParts(ts);
    const guess = Math.floor(ts / 60) * 60 - hour * HOUR - minute * 60;
    // On the two days the clock changes this is an hour off.
    const off = this._clockParts(guess).hour;
    return guess + (off > 12 ? HOUR : off ? -HOUR : 0);
  }

  _day(ts) {
    return new Intl.DateTimeFormat("en-CA", {
      timeZone: this._hass.config.time_zone, year: "numeric", month: "2-digit", day: "2-digit",
    }).format(new Date(ts * 1000));
  }
}

if (!customElements.get("fusewatch-panel")) customElements.define("fusewatch-panel", FusewatchPanel);
