# Weather preview

A manual, opt-in Open-Meteo forecast lookup uses approximate coordinates rounded
to 0.01 degrees (roughly kilometre-scale latitude). It requests current model
conditions and daily minimum/maximum temperature and precipitation probability
in UTC. Current conditions are model estimates, not a physical sensor.

The public API has usage terms and non-commercial access conditions; review
those before commercial deployment. API protocol fixtures are tested but live
availability is not verified. No automatic location discovery or scheduled
external lookups are enabled.

Source: https://open-meteo.com/en/docs

Enable optional external providers in Settings before making a manual lookup.
