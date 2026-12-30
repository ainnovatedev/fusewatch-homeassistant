# Fusewatch instellen in Home Assistant

[English](setup.en.md)

Je hebt alleen een leessleutel nodig. De rest mag je overslaan en later invullen: open **Instellingen > Apparaten en
diensten > Fusewatch** en kies het tandwiel (**Configureer**).

## 1. Leessleutel

Open in Fusewatch **Live > Instellingen > Leessleutels voor Home Assistant**, maak een sleutel en plak hem. Hij begint
met `fwl_` en kan alleen lezen.

## 2. Is dit je P1-meter?

De P1-meter is je slimme meter. Met de tellers hiervan ziet Home Assistant wat je stroom per dag kost. Heb je het
energiedashboard ingesteld, dan staan ze er al. Staat je meter niet in de lijst, koppel hem dan eerst aan Home Assistant.

| Vraag | Wat kies je |
|---|---|
| Afname van het net | De teller in kWh van stroom die je van het net haalt. Vaak zijn het er twee: dag en nacht. |
| Teruglevering aan het net | De teller in kWh van stroom die je teruglevert. Leeg als je niets teruglevert. Heb je zonnepanelen, vul hem dan altijd in: zonder deze teller kan Fusewatch je teruglevering niet rechtzetten. |

Daarna kies je **Klaar** of **Gas en vaste kosten toevoegen**.

## 3. Gas en vaste kosten

Pak je jaarnota of maandfactuur. Neem de bedragen met btw over. Wat je leeg laat, telt niet mee.

| Vraag | Waar vind je het |
|---|---|
| De bedragen zijn per | Dag, maand of jaar, zoals op je factuur |
| Netbeheer stroom | Kopje netbeheer, netbeheerkosten of systeembeheerkosten op je factuur |
| Vaste kosten stroom | Kopje vaste leveringskosten stroom op je factuur of in je contract; dit verschilt per leverancier |
| Vermindering energiebelasting | Kopje vermindering energiebelasting op je factuur. Je krijgt dit terug; een minteken hoeft niet |
| Gasmeter | De teller in m³ in Home Assistant, meestal van dezelfde slimme meter |
| Gasprijs | Je contract of factuur: de prijs per m³ met belasting en btw |
| Of: entiteit met de gasprijs | Alleen als je gasprijs steeds verandert en al in Home Assistant staat |
| Netbeheer gas | Kopje netbeheer gas op je factuur |

**Staan er bedragen per maand en per jaar door elkaar?** Kies jaar en reken de maandbedragen keer 12.

**Waarom staan er later andere bedragen?** Fusewatch bewaart alles per dag. Een bedrag per jaar staat er dan gedeeld
door 365. Wat je niet wijzigt, blijft precies gelijk, ook als je voor een ander bedrag maand of jaar kiest.

## 4. Meterstand terugsturen

Dit mag je overslaan. Met een meetsleutel stuurt Home Assistant elke nacht de stand van je P1-meter naar Fusewatch.
Daarmee worden je stroomkosten per dag in Fusewatch rechtgezet. Je vindt het alleen onder het tandwiel
(**Configureer**), bij **Meterstand terugsturen**. Het werkt alleen als je bij vraag 2 je tellers hebt gekozen.

| Vraag | Wat vul je in |
|---|---|
| Meetsleutel | De sleutel die begint met `fwm_`. Leeg als je niets wilt terugsturen. |

**Waar maak je de meetsleutel?** In Fusewatch, op hetzelfde scherm als de leessleutels: **Live > Instellingen >
Leessleutels voor Home Assistant**, onder **Meetsleutel voor je P1-meter**. Zie je dat kopje niet, dan staat het
terugsturen in Fusewatch nog niet aan.

**Heb je een teller voor dag en een voor nacht?** Kies ze dan allebei bij vraag 2, anders klopt de meterstand niet.

**Wil je stoppen?** Maak het veld leeg. Wat al verstuurd is, blijft in Fusewatch staan. Trek je de meetsleutel in
Fusewatch in, dan worden die meterstanden gewist.

## 5. Eigen dashboard en automatiseringen

Hier hoef je niets in te stellen. De getallen op de Fusewatch-pagina zijn ook sensoren:

| Naam | Entiteit | Wat is het |
|---|---|---|
| Zon vandaag | `sensor.fusewatch_solar_today` | kWh van je zonnepanelen |
| Huis vandaag | `sensor.fusewatch_house_today` | kWh die je huis verbruikte |
| Uit net vandaag | `sensor.fusewatch_grid_import_today` | kWh van het net |
| Naar net vandaag | `sensor.fusewatch_grid_export_today` | kWh naar het net |
| In de accu vandaag | `sensor.fusewatch_battery_charge_today` | kWh de accu in |
| Uit de accu vandaag | `sensor.fusewatch_battery_discharge_today` | kWh de accu uit |
| Accuwinst vandaag | `sensor.fusewatch_battery_gain_today` | Euro; onder nul kostte de accu geld |
| Accuwinst deze maand | `sensor.fusewatch_battery_gain_month` | Euro; onder nul kostte de accu geld |
| Accuwinst dit jaar | `sensor.fusewatch_battery_gain_year` | Euro; onder nul kostte de accu geld |
| Goedkoopst vanaf nu: begin | `sensor.fusewatch_cheapest_start` | Tijd waarop de goedkoopste uren beginnen |
| Goedkoopst vanaf nu: einde | `sensor.fusewatch_cheapest_end` | Tijd waarop ze eindigen |
| Goedkoopst vanaf nu: prijs | `sensor.fusewatch_cheapest_price` | Laagste prijs in euro per kWh |

**Waarom is een totaal soms niet beschikbaar?** Vlak na middernacht wacht Home Assistant op de eerste getallen van de
nieuwe dag. Dat duurt meestal een paar minuten.

**Wanneer is het goedkoopst?** Dit kijkt alleen naar vandaag, vanaf nu, en schuift elk kwartier mee. Blijft de prijs
gelijk, dan is er geen waarde. Goedkoopst kan afwijken van het beste moment, want dat kiest Fusewatch zelf.
