"""The airports of this project. A destination is an arrival airport in the test. Every airport can be a backup."""
ZONES = {
    "America/New_York": "ATL BOS BWI CLT DCA DTW EWR FLL IAD JFK LGA MCO MIA PHL TPA BDL CLE CVG IND JAX PIT RDU RIC",
    "America/Chicago": "AUS BNA DAL DFW IAH MDW MSP ORD BHM MCI MEM MKE OKC SAT STL",
    "America/Denver": "DEN SLC ABQ BOI COS",
    "America/Phoenix": "PHX TUS",
    "America/Los_Angeles": "LAS LAX SAN SEA SFO GEG OAK ONT PDX SJC SMF",
}
ZONE = {a: z for z, names in ZONES.items() for a in names.split()}
# The 30 airports with the most departures, as in the Tarmac Wait project.
DESTINATIONS = "ATL AUS BNA BOS BWI CLT DAL DCA DEN DFW DTW EWR FLL IAH JFK LAS LAX LGA MCO MDW MIA MSP ORD PHL PHX SAN SEA SFO SLC TPA".split()
ALL = sorted(ZONE)
