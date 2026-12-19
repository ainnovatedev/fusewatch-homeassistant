# Fusewatch for Home Assistant

*[Nederlands](#nederlands)*

See your Fusewatch agent in Home Assistant: battery charge, power, the electricity price and the best moment to
switch something on. The integration only reads; it cannot control anything.

1. Needs Home Assistant 2026.12 or newer. Add `https://github.com/ainnovatedev/fusewatch-homeassistant` as a
   custom repository (type: integration) under **Settings > Marketplace**, install Fusewatch and restart.
2. In Fusewatch, open **Live > Settings > Read keys for Home Assistant** and create a key.
3. In Home Assistant, go to **Settings > Devices & services > Add integration > Fusewatch** and paste the key.

**Fusewatch** then appears in the sidebar, with the tabs Home and Live. Live shows your Fusewatch screen; only
administrators see it, because its address contains the read key.

Use `binary_sensor.fusewatch_good_moment` as a trigger to start the dishwasher when electricity is cheap.

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.fusewatch_good_moment
    from: "off"
    to: "on"
```

`from: "off"` keeps the automation from running twice: after a failed reading the sensor goes unavailable and then back
to on, which would otherwise count as a new good moment.

`sensor.fusewatch_price_now` has the prices of today and tomorrow in its `prices` attribute.

If Home Assistant reads your P1 meter, the integration also shows what electricity and gas cost today and yesterday. It
asks for the meter after the key; change it later under **Configure**. A day is marked `approximate` when readings or
prices are missing, such as the first day.

If you read the same agent with a `rest:` block in `configuration.yaml`, remove that first and restart. Then delete
the old Fusewatch entities under **Settings > Devices & services > Entities** before you add the integration; otherwise
the new ones get names ending in `_2` and your automations keep pointing at the old ones. Fusewatch allows one request
per agent every 30 seconds.

## Nederlands

Zie je Fusewatch-agent in Home Assistant: de lading van de accu, het vermogen, de stroomprijs en het beste moment om
iets aan te zetten. De integratie leest alleen; ze kan niets aansturen.

1. Je hebt Home Assistant 2026.12 of nieuwer nodig. Voeg onder **Instellingen > Marketplace**
   `https://github.com/ainnovatedev/fusewatch-homeassistant` toe als eigen repository (type: integratie),
   installeer Fusewatch en herstart.
2. Open in Fusewatch **Live > Instellingen > Leessleutels voor Home Assistant** en maak een sleutel.
3. Ga in Home Assistant naar **Instellingen > Apparaten en diensten > Integratie toevoegen > Fusewatch** en plak de
   sleutel.

Daarna staat **Fusewatch** in de zijbalk, met de tabs Thuis en Live. Live toont je Fusewatch-scherm; alleen beheerders
zien het, want in het adres staat de leessleutel.

Gebruik `binary_sensor.fusewatch_good_moment` als trigger om de vaatwasser te starten als stroom goedkoop is.

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.fusewatch_good_moment
    from: "off"
    to: "on"
```

`from: "off"` voorkomt dat de automatisering twee keer afgaat: na een mislukte lezing wordt de sensor `unavailable` en
daarna weer `on`, en dat telt anders als een nieuw goed moment.

`sensor.fusewatch_price_now` heeft de prijzen van vandaag en morgen in het attribuut `prices`.

Leest Home Assistant je P1-meter uit, dan zie je ook wat stroom en gas vandaag en gisteren kosten. Na de sleutel wordt
naar de meter gevraagd; wijzigen kan later onder **Configureren**. Ontbreken er metingen of prijzen, zoals op de eerste
dag, dan staat de dag op `approximate` (bij benadering).

Lees je dezelfde agent al met een `rest:`-blok in `configuration.yaml`, haal dat dan eerst weg en herstart.
Verwijder daarna de oude Fusewatch-entiteiten onder **Instellingen > Apparaten en diensten > Entiteiten** voordat je de
integratie toevoegt. Anders krijgen de nieuwe een naam die eindigt op `_2` en blijven je automatiseringen naar de oude
wijzen. Fusewatch staat per agent één verzoek per 30 seconden toe.

## Development

```shell
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check .
```
