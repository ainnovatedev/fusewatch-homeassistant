// Draws the real panel on a minimal document; started by test_panel.py.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { mock, test } from "node:test";

class Node {
  constructor(tag) {
    Object.assign(this, { tag, children: [], attributes: {}, style: { setProperty() {} } });
    this.listeners = {};
    this.classList = {
      toggle: (name, on) => {
        const others = (this.attributes.class || "").split(" ").filter((item) => item && item !== name);
        this.attributes.class = [...others, ...(on ? [name] : [])].join(" ");
      },
    };
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  addEventListener(type, listener) { this.listeners[type] = listener; }
  attachShadow() { return (this.shadowRoot = new Node("shadow")); }
  get childElementCount() { return this.children.filter((child) => child instanceof Node).length; }
  get text() { return this.children.map((child) => child.text ?? child).join(" "); }
  all(name) {
    return this.children.filter((child) => child instanceof Node).flatMap((child) => [
      ...((child.attributes.class || "").split(" ").includes(name) || child.tag === name ? [child] : []),
      ...child.all(name),
    ]);
  }
}

let Panel;
globalThis.HTMLElement = class extends Node { constructor() { super("panel"); } };
globalThis.customElements = { get: () => undefined, define: (_, panel) => { Panel = panel; } };
globalThis.document = { createElement: (tag) => new Node(tag), createElementNS: (_, tag) => new Node(tag) };
await import("../custom_components/fusewatch/frontend/fusewatch-panel.js");

const NOW = 1_797_764_400; // 2026-12-20 12:00 in Amsterdam
mock.timers.enable({ apis: ["Date"], now: NOW * 1000 });
const quarters = (modes) => modes.map((mode, i) => ({ start_ts: NOW + i * 900, mode }));
const prices = Array.from({ length: 8 }, (_, i) => ({ start_ts: NOW + (i - 2) * 900, buy_eur_kwh: 0.3 }));

async function page(values, { language = "nl", route, live, refused } = {}) {
  const states = {};
  const entities = {};
  const all = { agent_online: ["on"], price_now: ["0.3", { prices }], battery_soc: ["64"], ...values };
  for (const [key, [state, attributes = {}]] of Object.entries(all)) {
    states[key] = { entity_id: key, state, attributes };
    entities[key] = { entity_id: key, platform: "fusewatch", translation_key: key, device_id: "device" };
  }
  const calls = [];
  const panel = new Panel();
  panel.route = route;
  panel.hass = {
    states, entities, devices: { device: { config_entries: ["entry"] } },
    locale: { language, time_format: "24", number_format: "language" },
    config: { time_zone: "Europe/Amsterdam" }, themes: { darkMode: true },
    callWS: async (message) => {
      calls.push(message.type);
      if (refused) throw { code: refused, message: "Refused" };
      if (message.type === "fusewatch/agents") return [{ entry_id: "entry", name: "Home" }];
      assert.deepEqual(message, { type: "fusewatch/live", entry_id: "entry" });
      if (live === undefined) throw Object.assign(new Error("Unknown command."), { code: "unknown_command" });
      return live && { ...live };
    },
  };
  await new Promise((resolve) => { setImmediate(resolve); });
  return { root: panel.shadowRoot, calls, panel };
}

const kinds = (root) => root.all("bar").map((bar) => bar.attributes.class.replace("bar ", ""));

test("each quarter has the colour of what the battery does then", async () => {
  const plan = quarters(["normal", "hold", "charge", "sell", "new-mode"]);
  const { root } = await page({ mode: ["normal", { quarters: plan }] });
  assert.deepEqual(kinds(root), [
    "none past", "none past", "normal now", "hold", "charge", "sell", "none", "none",
  ]);
  const legend = root.all("legend")[0].text;
  for (const word of ["Huis op accu", "Lading vasthouden", "Laden uit het net", "Verkopen aan het net", "Geen plan"]) {
    assert.ok(legend.includes(word), word);
  }
});

test("without a plan there are only prices", async () => {
  const { root } = await page({ mode: ["none", { quarters: [] }] });
  assert.ok(kinds(root).every((kind) => kind.startsWith("none")));
  assert.equal(root.all("legend").length, 0);
});

test("says what the battery does, until when and what comes next", async () => {
  const mode = ["normal", { quarters: quarters(["normal", "normal", "charge"]) }];
  const nl = (await page({ mode, battery_power: ["1200"] })).root.text;
  assert.match(nl, /Nu tot 12:30\s+Huis op accu\s+daarna laden uit het net/);
  assert.match(nl, /Nu 30,0 ct\s+per kWh/);
  assert.equal(nl.match(/tot 12:30/g).length, 1);
  const en = (await page({ mode, battery_power: ["1200"] }, { language: "en" })).root.text;
  assert.match(en, /Now until 12:30\s+Home on battery\s+then charge from the grid/);
});

test("the end of the known plan is not a change", async () => {
  const { root } = await page({ mode: ["hold", { quarters: quarters(["hold", "hold"]) }] });
  assert.doesNotMatch(root.text, /Nu tot/);
});

test("does not say home on battery while the sun charges it", async () => {
  const mode = ["normal", { quarters: quarters(["normal", "charge"]) }];
  const { root } = await page({ mode, battery_power: ["-800"] });
  assert.match(root.text, /Zon laadt de accu\s+vanaf 12:15 laden uit het net/);
  assert.doesNotMatch(root.text, /ct · huis op accu/);
});

test("the drawing shows the power and its direction", async () => {
  const power = { grid_power: ["-1500"], house_power: ["420"], solar_power: ["2900"], battery_power: ["-980"] };
  const { root } = await page(power);
  const flow = root.all("flow")[0];
  for (const text of ["2,9 kW", "420 W", "1,5 kW", "980 W", "NAAR NET", "IN DE ACCU", "64%"]) {
    assert.ok(flow.text.includes(text), text);
  }
  assert.equal(flow.all("idle").length, 0);
});

test("an offline agent is not reachable and does nothing now", async () => {
  const values = {
    agent_online: ["off"], updated: ["2026-12-20T10:40:00+01:00"], battery_power: ["1200"], grid_power: ["1500"],
    mode: ["normal", { quarters: quarters(["normal", "normal", "charge"]) }],
  };
  const { root } = await page(values);
  assert.match(root.text, /De agent is niet bereikbaar\.\s+Laatste meting: zondag 20 december om 10:40\./);
  assert.equal(root.all("doing").length, 0);
  assert.doesNotMatch(root.text, /Nu tot|daarna/);
  const flow = root.all("flow")[0];
  assert.equal(flow.all("idle").length, 4);
  assert.equal(flow.all("dots").length, 0);
  assert.match(flow.all("svg")[0].attributes["aria-label"], /^Laatst gemeten stroom:/);

  const en = (await page(values, { language: "en" })).root;
  assert.match(en.text, /The agent cannot be reached\.\s+Last measurement: Sunday/);
  assert.equal(en.all("doing").length, 0);
});

test("an offline agent without a known measurement has no time", async () => {
  const { root } = await page({ agent_online: ["off"], updated: ["unknown"] });
  assert.match(root.text, /De agent is niet bereikbaar/);
  assert.doesNotMatch(root.text, /Laatste meting/);
});

test("there is one page, also behind an old link to Live, and it asks for no key", async () => {
  const { root, calls } = await page({}, { language: "en", route: { path: "/live" } });
  assert.equal(root.all("flow").length, 1);
  assert.equal(root.all("iframe").length, 0);
  assert.ok(root.all("button").every((button) => button.attributes.role !== "tab"));
  assert.deepEqual(calls, ["fusewatch/agents", "fusewatch/live"]);
});

const LIVE = {
  headline: "De accu laadt uit het net (16,3 kW). De accu staat op 21%.",
  battery_kwh: 21.1, battery_temp_c: 31, solar_today_kwh: 17.2, house_today_kwh: 6.4,
  grid_import_today_kwh: 132.9, grid_export_today_kwh: 28.7,
  battery_charge_today_kwh: 30, battery_discharge_today_kwh: 15,
  battery_gain_today_eur: 0.79, battery_carry_over_eur: 5.15,
  plan_changed_ts: NOW - 600, plan_changed_text: "Plan aangepast om 11.50: verbruik hoger dan verwacht.",
  plan: [
    { start_ts: NOW - 1800, state: "solar", soc_start: null, soc_end: null, soc_measured: 40 },
    { start_ts: NOW - 900, state: "sell", soc_start: 40, soc_end: 30, soc_measured: 31 },
    { start_ts: NOW, state: "charge", soc_start: 31, soc_end: 35, soc_measured: null },
    { start_ts: NOW + 900, state: "idle", soc_start: 35, soc_end: 35, soc_measured: null },
  ],
  solar_measured: [{ start_ts: NOW - 900, battery: 0.25, house: 0.4 }],
  price_forecast: [12, 13].map((hour) => (
    { start_ts: NOW + hour * 3600, buy_eur_kwh: 0.25, low_eur_kwh: 0.2, high_eur_kwh: 0.3 })),
  history: [-7200, -6900, -3600, -3300].map((ago, i) => (
    { start_ts: NOW + ago, solar_w: 1000 * i, house_w: 400, grid_w: -600, battery_w: 0, battery_soc: 40 })),
};
const live = (changes = {}) => ({ received_ts: NOW - 30, live: { ...LIVE, ...changes } });
const COSTS = {
  mode: ["normal", { quarters: quarters(["normal", "normal"]) }],
  electricity_cost_today: ["1.20", { usage: 1.5, feed_in: 0.3 }], total_cost_today: ["1.20"],
};

test("without live, or with empty fields, the rest of the page stays", async () => {
  const empty = Object.fromEntries(Object.keys(LIVE).map((key) => [key, null]));
  const without = (await page(COSTS)).root.text;
  for (const answer of [null, { received_ts: null, live: null }, { received_ts: NOW, live: empty }]) {
    const { root } = await page(COSTS, { live: answer });
    assert.equal(root.text, without);
    assert.doesNotMatch(root.text, /null|undefined|NaN/);
    for (const part of ["total", "gain", "day", "charge-line", "changed", "forecast"]) {
      assert.equal(root.all(part).length, 0, part);
    }
  }
});

test("the drawing also shows today's totals and what is in the battery", async () => {
  const flow = (await page({}, { live: live() })).root.all("flow")[0];
  assert.deepEqual(flow.all("total").map((item) => item.text), [
    "vandaag 17,2 kWh", "vandaag 6,4 kWh", "vandaag 133 kWh in", "28,7 kWh uit", "21,1 kWh · 31 °C",
  ]);
  assert.match(flow.all("svg")[0].attributes["aria-label"], /21,1 kWh · 31 °C/);
});

test("says that the plan changed, and from the headline only what the page does not show", async () => {
  const { root } = await page(COSTS, { live: live() });
  assert.match(root.text, /Plan aangepast om 11\.50/);
  assert.doesNotMatch(root.text, /De accu laadt uit het net|staat op 21/);
  const warned = live({ headline: `${LIVE.headline} De meting van het net lijkt niet te kloppen.` });
  assert.match((await page(COSTS, { live: warned })).root.text, /De meting van het net lijkt niet te kloppen\./);
  const offline = (await page({ ...COSTS, agent_online: ["off"] }, { live: warned })).root.text;
  assert.doesNotMatch(offline, /Plan aangepast|niet te kloppen/);
});

test("quarters that are over have the colour of what the battery did", async () => {
  const { root } = await page(COSTS, { live: live({ price_forecast: [] }) });
  // The schedule that was sent decides from now on; the plan only refines following the house.
  assert.deepEqual(kinds(root), [
    "sun past", "sell past", "normal now", "rest", "none", "none", "none", "none",
  ]);
  const legend = root.all("legend")[0].text;
  for (const word of ["Zon laadt de accu", "Verkopen aan het net", "Accu rust", "Lading gemeten", "Lading verwacht"]) {
    assert.ok(legend.includes(word), word);
  }
  assert.deepEqual(root.all("charge-line").map((line) => [line.attributes.class, line.attributes.d]), [
    ["charge-line measured", "M1 60L2 69"], ["charge-line expected", "M2 69L3 65L4 65"],
  ]);
});

const near = (actual, expected) => {
  assert.equal(actual.length, expected.length);
  actual.forEach((value, i) => assert.ok(Math.abs(value - expected[i]) < 1e-6, `${actual} is not ${expected}`));
};
const box = (rect) => ["x", "width", "y", "height"].map((name) => Number(rect.attributes[name]));

test("a bar that is over is filled with the measured solar, first the part for the battery", async () => {
  const { root } = await page(COSTS, { live: live() });
  const [battery, house, ...more] = root.all("solar-part");
  assert.equal(more.length, 0);
  assert.deepEqual([battery, house].map((part) => part.attributes.class), ["solar-part", "solar-part for-house"]);
  near(box(battery), [1.1, 0.8, 75, 25]);
  near(box(house), [1.1, 0.8, 35, 40]);
  assert.deepEqual(kinds(root).slice(0, 2), ["sun past", "sell past"]);
  assert.match(root.all("legend")[0].text, /Zon gemeten/);

  const plot = root.all("plot")[0];
  const order = plot.all("svg")[0].children.map((child) => child.attributes.class);
  assert.ok(order.indexOf("solar-parts") < order.indexOf("halo"));
  plot.listeners.keydown({ key: "ArrowLeft", preventDefault() {} });
  assert.match(root.all("reading")[0].text, /^11:45–12:00 .* · 65% uit zon · accu 31% gemeten$/);
  assert.match(plot.attributes["aria-valuetext"], /65% uit zon/);
  assert.equal(kinds(root)[1], "sell past chosen");
  const en = (await page(COSTS, { live: live(), language: "en" })).root;
  assert.match(en.all("legend")[0].text, /Measured solar/);
  en.all("plot")[0].listeners.keydown({ key: "ArrowLeft", preventDefault() {} });
  assert.match(en.all("reading")[0].text, /65% from solar/);
});

test("measured solar goes down from zero at a negative price", async () => {
  const listed = [{ start_ts: NOW - 900, buy_eur_kwh: -0.1 }, { start_ts: NOW, buy_eur_kwh: 0.3 }];
  const { root } = await page({ price_now: ["0.3", { prices: listed }] }, { live: live({ plan: [] }) });
  assert.equal(kinds(root)[0], "none past");
  const [battery, house] = root.all("solar-part");
  near(box(battery), [0.1, 0.8, 75, 6.25]);
  near(box(house), [0.1, 0.8, 81.25, 10]);
});

test("in a longer bar each quarter has its own place", async () => {
  const { panel } = await page(COSTS, { live: live() });
  const hour = { start_ts: NOW - 3600, length: 3600, buy_eur_kwh: 0.3 };
  const solar = new Map([[NOW - 3600, { battery: 0, house: 1 }], [NOW - 1800, { battery: 0.5, house: 0 }]]);
  const parts = panel._solarParts(hour, NOW - 3600, (value) => 100 - value / 0.003, solar);
  near(box(parts[0]), [0.1, 0.9, 0, 100]);
  near(box(parts[1]), [2, 1, 50, 50]);
  assert.equal(panel._solarShare(hour, solar), 0.75);
});

test("without usable measured solar the chart is as before", async () => {
  const chart = (root) => JSON.stringify([root.all("plot").map((plot) => plot.all("svg")[0]), root.all("legend")[0].text]);
  const { solar_measured: _, ...older } = LIVE;
  const before = chart((await page(COSTS, { live: { received_ts: NOW - 30, live: older } })).root);
  const at = (start_ts, battery, house) => ({ start_ts, battery, house });
  for (const solar_measured of [
    null, "soon", {}, [null, 3, "x"], [at(NOW - 900, "0.2", 0.3)], [at(NOW - 900, 0.2)], [at(null, 0.2, 0.3)],
    [at(NOW - 900, 0, 0)], [at(NOW - 900, -1, NaN)], [at(NOW, 0.2, 0.3), at(NOW + 900, 0.2, 0.3), at(NOW + 12 * 3600, 0.2, 0.3)],
  ]) {
    assert.equal(chart((await page(COSTS, { live: live({ solar_measured }) })).root), before, JSON.stringify(solar_measured));
  }
});

test("measured solar never fills more than the bar", async () => {
  const solar_measured = [{ start_ts: NOW - 900, battery: 0.7, house: 0.8 }, { start_ts: NOW - 1800, battery: -2, house: 5 }];
  const { root } = await page(COSTS, { live: live({ solar_measured }) });
  const parts = root.all("solar-part").map(box);
  near(parts.map((part) => part[3]), [100, 70, 30]);
});

test("a forecast is only there without real prices for tomorrow", async () => {
  const { root } = await page(COSTS, { live: live() });
  assert.equal(root.all("forecast").length, 2);
  assert.match(root.text, /Morgen\s+· verwachting/);
  const plot = root.all("plot")[1];
  assert.equal(plot.attributes["aria-valuetext"], "Morgen 0:00–1:00 · verwacht 25,0 ct, tussen 20,0 ct en 30,0 ct · per kWh");
  const real = [...prices, { start_ts: NOW + 12 * 3600, buy_eur_kwh: 0.31 }];
  const known = (await page({ ...COSTS, price_now: ["0.3", { prices: real }] }, { live: live() })).root;
  assert.equal(known.all("forecast").length, 0);
  assert.doesNotMatch(known.text, /verwachting/);
});

test("the battery gain stands apart from the costs and their total", async () => {
  const { root } = await page(COSTS, { live: live() });
  const table = root.all("table")[0].text;
  assert.equal(table, (await page(COSTS)).root.all("table")[0].text);
  assert.match(table, /Totaal\s+€\s1,20/);
  assert.match(root.all("gain")[0].text, /Accuwinst vandaag\s+€\s0,79 voorlopig\s+Lading die naar morgen gaat: €\s5,15\. Die zit er al in\. Telt niet mee/);
});

test("yesterday's data is not shown as today's", async () => {
  const { root } = await page(COSTS, { live: { ...live(), received_ts: NOW - 86400 } });
  assert.equal(root.all("gain").length, 0);
  assert.ok(root.all("total").every((item) => !item.text.includes("vandaag")));
});

test("a gap in the measurements stays a gap", async () => {
  const { root } = await page(COSTS, { live: live() });
  assert.equal(root.all("row").length, 5);
  assert.equal(root.all("solar").find((item) => item.all("run").length).all("run").length, 2);
});

test("the chosen bar, the chosen moment and the opened part stay after a refresh", async () => {
  const { root, panel } = await page(COSTS, { live: live() });
  const press = (node, key) => node.listeners.keydown({ key, preventDefault() {} });
  press(root.all("plot")[0], "ArrowRight");
  press(root.all("day")[0], "Home");
  const details = root.all("details")[0];
  details.open = true;
  details.listeners.toggle();
  const before = root.all("reading")[0].text;
  assert.match(before, /^12:15–12:30/);

  await panel._loadLive();
  assert.notEqual(root.all("details")[0], details);
  assert.equal(root.all("reading")[0].text, before);
  assert.deepEqual(kinds(root).filter((kind) => kind.includes("chosen")), ["rest chosen"]);
  assert.equal(root.all("day")[0].attributes["aria-valuenow"], "0");
  assert.equal(root.all("details")[0].attributes.open, "");
});

const phase = (name, amp, watt, level = "room") => ({ name, amp, watt, level });
const FUSE = {
  measured_ts: NOW - 40, fuse_a: 25, limit_a: 23, assumed_fuse_a: null,
  phases: [phase("L1", 11.5, 2830), phase("L2", 3.1, -710), phase("L3", null, null, null)],
  protection: "protected", protection_text: "Hoofdzekering beschermd",
};
const fuse = (changes = {}) => ({ received_ts: null, live: null, fuse: { ...FUSE, ...changes } });
const phases = (root) => root.all("phase").map((item) => item.text.replace(/\s+/g, " ").trim());
const fuseLine = (root) => root.all("fuse").map((item) => item.text);

test("each phase has its current against the limit, its direction and its level in words", async () => {
  const { root } = await page({}, { live: fuse() });
  assert.deepEqual(phases(root), [
    "L1 11,5 A ruim uit net 2,8 kW", "L2 3,1 A ruim naar net 710 W", "L3 geen betrouwbare meting",
  ]);
  assert.deepEqual(root.all("load").map((bar) => [bar.attributes.class, bar.style.width]), [
    ["load room", "50%"], ["load room feeding", `${(3.1 / 23) * 100}%`],
  ]);
  assert.deepEqual(fuseLine(root), ["Hoofdzekering 25 A, bewaakt tot 23 A · Hoofdzekering beschermd"]);
  const en = (await page({}, { live: fuse(), language: "en" })).root;
  assert.deepEqual(phases(en), [
    "L1 11.5 A room from grid 2.8 kW", "L2 3.1 A room to grid 710 W", "L3 no reliable measurement",
  ]);
  assert.match(fuseLine(en)[0], /^Main fuse 25 A, guarded up to 23 A/);
});

test("a tight, a full and an unknown level", async () => {
  const { root } = await page({}, { live: fuse({
    phases: [phase("L1", 17, 3900, "tight"), phase("L2", 30, 6900, "full"), phase("L3", 5, 1100, "constructor")],
  }) });
  assert.deepEqual(phases(root), [
    "L1 17,0 A krap uit net 3,9 kW", "L2 30,0 A vol uit net 6,9 kW", "L3 5,0 A uit net 1,1 kW",
  ]);
  assert.deepEqual(root.all("load").map((bar) => bar.attributes.class), ["load tight", "load full", "load"]);
  assert.equal(root.all("load")[1].style.width, "100%");
});

test("an assumed fuse, and a limit that nothing guards", async () => {
  const assumed = fuse({ fuse_a: null, limit_a: null, assumed_fuse_a: 25, protection_text: null });
  const { root } = await page({}, { live: assumed });
  assert.deepEqual(fuseLine(root), ["Hoofdzekering: aangenomen 25 A"]);
  assert.equal(root.all("load")[0].style.width, "46%");
  for (const protection of ["not_protected", "not_active", "unknown", "new-word", null]) {
    const open = await page({}, { live: fuse({ protection, protection_text: "Zin" }) });
    assert.deepEqual(fuseLine(open.root), ["Hoofdzekering 25 A, grens 23 A · Zin"]);
  }
});

test("without fuse, or with nothing to tell, there is no block", async () => {
  const without = (await page({}, { live: live() })).root.text;
  for (const answer of [undefined, null, {}, { ...FUSE, phases: [], protection_text: null }, { phases: null }]) {
    const { root } = await page({}, { live: { ...live(), fuse: answer } });
    assert.equal(root.text, without);
    assert.equal(root.all("phases").length, 0);
  }
  const sentence = (await page({}, { live: fuse({ phases: [], measured_ts: null }) })).root;
  assert.equal(sentence.all("phase").length, 0);
  assert.match(sentence.all("phases")[0].text, /Hoofdzekering beschermd/);
  assert.doesNotMatch(sentence.all("phases")[0].text, /recente meting/);
});

test("an old measurement or an agent that is away gives no figures per phase", async () => {
  for (const [values, changes] of [
    [{}, { measured_ts: NOW - 301 }], [{}, { measured_ts: null }], [{ agent_online: ["off"] }, {}],
  ]) {
    const { root } = await page(values, { live: fuse(changes) });
    assert.equal(root.all("phase").length, 0);
    const text = root.all("phases")[0].text;
    assert.match(text, /Er is geen recente meting per fase\./);
    assert.doesNotMatch(text, /11,5|2,8 kW|bewaakt/);
  }
  const unreachable = await page({ agent_online: ["unavailable"] }, { live: fuse() });
  assert.equal(unreachable.root.all("phases").length, 0);
});

test("figures per phase disappear when they grow old on the screen", async () => {
  const { root, panel } = await page({}, { live: fuse() });
  assert.equal(root.all("phase").length, 3);
  mock.timers.setTime((NOW + 280) * 1000);
  panel._update();
  assert.equal(root.all("phase").length, 0);
  mock.timers.setTime(NOW * 1000);
});

test("a user who may not read the entities is told so", async () => {
  const { root, calls } = await page({}, { refused: "unauthorized" });
  assert.match(root.text, /Je mag de Fusewatch-sensoren niet bekijken\./);
  assert.equal(root.all("button").length, 0);
  assert.deepEqual(calls, ["fusewatch/agents"]);
  const english = await page({}, { language: "en", refused: "unauthorized" });
  assert.match(english.root.text, /You may not view the Fusewatch sensors\./);
  const other = await page({}, { refused: "unknown_error" });
  assert.match(other.root.text, /Probeer het later opnieuw/);
});

test("every text is there in both languages, with the same places to fill in", async () => {
  const source = await readFile(new URL("../custom_components/fusewatch/frontend/fusewatch-panel.js", import.meta.url), "utf8");
  const { nl, en } = new Function(`${source.slice(0, source.indexOf("\n};") + 3)} return TEXTS;`)();
  assert.deepEqual(Object.keys(nl).sort(), Object.keys(en).sort());
  const places = (text) => (text.match(/\{\w+\}/g) || []).sort();
  for (const key of Object.keys(nl)) {
    assert.ok(nl[key] && en[key], key);
    assert.deepEqual(places(nl[key]), places(en[key]), key);
  }
});

const flat = (node) => node.text.replace(/\s+/g, " ").trim();
const hourly = (from, cents) => cents.flatMap((cent, hour) => Array.from({ length: 4 }, (_, i) => (
  { start_ts: from + hour * 3600 + i * 900, buy_eur_kwh: cent / 100 })));
const MIDNIGHT = NOW - 12 * 3600;
// Cheapest and dearest of the whole day are both over at noon.
const TODAY = hourly(MIDNIGHT, [
  5, 5, 20, 20, 20, 20, 20, 45, 45, 20, 20, 20, 20, 12, 12.4, 20, 20, 31, 32, 20, 20, 20, 20, 20]);
const TOMORROW = hourly(MIDNIGHT + 86400, [
  20, 20, 10, 10, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20, 40, 20, 20, 20, 20, 20]);
const priced = (listed) => ({ price_now: ["0.2", { prices: listed }] });
const extremes = (root) => root.all("extremes").map(flat);
const labels = (root, side) => root.all(side).map((scale) => scale.all("span").map((item) => item.text));

test("each price chart has its own axis in cents, apart from the charge in percent", async () => {
  const { root } = await page(priced([...TODAY, ...TOMORROW]), { live: live() });
  const cents = ["50 ct", "40 ct", "30 ct", "20 ct", "10 ct", "0 ct"];
  assert.deepEqual(labels(root, "cents"), [cents, cents]);
  assert.deepEqual(labels(root.all("charts")[0], "percents"), [["accu", "100%", "50%", "0%"]]);
  const below = await page(priced(hourly(NOW, [-4, 12])));
  assert.deepEqual(labels(below.root, "cents"), [["15 ct", "10 ct", "5 ct", "0 ct", "-5 ct"]]);
});

test("says when power is cheapest and dearest, today only from now on", async () => {
  const values = priced([...TODAY, ...TOMORROW]);
  const nl = extremes((await page(values)).root);
  assert.deepEqual(nl, [
    "Goedkoopst vanaf nu 13:00–15:00 · vanaf 12,0 ct Duurst vanaf nu 17:00–19:00 · tot 32,0 ct",
    "Goedkoopst 2:00–4:00 · 10,0 ct Duurst 18:00–19:00 · 40,0 ct",
  ]);
  const en = extremes((await page(values, { language: "en" })).root);
  assert.match(en[0], /^Cheapest from now on 13:00–15:00 · from 12\.0 ct Priciest from now on 17:00–19:00 · up to 32\.0 ct$/);
  const cheapNow = extremes((await page(priced(hourly(NOW, [10, 20, 30])))).root);
  assert.match(cheapNow[0], /^Goedkoopst vanaf nu nu–13:00 · 10,0 ct/);
});

test("the text about a forecast says that it is one, and a flat price has no cheapest hour", async () => {
  const price_forecast = [10, 20, 30].map((cent, i) => ({ start_ts: MIDNIGHT + 86400 + i * 3600, buy_eur_kwh: cent / 100 }));
  const { root } = await page({}, { live: live({ price_forecast }) });
  assert.deepEqual(extremes(root), [
    "Vanaf nu steeds 30,0 ct", "Verwacht goedkoopst 0:00–1:00 · 10,0 ct Verwacht duurst 2:00–3:00 · 30,0 ct",
  ]);
  const over = await page(priced(hourly(MIDNIGHT, [10, 20])));
  assert.deepEqual(extremes(over.root), []);
});

test("today so far is open and starts with the totals of the day", async () => {
  const { root } = await page(COSTS, { live: live() });
  assert.equal(root.all("details")[0].attributes.open, "");
  assert.equal(flat(root.all("day-totals")[0]),
    "Zon 17,2 kWh Huis 6,4 kWh Uit net 133 kWh Naar net 28,7 kWh In de accu 30,0 kWh Uit de accu 15,0 kWh");
  const some = live({ history: null, house_today_kwh: null, solar_today_kwh: 0, grid_import_today_kwh: "7" });
  const { root: early } = await page(COSTS, { live: some });
  assert.match(flat(early.all("day-totals")[0]), /^Zon 0,0 kWh Naar net/);
  assert.equal(early.all("day").length, 0);
  assert.equal(root.all("reading-time")[0].text, "Gemeten om 11:05");
});

test("the figures of a scale never touch, however little is below or above zero", async () => {
  for (const [high, low] of [[9000, -600], [400, -9000], [15000, -60], [0, -700], [3000, 0], [5000, -5000]]) {
    const history = [high, low].map((grid_w, i) => ({ start_ts: NOW - 600 + i * 300, grid_w }));
    const { root } = await page({}, { live: live({ history }) });
    const tops = root.all("row")[0].all("scale")[0].all("span").map((item) => parseFloat(item.style.top)).sort((a, b) => a - b);
    // A figure is 14 px high in a row of 64 px.
    tops.slice(1).forEach((top, i) => assert.ok((top - tops[i]) * 0.64 >= 14, `${high} ${low}: ${tops}`));
  }
});

const planned = (states) => states.map((state, i) => ({ start_ts: NOW + i * 900, state }));
const steps = (root) => root.all("step").map(flat);

test("the coming steps of the battery are told in words, with quarters taken together", async () => {
  const plan = planned(["solar", "solar", "hold", "sell", "sell", "sell", "house", "house"]);
  const { root } = await page({ mode: ["normal"], battery_power: ["-900"] }, { live: live({ plan: [...plan].reverse() }) });
  assert.deepEqual(steps(root), [
    "12:30–12:45 lading vasthouden", "12:45–13:30 verkopen aan het net", "vanaf 13:30 huis op accu",
  ]);
  const en = await page({ mode: ["normal"] }, { live: live({ plan }), language: "en" });
  assert.equal(steps(en.root)[1], "12:45–13:30 sell to the grid");
  const night = planned(Array.from({ length: 60 }, (_, i) => (i < 52 ? "house" : i < 56 ? "charge" : "hold")));
  const { root: later } = await page({ mode: ["normal"] }, { live: live({ plan: night }) });
  assert.deepEqual(steps(later), ["morgen 1:00–2:00 laden uit het net", "morgen vanaf 2:00 lading vasthouden"]);
});

test("the steps follow the schedule that was sent and replace the single next step", async () => {
  const mode = ["normal", { quarters: quarters(["normal", "charge", "normal", "normal"]) }];
  const { root } = await page({ mode }, { live: live({ plan: planned(["house", "sell", "solar", "idle"]) }) });
  assert.deepEqual(steps(root), ["12:15–12:30 laden uit het net", "12:30–12:45 zon laadt de accu", "vanaf 12:45 accu rust"]);
  assert.doesNotMatch(root.text, /daarna/);
});

test("without a usable plan, control or connection there are no steps", async () => {
  const plan = planned(["house", "sell"]);
  for (const [values, changes] of [
    [{}, { plan: null }], [{}, { plan: "soon" }], [{}, { plan: [null, 3, { start_ts: "x", state: "sell" }, { start_ts: NOW + 900, state: "new" }] }],
    [{}, { plan: planned(["house"]) }], [{ mode: ["none"] }, { plan }], [{ agent_online: ["off"] }, { plan }],
  ]) {
    const { root } = await page(values, { live: live(changes) });
    assert.deepEqual(steps(root), []);
    assert.doesNotMatch(root.text, /Straks|undefined|NaN/);
  }
});

test("the battery gain of this month and this year, only when the portal sends it", async () => {
  const both = live({ battery_gain_month_eur: 21.5, battery_gain_year_eur: 304.25 });
  const gain = flat((await page(COSTS, { live: both })).root.all("gain")[0]);
  assert.match(gain, /^Accuwinst vandaag € 0,79 voorlopig Accuwinst deze maand € 21,50 Accuwinst dit jaar € 304,25 Lading die naar morgen gaat/);
  assert.match(flat((await page(COSTS, { live: both, language: "en" })).root.all("gain")[0]), /this month €21\.50 .*this year €304\.25 /);
  const one = await page(COSTS, { live: live({ battery_gain_today_eur: null, battery_gain_month_eur: null, battery_gain_year_eur: 0 }) });
  assert.equal(flat(one.root.all("gain")[0]), "Accuwinst dit jaar € 0,00 Telt niet mee in het totaal hierboven.");
  assert.doesNotMatch((await page(COSTS, { live: live() })).root.text, /deze maand|dit jaar/);
  const old = await page(COSTS, { live: { ...both, received_ts: NOW - 86400 } });
  assert.equal(old.root.all("gain").length, 0);
});
