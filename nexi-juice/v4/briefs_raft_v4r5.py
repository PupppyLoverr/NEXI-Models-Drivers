"""Round-5 RAFT briefs: BALANCED light/dark (avoid re-imbalancing training data),
maximally diverse palettes and categories, distinct from the 10 held-out eval briefs.
Targets remaining measured weaknesses: thin endings (briefs demand full multi-section
pages), unprompted palette diversity (varied demanded palettes), copy richness.
Every brief demands a complete multi-section page ending with a proper footer."""
BRIEFS_RAFT_V5 = [
    # ---- LIGHT THEME (12) ----
    # saas / product
    "A landing page for a time-tracking tool for freelance designers — demanded palette: warm paper #FAF6F0 background, tomato red #E2593B accents, ink navy text. Complete page: hero, features, testimonial, pricing, footer.",
    "A landing page for a meal-planning app for busy parents — demanded palette: soft sage #EDF2E9 background, deep forest #2C4A34 accents, warm charcoal text. Full multi-section page ending in a proper footer.",
    "A pricing page for a podcast-hosting platform — demanded palette: clean porcelain #F8F7F4 background, vivid violet #6C4DE6 accents. Three pricing tiers, FAQ section, footer.",
    # editorial
    "A long-form editorial about the revival of letterpress printing — demanded palette: cream #F5EEDF background, letterpress red #B33A2B and graphite accents. Rich multi-section feature with pull quotes, ending in a colophon footer.",
    "An editorial feature on urban beekeeping in Detroit — demanded palette: honey cream #FBF3DF background, amber #C98A1B accents, deep brown text. Complete article page with image captions and footer.",
    "A magazine feature about night trains of Europe — demanded palette: mist grey #EEF0F2 background, orient-express teal #1F5F6B accents. Long-form sections, timetable inset, footer.",
    # portfolio
    "A portfolio for a ceramic artist who makes wood-fired tableware — demanded palette: kiln white #F7F3EB background, iron oxide #9C4A2F accents. Gallery sections, process story, stockist list, footer.",
    "A portfolio for a wayfinding and signage design studio — demanded palette: signal white #F4F5F3 background, traffic yellow #F0B429 accents with deep slate text. Case studies, client list, contact footer.",
    # ecommerce
    "A product page for a heritage denim brand — demanded palette: raw ecru #F2EDE3 background, indigo #2E4057 accents. Product story, fabric details, size guide, care section, footer.",
    "A store page for a small-batch hot sauce maker — demanded palette: warm sand #FAF1E3 background, habanero orange #E85D26 accents. Product grid, heat-scale section, story, footer.",
    # nonprofit / misc light
    "A donation page for a community land trust — demanded palette: meadow white #F3F6EF background, moss green #4A7C59 accents. Mission, impact stats, donation tiers, footer.",
    "A conference page for an independent type-design festival — demanded palette: paper white #FBFAF7 background, riso pink #E5548A and blue #3A56B7 accents. Schedule, speakers, tickets, footer.",
    # ---- DARK THEME (12) ----
    # saas / product
    "A landing page for a database-observability platform — demanded palette: deep graphite #15171C background, lime signal #A3E635 accents, high-contrast light text. Every heading and paragraph must be clearly readable; hero, features, metrics, footer.",
    "A landing page for a game-engine plugin marketplace — demanded palette: void purple #140F1E background, plasma magenta #E15ABF accents. Fully readable dark theme, multi-section, footer.",
    "A pricing page for a penetration-testing toolkit — demanded palette: bunker black #0E1013 background, hazard amber #F5A524 accents. Crisp readable dark UI, tier comparison, footer.",
    # editorial
    "A long-form editorial about deep-cave exploration — demanded palette: cave black #0C0B09 background, headlamp gold #E8B64C accents, bright bone-white body text. All copy legible; multi-section feature with footer.",
    "An editorial on the physics of auroras — demanded palette: polar night #0A1020 background, aurora green #4ADE80 and violet accents. Readable dark science writing, diagram sections, footer.",
    "A magazine feature on vinyl mastering engineers — demanded palette: studio black #100F0D background, copper #C97E4A accents. Warm readable dark page, interview sections, footer.",
    # portfolio
    "A portfolio for a concert-lighting designer — demanded palette: blackout #0B0A0E background, stage-cyan #37D3E8 accents. Readable text throughout, gallery sections, footer.",
    "A portfolio for a tattoo artist specializing in blackwork — demanded palette: ink black #0D0C0C background, bone #EDE6D6 text, single crimson accent. Elegant legible dark gallery, booking section, footer.",
    # ecommerce
    "A product page for a modular mechanical keyboard maker — demanded palette: carbon #121418 background, keycap-orange #F08A3C accents. Readable dark commerce, specs section, configurator teaser, footer.",
    "A store page for a natural wine club — demanded palette: cellar black #130E0D background, grape skin #8E4A6B accents. Readable dark commerce, bottle grid, club tiers, footer.",
    # dashboard / app
    "A dashboard page for a home-energy monitoring system — demanded palette: night grid #101318 background, solar yellow #FACC15 status accents. Dense readable dark data UI with footer.",
    "A promo page for a stargazing app — demanded palette: night sky #0C1222 background, starlight #E4E9F5 text, comet-teal accents. Readable dark theme, feature sections, footer.",
]
