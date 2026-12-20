C = """Afghanistan AFG|Albania ALB|Algeria ALG|Argentina ARG|Armenia ARM|Australia AUS|Australasia ANZ|Austria AUT|Austria-Hungary AUT|Azerbaijan AZE|Bahrain BRN|Belarus BLR|Belgium BEL|Bohemia BOH|Brazil BRA|Bulgaria BUL|Canada CAN|Chile CHN?|China CHN|Chinese Taipei TPE|Colombia COL|Croatia CRO|Cuba CUB|Czech Republic CZE|Czechia CZE|Czechoslovakia TCH|Denmark DEN|Ecuador ECU|Egypt EGY|Estonia EST|Finland FIN|France FRA|Georgia GEO|Germany GER|East Germany GDR|West Germany FRG|United Team of Germany EUA|Great Britain GBR|United Kingdom GBR|Greece GRE|Hungary HUN|India IND|Iran IRI|Iraq IRQ|Ireland IRL|Israel ISR|Italy ITA|Japan JPN|Kazakhstan KAZ|Kyrgyzstan KGZ|Latvia LAT|Lebanon LBN|Lithuania LTU|Luxembourg LUX|Moldova MDA|Mongolia MGL|Monaco MON|Netherlands NED|New Zealand NZL|Nigeria NGR|North Korea PRK|South Korea KOR|Korea KOR|North Macedonia MKD|Macedonia MKD|Norway NOR|Pakistan PAK|Poland POL|Portugal POR|Puerto Rico PUR|Romania ROU|Russia RUS|Russian Empire RU1|Soviet Union URS|Unified Team EUN|San Marino SMR|Serbia SRB|Serbia and Montenegro SCG|Yugoslavia YUG|Slovakia SVK|Slovenia SLO|Spain ESP|Sweden SWE|Switzerland SUI|Syria SYR|Tajikistan TJK|Tunisia TUN|Turkey TUR|Türkiye TUR|Turkmenistan TKM|Ukraine UKR|United Arab Republic UAR|United States USA|Uzbekistan UZB|Venezuela VEN|Mexico MEX|Peru PER|Nauru NRU|Cameroon CMR|Senegal SEN|Morocco MAR|Libya LBA|Jordan JOR|Qatar QAT|Saudi Arabia KSA|Vietnam VIE|Thailand THA|Philippines PHI|Indonesia INA|Bosnia and Herzegovina BIH|Montenegro MNE|Kosovo KOS|Cyprus CYP|Iceland ISL|Malta MLT|Belarus BLR|Individual Neutral Athletes AIN|Russian Olympic Committee ROC|RWF RUS|Refugee Olympic Team EOR|Independent Olympic Participants IOP|Austria (1919–1934) AUT|Guinea-Bissau GBS|Kenya KEN|South Africa RSA|Ghana GHA|Ivory Coast CIV|Madagascar MAD|Dominican Republic DOM|Guatemala GUA|Panama PAN|Costa Rica CRC|El Salvador ESA|Honduras HON|Nicaragua NCA|Uruguay URU|Paraguay PAR|Bolivia BOL|Jamaica JAM|Haiti HAI|Sri Lanka SRI|Bangladesh BAN|Nepal NEP|Singapore SGP|Malaysia MAS|Hong Kong HKG|Liechtenstein LIE|Andorra AND|Saar SAA|Rhodesia RHO""".split("|")
NAME2IOC = {}
for x in C:
    n, c = x.rsplit(" ", 1); NAME2IOC[n.strip().lower()] = c.rstrip("?")
NAME2IOC["chile"] = "CHI"
import re
def flag_to_name(f):
    f = re.sub(r"\.svg$|\.png$", "", f).replace("Flag_of_", "").replace("_", " ")
    f = re.sub(r"\s*\(.*?\)", "", f).strip()
    f = re.sub(r"^the ", "", f)
    return f
def ioc(name):
    if not name: return None
    n = re.sub(r"^the ", "", name.strip().lower())
    if n in NAME2IOC: return NAME2IOC[n]
    if re.fullmatch(r"[a-z]{3}", n): return n.upper()
    return None
