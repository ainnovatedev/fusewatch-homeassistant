# Fusewatch for Home Assistant

See your Fusewatch agent in Home Assistant: battery charge, power, the electricity price and the best moment to
switch something on. The integration only reads. It cannot control anything.

1. In Fusewatch, open **Live > Settings > Read keys for Home Assistant** and create a key.
2. Install and restart, then go to **Settings > Devices & services > Add integration > Fusewatch** and paste the key.

**Fusewatch** then appears in the sidebar, with the tabs Home and Live. Live shows your Fusewatch screen. Only
administrators see it, because its address contains the read key.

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

`sensor.fusewatch_price_now` has the prices of today and tomorrow in its `prices` attribute.

If Home Assistant reads your P1 meter, the integration also shows what electricity and gas cost today and yesterday.
You can change the meter later under **Configure**. A day is marked `approximate` when readings or prices are
missing.

Do you have an old `rest:` block for the same agent? Remove it and restart first. Then delete the old Fusewatch
entities, or the new ones get names ending in `_2`.

Coming from GitHub? Add `https://github.com/ainnovatedev/fusewatch-homeassistant` as a custom repository (type:
integration) under **Settings > Marketplace**. This needs Home Assistant 2026.12 or newer.

Development: see [docs/ontwikkelen.md](docs/ontwikkelen.md).

<details><summary>Nederlands</summary>

Zie je Fusewatch-agent in Home Assistant: de lading van de accu, het vermogen, de stroomprijs en het beste moment om
iets aan te zetten. De integratie leest alleen. Ze kan niets aansturen.

1. Open in Fusewatch **Live > Instellingen > Leessleutels voor Home Assistant** en maak een sleutel.
2. Installeer en herstart. Ga dan naar **Instellingen > Apparaten en diensten > Integratie toevoegen > Fusewatch** en
   plak de sleutel.

Daarna staat **Fusewatch** in de zijbalk, met de tabs Thuis en Live. Live toont je Fusewatch-scherm. Alleen beheerders
zien het, want in het adres staat de leessleutel.

Gebruik `binary_sensor.fusewatch_good_moment` als trigger om de vaatwasser te starten als stroom goedkoop is. Het
voorbeeld hierboven werkt ook hier.

`from: "off"` voorkomt dat de automatisering twee keer afgaat. Na een mislukte lezing wordt de sensor `unavailable` en
daarna weer `on`, en dat telt anders als een nieuw goed moment.

`sensor.fusewatch_price_now` heeft de prijzen van vandaag en morgen in het attribuut `prices`.

Leest Home Assistant je P1-meter uit, dan zie je ook wat stroom en gas vandaag en gisteren kosten. De meter wijzig je later
onder **Configureren**. Ontbreken er metingen of prijzen, dan staat de dag op `approximate` (bij benadering).

Heb je al een oud `rest:`-blok voor dezelfde agent? Haal dat eerst weg en herstart. Verwijder daarna de oude
Fusewatch-entiteiten, anders krijgen de nieuwe een naam die eindigt op `_2`.

Kom je via GitHub? Voeg `https://github.com/ainnovatedev/fusewatch-homeassistant` toe als eigen repository (type:
integratie) onder **Instellingen > Marketplace**. Je hebt Home Assistant 2026.12 of nieuwer nodig.

</details>
