# Bekende treffers van de veiligheidscontrole

Stand bij invoering op 2026-12-25. De CI-job `veiligheid` laat deze treffers door en blokkeert alles wat nieuw is.
Hier staat nooit een geheime waarde. Gemeten op `origin/main` d8f9c16.

## Geheimen in de git-historie (0)

gitleaks vindt niets, niet in de historie (37 commits) en niet in de huidige bestanden.
`.gitleaks-bekend.json` is daarom leeg.

## Lekke pakketten (5)

| Pakket | Versie | Ernst (CVSS) | Opgelost in | Lek | Waar |
|--------|--------|--------------|-------------|-----|------|
| orjson | 3.13.0 | 9.8 (kritiek) | niet vermeld | PYSEC-2026-4406 / CVE-2026-120506 | `uv.lock`, alleen dev (via homeassistant) |
| orjson | 3.13.0 | 8.4 (hoog) | niet vermeld | PYSEC-2026-4404 / CVE-2026-111186 | `uv.lock`, alleen dev (via homeassistant) |
| orjson | 3.13.0 | 8.2 (hoog) | niet vermeld | PYSEC-2026-4403 / CVE-2026-111182 | `uv.lock`, alleen dev (via homeassistant) |
| orjson | 3.13.0 | 6.8 (middel) | niet vermeld | PYSEC-2026-4405 / CVE-2026-111189 | `uv.lock`, alleen dev (via homeassistant) |
| pillow | 13.0.0 | 5.7 (middel) | niet vermeld | GHSA-rr9w-vmjp-9cg9 / CVE-2026-137940 | `uv.lock`, alleen dev (via homeassistant) |

"Niet vermeld": de osv-gegevens noemen de gebruikte versie als laatst bekende kwetsbare versie en geen
oplossende versie. De integratie zelf vraagt geen pakketten (`manifest.json`); bij een gebruiker levert
Home Assistant ze.

### Waarom ze blijven (gemeten 2026-12-25)

Er is geen oplossende versie: orjson 3.13.0 en pillow 13.0.0 zijn de nieuwste op PyPI. `homeassistant==2026.12.3`
(groep `dev`) haalt ze binnen en zet ze vast. Ze gaan niet met de integratie mee: `manifest.json` vraagt geen pakketten.
Bij een gebruiker draaien de versies die zijn Home Assistant meelevert.

## Afgehandeld

- Pakket bijgewerkt: haal het blok uit `osv-scanner.toml` en de regel hierboven weg.
- Geheim ingetrokken: noteer dat hier. De regel in `.gitleaks-bekend.json` blijft, want de historie verandert niet.
