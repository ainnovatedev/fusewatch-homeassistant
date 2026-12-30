# Setting up Fusewatch in Home Assistant

[Nederlands](instellen.nl.md)

All you need is a read key. You can skip the rest and fill it in later: open **Settings > Devices & services >
Fusewatch** and choose the gear (**Configure**).

## 1. Read key

In Fusewatch, open **Live > Settings > Read keys for Home Assistant**, create a key and paste it. It starts with `fwl_`
and can only read.

## 2. Is this your P1 meter?

The P1 meter is your smart meter. Its readings let Home Assistant show what your electricity costs per day. If you set up
the energy dashboard, they are already filled in. Is your meter not in the list? Connect it to Home Assistant first.

| Question | What to choose |
|---|---|
| Use from the grid | The meter in kWh for electricity you take from the grid. Often there are two: day and night. |
| Return to the grid | The meter in kWh for electricity you return. Leave empty if you return nothing. With solar panels, always fill it in: without this meter Fusewatch cannot correct what you return. |

Then choose **Done** or **Add gas and fixed costs**.

## 3. Gas and fixed costs

Take your annual or monthly energy bill. Copy the amounts including VAT. What you leave empty is not counted.

| Question | Where to find it on a Dutch bill |
|---|---|
| The amounts are per | Day, month or year, as on your bill |
| Grid operator, electricity | Heading netbeheer, netbeheerkosten or systeembeheerkosten |
| Fixed costs, electricity | Heading vaste leveringskosten stroom, also in your contract; this differs between suppliers |
| Energy tax reduction | Heading vermindering energiebelasting. You get this back; no minus sign needed |
| Gas meter | The meter in m³ in Home Assistant, usually from the same smart meter |
| Gas price | Your contract or bill: the price per m³ including taxes and VAT |
| Or: entity with the gas price | Only if your gas price keeps changing and is already in Home Assistant |
| Grid operator, gas | Heading netbeheer gas |

**Does your bill mix amounts per month and per year?** Choose year and multiply the monthly amounts by 12.

**Why do I see different amounts later?** Fusewatch stores everything per day. An amount per year is then shown
divided by 365. What you do not change stays exactly the same, even if you choose month or year for another amount.

## 4. Send meter reading

You can skip this. With a meter key, Home Assistant sends the reading of your P1 meter to Fusewatch every night.
Fusewatch uses it to correct your electricity costs per day. You only find this under the gear (**Configure**), at
**Send meter reading**. It only works if you chose your meters at question 2.

| Question | What to enter |
|---|---|
| Meter key | The key that starts with `fwm_`. Leave empty if you do not want to send anything back. |

**Where do you create the meter key?** In Fusewatch, on the same screen as the read keys: **Live > Settings > Read keys
for Home Assistant**, under **Meter key for your P1 meter**. If you do not see that heading, sending readings is not
switched on in Fusewatch yet.

**Do you have one meter for day and one for night?** Choose both at question 2, or the meter reading is wrong.

**Want to stop?** Clear the field. What has already been sent stays in Fusewatch. If you revoke the meter key in
Fusewatch, those readings are deleted.

## 5. Your own dashboard and automations

There is nothing to set up here. The figures on the Fusewatch page are also sensors:

| Name | Entity | What it is |
|---|---|---|
| Solar today | `sensor.fusewatch_solar_today` | kWh from your solar panels |
| Home today | `sensor.fusewatch_house_today` | kWh your home used |
| From grid today | `sensor.fusewatch_grid_import_today` | kWh from the grid |
| To grid today | `sensor.fusewatch_grid_export_today` | kWh to the grid |
| To battery today | `sensor.fusewatch_battery_charge_today` | kWh into the battery |
| From battery today | `sensor.fusewatch_battery_discharge_today` | kWh out of the battery |
| Battery gain today | `sensor.fusewatch_battery_gain_today` | Euro; below zero the battery cost money |
| Battery gain this month | `sensor.fusewatch_battery_gain_month` | Euro; below zero the battery cost money |
| Battery gain this year | `sensor.fusewatch_battery_gain_year` | Euro; below zero the battery cost money |
| Cheapest from now on: start | `sensor.fusewatch_cheapest_start` | Time the cheapest hours start |
| Cheapest from now on: end | `sensor.fusewatch_cheapest_end` | Time they end |
| Cheapest from now on: price | `sensor.fusewatch_cheapest_price` | Lowest price in euro per kWh |

**Why is a total sometimes unavailable?** Just after midnight Home Assistant waits for the first figures of the new day.
That usually takes a few minutes.

**When is it cheapest?** This only looks at today, from now on, and moves along every quarter of an hour. If the price
stays the same, there is no value. Cheapest can differ from the best moment, because Fusewatch chooses that itself.
