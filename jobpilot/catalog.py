"""Curated boards with public listings. New profiles subscribe to a smaller set."""

from .gamefeeds import FEEDS
from .brazil import BOARDS as BRAZIL

STUDIOS = {
    "studio:67bits": "67 Bits",
    "studio:datal": "DATAL Projects",
    "lever:fanatee": "Fanatee",
    "lever:larian": "Larian Studios",
    "lever:kabam": "Kabam",
    "lever:easybrain": "Easybrain",
    "lever:jamcity": "Jam City",
    "lever:amanotes": "Amanotes",
    "lever:sandboxvr": "Sandbox VR",
    "ashby:thatgamecompany": "thatgamecompany",
    "ashby:gardens": "Gardens Interactive",
    "ashby:voodoo": "Voodoo",
    "workable:testronic": "Testronic",
    "workable:zeptolab": "ZeptoLab",
    "workable:sperasoft": "Sperasoft",
    "workable:homa-games": "Homa Games",
    "workable:rebellion": "Rebellion",
    "greenhouse:crystaldynamics": "Crystal Dynamics",
    "greenhouse:sonyinteractiveentertainmentglobal": "Sony Interactive Entertainment",
    "greenhouse:31stunion": "31st Union",
    "greenhouse:hangar13": "Hangar 13",
    "greenhouse:visualconcepts": "Visual Concepts",
    "greenhouse:nintendo": "Nintendo",
    "greenhouse:krafton": "KRAFTON",
}
CATALOG = {
    "greenhouse:arcoeducacao": "Arco Educação",
    "greenhouse:khanacademy": "Khan Academy",
    "greenhouse:teachinglab": "Teaching Lab",
    "greenhouse:givewell": "GiveWell",
    "greenhouse:everlaw": "Everlaw",
    "greenhouse:inter": "Inter",
    "greenhouse:brex": "Brex",
    "greenhouse:xpinc": "XP Inc.",
    "greenhouse:sumup": "SumUp",
    "greenhouse:jusbrasil": "Jusbrasil",
    "greenhouse:bungie": "Bungie",
    "greenhouse:epicgames": "Epic Games",
    "greenhouse:2k": "2K",
    "greenhouse:riotgames": "Riot Games",
    "greenhouse:discord": "Discord",
    "greenhouse:roblox": "Roblox",
    "greenhouse:scopely": "Scopely",
    "greenhouse:naughtyDog": "Naughty Dog",
    "greenhouse:rockstargames": "Rockstar Games",
    "greenhouse:cloudflare": "Cloudflare",
    "greenhouse:gitlab": "GitLab",
    "greenhouse:canonical": "Canonical",
    "greenhouse:elastic": "Elastic",
    "greenhouse:grafanalabs": "Grafana Labs",
    "greenhouse:mongodb": "MongoDB",
    "greenhouse:datadog": "Datadog",
    "greenhouse:vercel": "Vercel",
    "greenhouse:netlify": "Netlify",
    "greenhouse:duolingo": "Duolingo",
    "greenhouse:figma": "Figma",
    "greenhouse:mixpanel": "Mixpanel",
    "greenhouse:stripe": "Stripe",
    "greenhouse:reddit": "Reddit",
    "greenhouse:coursera": "Coursera",
    "greenhouse:airtable": "Airtable",
    "greenhouse:backblaze": "Backblaze",
    "greenhouse:twilio": "Twilio",
    "greenhouse:fastly": "Fastly",
    "lever:matchgroup": "Match Group",
    "lever:binance": "Binance",
    "lever:crypto": "Crypto.com",
    "ashby:linear": "Linear",
    "ashby:notion": "Notion",
    "ashby:ramp": "Ramp",
    "ashby:replit": "Replit",
    "ashby:plain": "Plain",
    "ashby:posthog": "PostHog",
    "ashby:supabase": "Supabase",
    "ashby:rescale": "Rescale",
    "ashby:docker": "Docker",
    "ashby:lovable": "Lovable",
    "ashby:sentry": "Sentry",
    "ashby:openai": "OpenAI",
    "ashby:cohere": "Cohere",
    "ashby:elevenlabs": "ElevenLabs",
    "ashby:ashby": "Ashby",
    "ashby:perplexity": "Perplexity",
    "ashby:deepgram": "Deepgram",
    "ashby:railway": "Railway",
    "ashby:vanta": "Vanta",
    "ashby:render": "Render",
    "ashby:pennylane": "Pennylane",
    "ashby:runpod": "Runpod",
    "ashby:snowflake": "Snowflake",
    "ashby:zapier": "Zapier",
    "ashby:n8n": "n8n",
    "ashby:runway": "Runway",
    "ashby:roboflow": "Roboflow",
    "ashby:contra": "Contra",
    "greenhouse:betsson": "Betsson",
    "greenhouse:dreamgames": "Dream Games",
    "greenhouse:crunchyroll": "Crunchyroll",
    "greenhouse:bitmovin": "Bitmovin",
    "greenhouse:airbnb": "Airbnb",
    "greenhouse:doordashinternational": "DoorDash International",
    "greenhouse:c6bank": "C6 Bank",
    "greenhouse:ebanx": "EBANX",
    "greenhouse:databricks": "Databricks",
    "greenhouse:ifoodcarreiras": "iFood",
    "greenhouse:bancopan": "Banco PAN",
    "greenhouse:bees": "BEES",
    "greenhouse:agibank": "Agibank",
    "greenhouse:gofundme": "GoFundMe",
    "greenhouse:adyen": "Adyen",
    "greenhouse:blockchain": "Blockchain",
}
CATALOG.update(STUDIOS)
CATALOG.update(BRAZIL)
CATALOG.update({"feed:" + slug: spec[0] for slug, spec in FEEDS.items()})
GAME_BOARDS = {
    k: v
    for k, v in CATALOG.items()
    if k in STUDIOS
    or k.startswith("feed:")
    or k.split(":")[1]
    in "bungie epicgames 2k riotgames roblox scopely naughtyDog rockstargames dreamgames".split()
}
GAME_BOARDS["greenhouse:wildlifestudios"] = "Wildlife Studios"
STARTER = {
    k: v
    for k, v in CATALOG.items()
    if k.split(":")[1]
    in "positivo pucpr grupomarista mattosfilho tozzinifreire hospitaloswaldocruz cimed weg jsl cea arcoeducacao khanacademy teachinglab givewell everlaw inter xpinc jusbrasil epicgames riotgames roblox 2k gitlab ebanx c6bank ifoodcarreiras bees agibank supabase docker".split()
}
