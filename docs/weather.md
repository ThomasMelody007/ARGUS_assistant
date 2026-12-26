# Weather preview

A manual, opt-in Open-Meteo forecast lookup uses approximate coordinates rounded
to 0.01 degrees (roughly kilometre-scale latitude). It requests current model
conditions and daily minimum/maximum temperature and precipitation probability
in UTC. Current conditions are model estimates, not a physical sensor.

The public API has usage terms and non-commercial access conditions; review
those before commercial deployment. API protocol fixtures are tested, and a live fixed non-personal sample forecast passed in [52012145014](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52012145014) on 26 December 2026. This verifies the feed schema, not the accuracy of the model. No automatic location discovery or scheduled
external lookups are enabled.

Source: https://open-meteo.com/en/docs

Enable optional external providers in Settings before making a manual lookup.
