"""Numbers in words, from 13 to 999,999, in the languages for which said.py has none: "vingt-cinq", "двести пятьдесят", "honderdvijfentwintig". Without them "vingt-cinq tonnes" was read as 5 tonnes.

The small ones stand for too much else ("un", "seis") and are only read where their unit follows: that is done in numbers.py."""
import re

from .said import fold

# 1 to 9; 10 to 19; 20, 30 ... 90; 100, 200 ... 900; a thousand. "/" stands between two ways to say the same. After that what may stand between the hundreds and the rest, and how ten and one are put together:
# "t o" the one behind the ten, "o t" before it, with what may stand between them.
SAID = {
    "bg": ("един/една/едно два/две три четири пет шест седем осем девет", "десет единадесет/единайсет дванадесет/дванайсет тринадесет/тринайсет четиринадесет/четиринайсет петнадесет/петнайсет шестнадесет/шестнайсет седемнадесет/седемнайсет осемнадесет/осемнайсет деветнадесет/деветнайсет",
           "двадесет/двайсет тридесет/трийсет четиридесет/четирийсет петдесет шестдесет/шейсет седемдесет осемдесет деветдесет", "сто двеста/двесте триста/тристе четиристотин петстотин шестстотин седемстотин осемстотин деветстотин", "хиляда/хиляди", "и", "t и o"),
    "cs": ("jeden/jedna/jedno/jedn dva/dve tri ctyri pet/peti sest/sesti sedm/sedmi osm/osmi devet/deviti", "deset jedenact dvanact trinact ctrnact patnact sestnact sedmnact osmnact devatenact", "dvacet/dvaceti tricet/triceti ctyricet/ctyriceti padesat/padesati sedesat/sedesati sedmdesat/sedmdesati osmdesat/osmdesati devadesat/devadesati",
           "sto dve_ste tri_sta ctyri_sta pet_set sest_set sedm_set osm_set devet_set", "tisic/tisice", "", "t o|o a t"),
    "da": ("en/et to tre fire fem seks syv/syv otte/otte ni", "ti elleve tolv tretten fjorten femten seksten sytten atten nitten", "tyve tredive/tredve fyrre/fyrretyve halvtreds tres/treds halvfjerds firs halvfems",
           "hundrede/hundred/et_hundrede/et_hundred to_hundrede/to_hundred tre_hundrede/tre_hundred fire_hundrede/fire_hundred fem_hundrede/fem_hundred seks_hundrede/seks_hundred syv_hundrede/syv_hundred otte_hundrede/otte_hundred ni_hundrede/ni_hundred", "tusind/tusinde/ettusind/ettusinde", "og", "o og t"),
    "es": ("uno/un/una dos tres cuatro cinco seis siete ocho nueve", "diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve", "veinte/veinti treinta cuarenta cincuenta sesenta setenta ochenta noventa",
           "cien/ciento doscientos/doscientas trescientos/trescientas cuatrocientos/cuatrocientas quinientos/quinientas seiscientos/seiscientas setecientos/setecientas ochocientos/ochocientas novecientos/novecientas", "mil", "", "t y o"),
    "et": ("uks kaks kolm neli viis kuus seitse kaheksa uheksa", "kumme uksteist kaksteist kolmteist neliteist viisteist kuusteist seitseteist kaheksateist uheksateist", "kaks_kummend/kaks_kend kolm_kummend/kolm_kend neli_kummend/neli_kend viis_kummend/viis_kend kuus_kummend/kuus_kend seitse_kummend/seitse_kend kaheksa_kummend/kaheksa_kend uheksa_kummend/uheksa_kend",
           "sada/uks_sada kaks_sada kolm_sada neli_sada viis_sada kuus_sada seitse_sada kaheksa_sada uheksa_sada", "tuhat", "", "t o"),
    "fi": ("yksi/yks kaksi/kaks kolme/kol nelja viisi/viis kuusi/kuus seitseman/seittaman kahdeksan/kaheksan yhdeksan/yheksan", "kymmenen yksitoista kaksitoista kolmetoista neljatoista viisitoista kuusitoista seitsemantoista kahdeksantoista yhdeksantoista", "kaksi_kymmenta/kaks_kyt/kaks_kymmenta kolme_kymmenta/kol_kyt nelja_kymmenta/nel_kyt viisi_kymmenta/viis_kyt/viis_kymmenta kuusi_kymmenta/kuus_kyt/kuus_kymmenta seitseman_kymmenta/seit_kyt/seitsen_kyt kahdeksan_kymmenta/kaheksan_kyt yhdeksan_kymmenta/yheksan_kyt",
           "sata kaksi_sataa/kaks_sataa kolme_sataa nelja_sataa viisi_sataa/viis_sataa kuusi_sataa/kuus_sataa seitseman_sataa kahdeksan_sataa yhdeksan_sataa", "tuhat/tuhatta", "", "t o"),
    "fr": ("un/une deux trois quatre cinq six sept huit neuf", "dix onze douze treize quatorze quinze seize dix_sept dix_huit dix_neuf", "vingt/vingts trente quarante cinquante soixante septante/soixante_dix quatre_vingt/quatre_vingts/huitante/octante nonante/quatre_vingt_dix",
           "cent/cents deux_cent/deux_cents trois_cent/trois_cents quatre_cent/quatre_cents cinq_cent/cinq_cents six_cent/six_cents sept_cent/sept_cents huit_cent/huit_cents neuf_cent/neuf_cents", "mille", "", "t et o"),
    "hr": ("jedan/jedna/jedno dva/dvije/dve tri četiri/četri pet šest sedam osam devet", "deset jedanaest dvanaest trinaest četrnaest petnaest šesnaest sedamnaest osamnaest devetnaest", "dvadeset/dvajset trideset četrdeset pedeset šezdeset sedamdeset osamdeset devedeset",
           "sto/stotinu dvjesto/dvjesta/dvesto/dvesta/dvije_stotine/dve_stotine tristo/trista/tri_stotine četiristo/četiri_stotine/četristo petsto/pet_stotina šesto/šeststo/šest_stotina sedamsto/sedam_stotina osamsto/osam_stotina devetsto/devet_stotina", "tisuću/tisuća/tisuće/hiljadu/hiljada/hiljade", "i", "t i o"),
    "it": ("uno/un/una due tre quattro cinque sei sette otto nove", "dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove", "venti/vent trenta/trent quaranta/quarant cinquanta/cinquant sessanta/sessant settanta/settant ottanta/ottant novanta/novant",
           "cento/cent due_cento/due_cent tre_cento/tre_cent quattro_cento/quattro_cent cinque_cento/cinque_cent sei_cento/sei_cent sette_cento/sette_cent otto_cento/otto_cent nove_cento/nove_cent", "mille/mila", "e", "t o"),
    "lt": ("vienas/viena/vieno du/dvi/dvieju trys/tris/triju keturi/keturis/keturiu/keturios/keturias penki/penkis/penkiu/penkios/penkias sesi/sesis/sesiu/sesios/sesias septyni/septynis/septyniu/septynios/septynias astuoni/astuonis/astuoniu/astuonios/astuonias devyni/devynis/devyniu/devynios/devynias", "desimt vienuolika dvylika trylika keturiolika penkiolika sesiolika septyniolika astuoniolika devyniolika",
           "dvidesimt trisdesimt keturiasdesimt penkiasdesimt sesiasdesimt septyniasdesimt astuoniasdesimt devyniasdesimt", "simtas/simta/simto/vienas_simtas/viena_simta/vieno_simto du_simtai/du_simtus/dvieju_simtu trys_simtai/tris_simtus/triju_simtu keturi_simtai/keturis_simtus/keturiu_simtu penki_simtai/penkis_simtus/penkiu_simtu sesi_simtai/sesis_simtus/sesiu_simtu septyni_simtai/septynis_simtus/septyniu_simtu astuoni_simtai/astuonis_simtus/astuoniu_simtu devyni_simtai/devynis_simtus/devyniu_simtu", "tukstantis/tukstanti/tukstanciai/tukstanciu/tukstancius", "", "t o"),
    "lv": ("viens/viena/vienu divi/divas/divus tris/trim cetri/cetras/cetrus pieci/piecas/piecus sesi/sesas/sesus septini/septinas/septinus astoni/astonas/astonus devini/devinas/devinus", "desmit vienpadsmit divpadsmit trispadsmit cetrpadsmit piecpadsmit sespadsmit septinpadsmit astonpadsmit devinpadsmit",
           "divdesmit trisdesmit cetrdesmit piecdesmit sesdesmit septindesmit astondesmit devindesmit", "simts/simtu/simt divsimt/divi_simti/divus_simtus trissimt/tris_simti/tris_simtus cetrsimt/cetri_simti/cetrus_simtus piecsimt/pieci_simti/piecus_simtus sessimt/sesi_simti/sesus_simtus septinsimt/septini_simti/septinus_simtus astonsimt/astoni_simti/astonus_simtus devinsimt/devini_simti/devinus_simtus", "tukstos/tukstotis/tukstosi/tukstosus/tukstosu/tukstots", "", "t o"),
    "nl": ("een twee drie vier vijf zes zeven acht negen", "tien elf twaalf dertien veertien vijftien zestien zeventien achttien negentien", "twintig dertig veertig vijftig zestig zeventig tachtig negentig",
           "honderd/een_honderd twee_honderd drie_honderd vier_honderd vijf_honderd zes_honderd zeven_honderd acht_honderd negen_honderd", "duizend", "en", "o en t"),
    "no": ("en/ett/et to tre fire fem seks sju/syv atte ni", "ti elleve tolv tretten fjorten femten seksten sytten atten nitten", "tjue/tyve tretti/tredve forti/førti femti seksti sytti atti nitti",
           "hundre/ett_hundre/et_hundre/en_hundre to_hundre tre_hundre fire_hundre fem_hundre seks_hundre sju_hundre/syv_hundre atte_hundre ni_hundre", "tusen/ettusen", "og", "t o|o og t"),
    "pt": ("um/uma dois/duas tres quatro cinco seis sete oito nove", "dez onze doze treze catorze/quatorze quinze dezesseis/dezasseis dezessete/dezassete dezoito dezenove/dezanove", "vinte trinta quarenta cinquenta sessenta setenta oitenta noventa",
           "cem/cento duzentos/duzentas trezentos/trezentas quatrocentos/quatrocentas quinhentos/quinhentas seiscentos/seiscentas setecentos/setecentas oitocentos/oitocentas novecentos/novecentas", "mil", "e", "t e o"),
    "ro": ("unu/un/una/o doi/doua trei patru cinci sase sapte opt noua", "zece unsprezece doisprezece/douasprezece treisprezece paisprezece cincisprezece/cinsprezece saisprezece saptesprezece optsprezece/optisprezece nouasprezece", "doua_zeci trei_zeci patru_zeci cinci_zeci sai_zeci/sase_zeci sapte_zeci opt_zeci noua_zeci",
           "o_suta/suta doua_sute trei_sute patru_sute cinci_sute sase_sute sapte_sute opt_sute noua_sute", "mie/mii/o_mie", "", "t si o"),
    "ru": ("один/одна/одно/одного/однои два/две/двух три/трех четыре/четырех пять/пяти шесть/шести семь/семи восемь/восьми девять/девяти", "десять/десяти одиннадцать/одиннадцати двенадцать/двенадцати тринадцать/тринадцати четырнадцать/четырнадцати пятнадцать/пятнадцати шестнадцать/шестнадцати семнадцать/семнадцати восемнадцать/восемнадцати девятнадцать/девятнадцати",
           "двадцать/двадцати тридцать/тридцати сорок/сорока пятьдесят/пятидесяти шестьдесят/шестидесяти семьдесят/семидесяти восемьдесят/восьмидесяти девяносто/девяноста", "сто/ста двести/двухсот триста/трехсот четыреста/четырехсот пятьсот/пятисот шестьсот/шестисот семьсот/семисот восемьсот/восьмисот девятьсот/девятисот", "тысяча/тысячу/тысячи/тысяч", "", "t o"),
    "sk": ("jeden/jedna/jedno dva/dve tri styri pat/piatich sest/siestich sedem/siedmich osem/osmich devat/deviatich", "desat jedenast dvanast trinast strnast patnast sestnast sedemnast osemnast devatnast", "dvadsat/dvadsiatich tridsat/tridsiatich styridsat/styridsiatich patdesiat/patdesiatich sestdesiat/sestdesiatich sedemdesiat/sedemdesiatich osemdesiat/osemdesiatich devatdesiat/devatdesiatich",
           "sto dve_sto/dve_ste tri_sto styri_sto pat_sto sest_sto sedem_sto osem_sto devat_sto", "tisic/tisice", "", "t o"),
    "sl": ("en/ena/eno/ena dva/dve tri stiri pet/petih sest/sestih sedem/sedmih osem/osmih devet/devetih", "deset enajst dvanajst trinajst stirinajst petnajst sestnajst sedemnajst osemnajst devetnajst", "dvajset/dvajsetih trideset/tridesetih stirideset/stiridesetih petdeset/petdesetih sestdeset/sestdesetih sedemdeset/sedemdesetih osemdeset/osemdesetih devetdeset/devetdesetih",
           "sto dve_sto tri_sto stiri_sto pet_sto sest_sto sedem_sto osem_sto devet_sto", "tisoc", "", "o in t"),
    "sv": ("en/ett tva tre fyra fem sex sju atta nio", "tio elva tolv tretton fjorton femton sexton sjutton arton nitton", "tjugo trettio/tretti fyrtio/fyrti/fortio femtio/femti sextio/sexti sjuttio/sjutti attio/atti nittio/nitti",
           "hundra/ett_hundra tva_hundra tre_hundra fyra_hundra fem_hundra sex_hundra sju_hundra atta_hundra nio_hundra", "tusen/ettusen", "", "t o"),
    "ta": ("ஒன்று/ஒரு இரண்டு மூன்று நான்கு/நாலு ஐந்து/அஞ்சு ஆறு ஏழு எட்டு ஒன்பது", "பத்து பதினொன்று/பதினொரு பன்னிரண்டு பதிமூன்று பதினான்கு/பதினாலு பதினைந்து/பதினஞ்சு பதினாறு பதினேழு பதினெட்டு பத்தொன்பது", "இருபது/இருபத்து/இருபத்தி முப்பது/முப்பத்து/முப்பத்தி நாற்பது/நாற்பத்து/நாற்பத்தி ஐம்பது/ஐம்பத்து/ஐம்பத்தி அறுபது/அறுபத்து/அறுபத்தி எழுபது/எழுபத்து/எழுபத்தி எண்பது/எண்பத்து/எண்பத்தி தொண்ணூறு/தொண்ணூற்று/தொண்ணூத்தி",
           "நூறு/நூற்று/நூத்தி இருநூறு/இருநூற்று/இருநூத்தி முன்னூறு/முந்நூறு/முந்நூற்று/முன்னூற்று/முன்னூத்தி நானூறு/நானூற்று/நானூத்தி ஐநூறு/ஐந்நூறு/ஐநூற்று/ஐநூத்தி அறுநூறு/அறுநூற்று/அறுநூத்தி எழுநூறு/எழுநூற்று/எழுநூத்தி எண்ணூறு/எண்ணூற்று/எண்ணூத்தி தொள்ளாயிரம்/தொள்ளாயிரத்து/தொள்ளாயிரத்தி", "ஆயிரம்/ஆயிரத்து/ஆயிரத்தி", "", "t o"),
    "tr": ("bir iki uc dort bes altı/alti yedi sekiz dokuz", "on on_bir on_iki on_uc on_dort on_bes on_altı/on_alti on_yedi on_sekiz on_dokuz", "yirmi otuz kırk/kirk elli altmış/altmis yetmis seksen doksan", "yuz iki_yuz uc_yuz dort_yuz bes_yuz altı_yuz/alti_yuz yedi_yuz sekiz_yuz dokuz_yuz", "bin", "", "t o"),
    "vi": ("mot/mốt hai ba bon/tu nam/lam/nham sau bay tam chin", "muoi muoi_mot muoi_hai muoi_ba muoi_bon muoi_lam/muoi_nam muoi_sau muoi_bay muoi_tam muoi_chin", "hai_muoi ba_muoi bon_muoi nam_muoi sau_muoi bay_muoi tam_muoi chin_muoi",
           "mot_tram hai_tram ba_tram bon_tram nam_tram sau_tram bay_tram tam_tram chin_tram", "nghin/ngan", "le|linh", "t o"),
    # Here every number up to a hundred is a word of its own: those that are asked for most.
    "gu": ("એક બે ત્રણ ચાર પાંચ છ સાત આઠ નવ", "દસ અગિયાર બાર તેર ચૌદ પંદર સોળ સત્તર અઢાર ઓગણીસ", "વીસ ત્રીસ ચાલીસ પચાસ સાઠ/સાઈઠ સિત્તેર એંસી/એંશી નેવું", "સો/એકસો/એક_સો બસો/બે_સો ત્રણસો/ત્રણ_સો ચારસો/ચાર_સો પાંચસો/પાંચ_સો છસો/છ_સો સાતસો/સાત_સો આઠસો/આઠ_સો નવસો/નવ_સો", "હજાર", "", ""),
    "ur": ("ایک دو تین چار پانچ چھ سات آٹھ نو", "دس گیارہ بارہ تیرہ چودہ پندرہ سولہ سترہ اٹھارہ انیس", "بیس تیس چالیس پچاس ساٹھ ستر اسّی نوے", "سو/ایک_سو دو_سو تین_سو چار_سو پانچ_سو چھ_سو سات_سو آٹھ_سو نو_سو", "ہزار", "", ""),
}
# "Một trăm hai" is 120, and "hai nghìn rưỡi" 2500: without "linh" or "lẻ" what follows is of the next kind.
SHORT = {"vi": "le|linh"}
SAID["sr"], SAID["pt-BR"] = SAID["hr"], SAID["pt"]
MORE = {"gu": {"પચીસ": 25, "પચ્ચીસ": 25, "પાંત્રીસ": 35, "પિસ્તાલીસ": 45, "પંચાવન": 55, "પાંસઠ": 65, "પંચોતેર": 75, "પંચાસી": 85, "પંચાણું": 95, "બાવીસ": 22, "ચોવીસ": 24, "અઠ્યાવીસ": 28, "બત્રીસ": 32, "છત્રીસ": 36},
        "ur": {"پچیس": 25, "پینتیس": 35, "پینتالیس": 45, "پچپن": 55, "پینسٹھ": 65, "پچھتر": 75, "پچاسی": 85, "پچانوے": 95, "بائیس": 22, "چوبیس": 24, "اٹھائیس": 28, "بتیس": 32, "چھتیس": 36},
        "fr": {f"soixante_{w}": 60 + n for n, w in enumerate("dix onze douze treize quatorze quinze seize dix_sept dix_huit dix_neuf".split(), 10)} | {"soixante_et_onze": 71} | {f"quatre_vingt_{w}": 80 + n for n, w in enumerate("dix onze douze treize quatorze quinze seize dix_sept dix_huit dix_neuf".split(), 10)},
        "vi": {f"{t}_{o}": 10 * a + b for a, t in enumerate("hai ba bon nam sau bay tam chin".split(), 2) for b, o in ((1, "mốt"), (5, "lam"), (5, "nham"))}}          # "hai lăm" is 25
# Tamil writes them together: இருபத்து + ஐந்து is இருபத்தைந்து, and மூன்று + ஆயிரம் is மூவாயிரம்.
MORE["ta"] = {ten + end: 10 * t + o for t, ten in enumerate("இருபத் முப்பத் நாற்பத் ஐம்பத் அறுபத் எழுபத் எண்பத் தொண்ணூற்".split(), 2) for o, ends in enumerate("தொன்று/றொன்று திரண்டு/றிரண்டு துமூன்று/றுமூன்று துநான்கு/றுநான்கு தைந்து/றைந்து தாறு/றாறு தேழு/றேழு தெட்டு/றெட்டு தொன்பது/றொன்பது".split(), 1) for end in ends.split("/")}
APART = {"ta": {fold(a): fold(b) for a, b in {"இரண்டாயிர": "இரண்டு ஆயிர", "ஈராயிர": "இரண்டு ஆயிர", "மூவாயிர": "மூன்று ஆயிர", "மூன்றாயிர": "மூன்று ஆயிர", "நாலாயிர": "நான்கு ஆயிர", "நான்காயிர": "நான்கு ஆயிர", "ஐயாயிர": "ஐந்து ஆயிர", "ஐந்தாயிர": "ஐந்து ஆயிர", "ஆறாயிர": "ஆறு ஆயிர", "ஏழாயிர": "ஏழு ஆயிர", "எட்டாயிர": "எட்டு ஆயிர",
                  "ஒன்பதாயிர": "ஒன்பது ஆயிர", "பத்தாயிர": "பத்து ஆயிர"}.items()}}
# "Per cent" is no hundred.
SHARE = {"fr": "pour", "es": "por", "it": "per", "pt": "por", "pt-BR": "por", "ro": "la", "bg": "на", "sl": "od", "hr": "od", "sr": "od", "sk": "od", "cs": "ze"}
HUNDREDS = {"hr": ("stotina",), "sr": ("stotina",), "cs": ("set",), "sk": ("sto",), "sl": ("sto",), "et": ("sada",), "ur": ("سو",), "gu": ("સો",), "fr": ("cent", "cents"), "nl": ("honderd",), "sv": ("hundra",), "no": ("hundre",), "da": ("hundrede", "hundred")}
LEAST = 13                # smaller ones stand for too much else
GAP = r"[\s-]*"
EDGE = r"[\w\u0900-\u0dff]"
HAN = {c: n for n, all_ in enumerate("〇零 一 二两 三 四 五 六 七 八 九".split()) for c in all_}
HAN_RUN = re.compile("(?<![\\d.])[" + "".join(HAN) + "十百千万]+")


def _any(words):
    return "|".join(re.escape(w).replace("_", GAP) for w in sorted(words, key=len, reverse=True))


class Tally:
    def __init__(self, lang):
        rows = [[fold(w).split("/") for w in all_.split()] for all_ in SAID[lang][:4]]
        self.ones = {w: n for n, all_ in enumerate(rows[0], 1) for w in all_}
        self.teens = {w: n for n, all_ in enumerate(rows[1], 10) for w in all_} | {fold(w): n for w, n in MORE.get(lang, {}).items()}
        self.tens = {w: 10 * n for n, all_ in enumerate(rows[2], 2) for w in all_}
        self.hundreds = {w: 100 * n for n, all_ in enumerate(rows[3], 1) for w in all_}
        if lang in HUNDREDS:                # "quinze cents", "femtonhundra"
            self.hundreds |= {f"{w}_{h}": 100 * n for w, n in {**self.teens, **(self._two(fold(SAID[lang][6])) if lang in ("cs", "sk", "nl", "sv", "no", "da") else {})}.items() if n > 10 and n % 10 for h in map(fold, HUNDREDS[lang])}
        self.bare = {w.replace("_", "") for w in rows[3][0]}
        self.thousand, and_, ways = fold(SAID[lang][4]).split("/"), fold(SAID[lang][5]), fold(SAID[lang][6])            # and_ may be several, "a|b"
        pairs = []
        for i, way in enumerate(w.split() for w in ways.split("|") if w):
            a, b = (("t", self.tens), ("o", self.ones)) if way[0] == "t" else (("o", self.ones), ("t", self.tens))
            pairs.append(rf"(?P<{a[0]}{i}X>{_any(a[1])}){GAP}{f'(?:{way[1]}{GAP})' + ('?' if way[0] == 't' else '') if len(way) == 3 else ''}(?P<{b[0]}{i}X>{_any(b[1])})")
        below = "|".join([*pairs, rf"(?P<eX>{_any({**self.teens, **self.tens, **self.ones})})"])
        part = rf"(?:(?P<hX>{_any(self.hundreds)})(?:{GAP}{f'(?:(?:{and_}){GAP})?' if and_ else ''}(?:{below}))?|{below.replace('X>', 'Y>')})"
        name = lambda mark: part.replace("X>", f"X{mark}>").replace("Y>", f"Y{mark}>")
        self.pattern = re.compile(rf"(?<!{EDGE})(?:(?:(?P<a>{name('a')}){GAP}(?:de{GAP})?)?(?P<k>{_any(self.thousand)})(?:{GAP}{f'(?:(?:{and_}){GAP})?' if and_ else ''}(?P<b>{name('b')}))?|(?P<c>{name('c')}))(?!{EDGE})")
        self.apart, self.short = APART.get(lang, {}), re.compile(rf"(?<!\w)(?:{fold(SHORT[lang])})(?!\w)") if lang in SHORT else None
        self.percent = re.compile(rf"(?<!\w){SHARE[lang]}\s+$") if lang in SHARE else None

    def _two(self, ways):
        """{"vijf_en_twintig": 25, ...}: before "honderd" they are 2500."""
        out = {}
        for first, *and_, _ in (way.split() for way in ways.split("|") if way):
            for t, a in self.tens.items():
                for o, b in self.ones.items():
                    out["_".join((t, *and_, o) if first == "t" else (o, *and_, t))] = a + b
        return out

    def _value(self, m, mark):
        """What a part below a thousand is worth."""
        plain = lambda all_, w: next(n for known, n in all_.items() if re.fullmatch(re.escape(known).replace("_", GAP), w))
        n = 0
        for group, word in m.groupdict().items():
            if word and group.endswith(mark) and len(group) > 1:
                last = self.short and group == "eX" + mark and m["hX" + mark] and word in self.ones and not self.short.search(m.string[m.end("hX" + mark):m.start(group)])
                n += (10 if last else 1) * plain({"h": self.hundreds, "t": self.tens, "o": self.ones}.get(group[0]) or {**self.ones, **self.teens, **self.tens}, word)
        return n

    def figures(self, text, unit):
        """The folded text with these numbers in figures. unit(text, at): is a measure named there? A hundred or a thousand alone is a number only before one: "što" is "what" in Croatian."""
        def number(m):
            before = text[:m.start()]
            if m["k"] and not m["a"] and re.search(r"\d\s*$", before):           # "15 mille cinq cents"
                return f"{m['k']} {self._value(m, 'b')}" if m["b"] else m[0]
            hundreds = self.short and m["b"] in self.ones and not self.short.search(m.string[m.end("k"):m.start("b")])
            n = (self._value(m, "a") or 1) * 1000 + self._value(m, "b") * (100 if hundreds else 1) if m["k"] else self._value(m, "c")
            alone = m["k"] and not m["a"] and not m["b"] or m["c"] and re.sub(r"[\s-]", "", m["c"]) in self.bare
            return m[0] if n < LEAST or alone and (self.percent and self.percent.search(before) or re.search(r"\d\s*$", before) or not unit(text, m.end())) else str(n)
        for together, apart in self.apart.items():
            text = text.replace(together, apart)
        return self.pattern.sub(number, text)


def han(text, lang, unit):
    """三百五十 is 350. 千粒重, the weight of a thousand grains, is a name, and 千万 is no number but "by all means"."""
    def number(m):
        run, n, one, many = m[0], 0, None, 0
        if len(run) == 1:                   # 百メートル
            return {"百": "100", "千": "1000"}.get(run, run) if unit(text, m.end()) else run
        if not set(run) & set(HAN) and run[0] not in "十百":
            return run
        for c in run:
            if c in HAN:
                if one:
                    return run              # two figures side by side: a year, or a list
                one = HAN[c]
            elif c == "万":
                many, n, one = (n + (one or 0)) * 10000, 0, None
            else:
                n, one = n + (1 if one is None else one) * {"十": 10, "百": 100, "千": 1000}[c], None
        last = {"百": 10, "千": 100, "万": 1000}.get(run[-2], 1) if one and lang == "zh-Hans" and len(run) > 2 else 1         # 三百五 is 350 there
        return str(many + n + (one or 0) * last) if many or n else run
    return HAN_RUN.sub(number, text)
