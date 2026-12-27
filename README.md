# Fusewatch for Home Assistant

See your Fusewatch agent in Home Assistant: battery charge, power, the electricity price and the best moment to
switch something on. The integration cannot control anything. It only reads, unless you enter a meter key under
**Configure**: then it sends one meter reading to Fusewatch every night.

1. In Fusewatch, open **Live > Settings > Read keys for Home Assistant** and create a key.
2. Install and restart, then go to **Settings > Devices & services > Add integration > Fusewatch** and paste the key.

**Fusewatch** then appears in the sidebar: one page with the power now, the current per phase, what the battery will do,
the electricity price and the costs per day. In the price chart, bars that are over are filled with the share of the use
that came from measured solar. Administrators and users who may view all
Fusewatch entities can open it. Home Assistant gives every normal user that right, also accounts for guests. A user
without it still sees the item in the sidebar, but the page stays empty and says that access is missing.

Use `binary_sensor.fusewatch_good_moment` as a trigger to start the dishwasher when electricity is cheap.

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.fusewatch_good_moment
    from: "off"
    to: "on"
```

`from: "off"` stops the automation from running twice. After a failed reading the sensor goes unavailable and back to
on, which would count as a new good moment.

`sensor.fusewatch_price_now` has the prices of today and tomorrow in its `prices` attribute, and
`sensor.fusewatch_mode` has the plan per quarter of an hour in `quarters`.

If Home Assistant reads your P1 meter, the integration also shows what electricity and gas cost today and yesterday.
You can change the meter, gas, fixed costs and the meter key later under **Configure**; see
[every question explained](docs/setup.en.md). A day is marked `approximate` when readings or prices are
missing.

Do you have an old `rest:` block for the same agent? Remove it and restart first. Then delete the old Fusewatch
entities, or the new ones get names ending in `_2`.

Coming from GitHub? Add `https://github.com/ainnovatedev/fusewatch-homeassistant` as a custom repository (type:
integration) under **Settings > Marketplace**. This needs Home Assistant 2026.12 or newer.

Development: see [docs/ontwikkelen.md](docs/ontwikkelen.md).

<details><summary>Nederlands</summary>

Zie je Fusewatch-agent in Home Assistant: de lading van de accu, het vermogen, de stroomprijs en het beste moment om
iets aan te zetten. De integratie kan niets aansturen. Ze leest alleen, tenzij je onder **Configureer** een meetsleutel
invult: dan stuurt ze elke nacht één meterstand naar Fusewatch.

1. Open in Fusewatch **Live > Instellingen > Leessleutels voor Home Assistant** en maak een sleutel.
2. Installeer en herstart. Ga dan naar **Instellingen > Apparaten en diensten > Integratie toevoegen > Fusewatch** en
   plak de sleutel.

Daarna staat **Fusewatch** in de zijbalk: één pagina met de stroom nu, de stroom per fase, wat de accu gaat doen,
de stroomprijs en de kosten per dag. In de prijsgrafiek zijn voorbije staven gevuld met het deel van het verbruik dat uit
gemeten zon kwam. Beheerders en gebruikers die alle Fusewatch-entiteiten
mogen bekijken, kunnen haar openen. Home Assistant geeft elke gewone gebruiker dat recht, ook accounts voor gasten. Wie
het niet heeft, ziet het item nog wel in de zijbalk, maar de pagina blijft leeg en meldt dat de toegang ontbreekt.

Gebruik `binary_sensor.fusewatch_good_moment` als trigger om de vaatwasser te starten als stroom goedkoop is. Het
voorbeeld hierboven werkt ook hier.

`from: "off"` voorkomt dat de automatisering twee keer afgaat. Na een mislukte lezing wordt de sensor `unavailable` en
daarna weer `on`, en dat telt anders als een nieuw goed moment.

`sensor.fusewatch_price_now` heeft de prijzen van vandaag en morgen in het attribuut `prices`, en
`sensor.fusewatch_mode` het plan per kwartier in `quarters`.

Leest Home Assistant je P1-meter uit, dan zie je ook wat stroom en gas vandaag en gisteren kosten. De meter, gas, vaste kosten
en de meetsleutel wijzig je later onder **Configureer**; zie [uitleg bij elke vraag](docs/instellen.nl.md). Ontbreken er metingen of prijzen, dan staat de dag op `approximate` (bij benadering).

Heb je al een oud `rest:`-blok voor dezelfde agent? Haal dat eerst weg en herstart. Verwijder daarna de oude
Fusewatch-entiteiten, anders krijgen de nieuwe een naam die eindigt op `_2`.

Kom je via GitHub? Voeg `https://github.com/ainnovatedev/fusewatch-homeassistant` toe als eigen repository (type:
integratie) onder **Instellingen > Marketplace**. Je hebt Home Assistant 2026.12 of nieuwer nodig.

</details>
