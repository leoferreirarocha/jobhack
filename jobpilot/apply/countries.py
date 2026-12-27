"""Names of countries in English and Portuguese, folded, and the large cities that postings
write without a country. Names that are also common words or people are left out."""

# key: other names. The key itself is the English name.
NAMES = {
    "brazil": "brasil", "united states": r"u\.s\.(?:a\.)?|estados unidos|eua", "canada": "", "portugal": "",
    "united kingdom": r"uk|u\.k\.|reino unido|great britain|england|scotland|wales|inglaterra|escocia", "germany": "alemanha", "spain": "espanha",
    "france": "franca", "ireland": "irlanda", "netherlands": "holanda|paises baixos", "poland": "polonia", "argentina": "", "mexico": "", "australia": "",
    "european union": "uniao europeia", "singapore": "singapura", "india": "", "china": "", "hong kong": "", "taiwan": "", "japan": "japao",
    "south korea": "coreia do sul|korea", "indonesia": "", "malaysia": "malasia", "thailand": "tailandia", "vietnam": "vietna", "philippines": "filipinas",
    "pakistan": "paquistao", "bangladesh": "", "sri lanka": "", "nepal": "", "new zealand": "nova zelandia", "united arab emirates": r"uae|u\.a\.e\.|emirados arabes(?: unidos)?",
    "saudi arabia": "arabia saudita", "qatar": "catar", "kuwait": "", "bahrain": "", "israel": "", "egypt": "egito", "morocco": "marrocos", "tunisia": "",
    "nigeria": "", "kenya": "quenia", "ghana": "gana", "south africa": "africa do sul", "ethiopia": "etiopia", "tanzania": "", "uganda": "", "rwanda": "ruanda",
    "angola": "", "mozambique": "mocambique", "cape verde": "cabo verde", "senegal": "", "ivory coast": "costa do marfim",
    "chile": "", "colombia": "", "peru": "", "uruguay": "uruguai", "paraguay": "paraguai", "bolivia": "", "ecuador": "equador", "venezuela": "",
    "costa rica": "", "panama": "", "guatemala": "", "el salvador": "", "honduras": "", "nicaragua": "", "dominican republic": "republica dominicana", "puerto rico": "porto rico", "cuba": "",
    "italy": "italia", "belgium": "belgica", "luxembourg": "luxemburgo", "switzerland": "suica", "austria": "", "sweden": "suecia", "norway": "noruega",
    "denmark": "dinamarca", "finland": "finlandia", "iceland": "islandia", "czech republic": "czechia|republica tcheca|tchequia", "slovakia": "eslovaquia",
    "slovenia": "eslovenia", "hungary": "hungria", "romania": "romenia", "bulgaria": "", "greece": "grecia", "croatia": "croacia", "serbia": "servia",
    "bosnia": "", "albania": "", "north macedonia": "macedonia", "estonia": "", "latvia": "letonia", "lithuania": "lituania", "ukraine": "ucrania", "belarus": "",
    "russia": "", "turkey": "turkiye|turquia", "cyprus": "chipre", "malta": "", "armenia": "", "azerbaijan": "azerbaijao", "kazakhstan": "cazaquistao", "lebanon": "libano",
}
CITIES = {
    "united states": r"new york|nyc|san francisco|bay area|los angeles|seattle|austin|boston|chicago|denver|atlanta|miami|dallas|houston|washington|philadelphia|san diego|salt lake city|california|texas|florida",
    "canada": "toronto|vancouver|montreal|ottawa|calgary|ontario|quebec|british columbia", "united kingdom": "london|londres|manchester|edinburgh|bristol|cambridge",
    "germany": "berlin|berlim|munich|munique|hamburg|frankfurt|cologne", "france": "paris|lyon", "spain": "madrid|barcelona|valencia|malaga", "portugal": "lisbon|lisboa|braga",
    "netherlands": "amsterdam|rotterdam|utrecht|eindhoven", "ireland": "dublin|cork", "poland": "warsaw|varsovia|krakow|wroclaw|gdansk", "italy": "milan|milao|rome|roma",
    "sweden": "stockholm|estocolmo|gothenburg|malmo", "denmark": "copenhagen|copenhague", "norway": "oslo", "finland": "helsinki", "switzerland": "zurich|geneva|genebra",
    "austria": "vienna|viena", "belgium": "brussels|bruxelas", "czech republic": "prague|praga", "hungary": "budapest|budapeste", "romania": "bucharest|bucareste", "greece": "athens|atenas",
    "israel": "tel aviv", "united arab emirates": "dubai|abu dhabi", "india": "bangalore|bengaluru|mumbai|new delhi|delhi|hyderabad|pune|chennai|gurgaon|gurugram", "china": "shanghai|beijing|shenzhen",
    "japan": "tokyo|toquio|osaka", "south korea": "seoul|seul", "australia": "sydney|melbourne|brisbane|perth", "new zealand": "auckland|wellington",
    "argentina": "buenos aires", "chile": "santiago", "colombia": "bogota|medellin", "mexico": "mexico city|cidade do mexico|guadalajara|monterrey", "uruguay": "montevideo|montevideu",
    "south africa": "cape town|johannesburg", "kenya": "nairobi", "nigeria": "lagos", "philippines": "manila", "indonesia": "jakarta", "thailand": "bangkok", "malaysia": "kuala lumpur",
}
PATTERNS = {k: "|".join(x for x in (k, v) if x) for k, v in NAMES.items()}
# Three-letter code and dial code, as phone menus show them.
CODES = {
    "brazil": ("bra", 55), "united states": ("usa", 1), "portugal": ("prt", 351), "argentina": ("arg", 54), "mexico": ("mex", 52), "chile": ("chl", 56),
    "colombia": ("col", 57), "peru": ("per", 51), "uruguay": ("ury", 598), "spain": ("esp", 34), "france": ("fra", 33), "germany": ("deu", 49), "italy": ("ita", 39),
    "united kingdom": ("gbr", 44), "ireland": ("irl", 353), "netherlands": ("nld", 31), "canada": ("can", 1), "australia": ("aus", 61), "india": ("ind", 91),
}
# How people write their nationality.
NATIONS = {
    "brazil": r"brasileir|brazilian", "portugal": r"portugues", "united states": r"american|estadunidense|norte.american", "argentina": r"argentin", "mexico": r"mexican",
    "colombia": r"colombian", "chile": r"chilen", "peru": r"peruan|peruvian", "uruguay": r"urugua", "spain": r"espanhol|spanish", "france": r"frances|french", "italy": r"italian",
    "germany": r"alema|german", "united kingdom": r"british|britanic|ingles|english", "venezuela": r"venezuel", "angola": r"angolan", "india": r"indian", "canada": r"canad",
}
UF = dict(
    AC="acre", AL="alagoas", AP="amapa", AM="amazonas", BA="bahia", CE="ceara", DF="distrito federal", ES="espirito santo", GO="goias", MA="maranhao", MT="mato grosso",
    MS="mato grosso do sul", MG="minas gerais", PA="para", PB="paraiba", PR="parana", PE="pernambuco", PI="piaui", RJ="rio de janeiro", RN="rio grande do norte",
    RS="rio grande do sul", RO="rondonia", RR="roraima", SC="santa catarina", SP="sao paulo", SE="sergipe", TO="tocantins",
)
