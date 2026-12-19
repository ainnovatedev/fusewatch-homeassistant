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
| Return to the grid | The meter in kWh for electricity you return. Leave empty if you return nothing. |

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
