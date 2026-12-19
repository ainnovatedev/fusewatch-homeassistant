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
| Teruglevering aan het net | De teller in kWh van stroom die je teruglevert. Leeg als je niets teruglevert. |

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
