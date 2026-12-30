"""Rule-based warning signs with advice in Cebuano, Tagalog, and English.

Each rule is a list of regular expressions over the masked, lower-cased text.
The rules explain the result to the user; they do not decide the label alone.
"""
import re
from dataclasses import dataclass

SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "rb.gy", "s.id", "shorturl.at", "tiny.cc", "ow.ly", "goo.gl"}
OFFICIAL_DOMAINS = {
    "gcash.com", "paymaya.com", "maya.ph", "bdo.com.ph", "bpi.com.ph", "metrobank.com.ph", "landbank.com",
    "globe.com.ph", "smart.com.ph", "lazada.com.ph", "shopee.ph", "gov.ph", "sss.gov.ph", "philhealth.gov.ph",
    "dito.ph", "unionbankph.com", "securitybank.com", "pnb.com.ph", "lbcexpress.com", "jtexpress.ph",
}
RISKY_TLDS = (".xyz", ".top", ".info", ".site", ".online", ".link", ".vip", ".club", ".shop", ".cc", ".app")


@dataclass(frozen=True)
class Indicator:
    code: str
    name: dict  # language -> short name
    advice: dict  # language -> advice
    patterns: tuple = ()


INDICATORS = [
    Indicator(
        "OTP_REQUEST",
        {"ceb": "Nangayo og OTP o PIN", "tl": "Humihingi ng OTP o PIN", "en": "Asks for an OTP or PIN"},
        {"ceb": "Ayaw gyud ihatag ang imong OTP o PIN bisan kinsa. Ang bangko ug e-wallet dili mangayo niini.",
         "tl": "Huwag kailanman ibigay ang iyong OTP o PIN. Hindi ito hinihingi ng bangko o e-wallet.",
         "en": "Never share your OTP or PIN. Banks and e-wallets never ask for it."},
        (r"\botp\b", r"\bpin\b", r"one[- ]time", r"verification code", r"\bcode\b.*\b(send|ipadala|isend|i-send|ihatag|ibigay|reply)",
         r"(send|ipadala|isend|i-send|ihatag|ibigay|reply).*\bcode\b"),
    ),
    Indicator(
        "PRIZE",
        {"ceb": "Nag-ingon nga nakadaog ka", "tl": "Sinasabing nanalo ka", "en": "Claims you won a prize"},
        {"ceb": "Kung wala ka mosalmot sa promo, dili ka makadaog. Ayaw pagbayad aron makuha ang premyo.",
         "tl": "Kung hindi ka sumali sa promo, hindi ka mananalo. Huwag magbayad para makuha ang premyo.",
         "en": "If you did not join a promo, you cannot win it. Never pay to claim a prize."},
        (r"congrat", r"\bwinner\b", r"\bwon\b", r"\bprize\b", r"premyo", r"nanalo", r"nakadaog", r"\bdaog\b", r"raffle",
         r"\bclaim\b", r"i-claim", r"\breward", r"\bgantimpala", r"\bbonus\b"),
    ),
    Indicator(
        "URGENCY",
        {"ceb": "Nagpadali o naghulga", "tl": "Nagmamadali o nananakot", "en": "Creates urgency or threatens"},
        {"ceb": "Ang mga scammer mopadali nimo aron dili ka makahunahuna. Hunong una ug pangutana sa uban.",
         "tl": "Minamadali ka ng scammer para hindi ka makapag-isip. Huminto muna at magtanong.",
         "en": "Scammers rush you so you do not stop to think. Pause and ask someone you trust."},
        (r"\burgent", r"\bagad\b", r"karon dayon", r"dali na", r"\bdalia\b", r"ngayon din", r"within \d+ ?(hours|hrs|minutes|mins)",
         r"\btoday only\b", r"last chance", r"expire", r"ma-?expire", r"mapaso", r"final notice", r"\bkaso\b", r"\bpulis\b", r"\barrest"),
    ),
    Indicator(
        "ACCOUNT_THREAT",
        {"ceb": "Nag-ingon nga ma-block ang account", "tl": "Sinasabing iba-block ang account", "en": "Says your account will be blocked"},
        {"ceb": "Susiha ang imong account gamit lang ang opisyal nga app o hotline, dili ang link sa mensahe.",
         "tl": "Tingnan ang account gamit lamang ang opisyal na app o hotline, hindi ang link sa mensahe.",
         "en": "Check your account only through the official app or hotline, not the link in the message."},
        (r"block", r"suspend", r"deactivat", r"locked", r"na-?lock", r"\bfrozen\b", r"verify your account", r"update your (account|info|details)",
         r"i-?verify", r"i-?update", r"kyc"),
    ),
    Indicator(
        "MONEY_REQUEST",
        {"ceb": "Nangayo og kwarta o load", "tl": "Humihingi ng pera o load", "en": "Asks for money or load"},
        {"ceb": "Tawagi una ang tawo sa iyang daan nga numero sa dili pa magpadala og kwarta.",
         "tl": "Tawagan muna ang tao sa dati niyang numero bago magpadala ng pera.",
         "en": "Call the person on their known number before sending any money."},
        (r"padala", r"padalh?i", r"\b(og|ng|of) load\b", r"send money", r"\bsend\b.*\b(gcash|maya|load)\b", r"pa-?load", r"\bpautang\b", r"\butang\b", r"processing fee",
         r"\bfee\b", r"\bbayad\b", r"\bbayran\b", r"magbayad", r"\bdeposit", r"\btransfer\b", r"ihulog", r"\bcash ?in\b"),
    ),
    Indicator(
        "JOB_EASY_MONEY",
        {"ceb": "Trabaho o kita nga sayon kaayo", "tl": "Trabaho o kita na sobrang dali", "en": "Job or income that sounds too easy"},
        {"ceb": "Ang lehitimong trabaho dili mangayo og bayad ug dili mosaad og dako nga kita sa gamay nga trabaho.",
         "tl": "Ang lehitimong trabaho ay hindi humihingi ng bayad at hindi nangangako ng malaking kita sa kaunting trabaho.",
         "en": "Real jobs do not charge you and do not promise big pay for little work."},
        (r"part[- ]?time", r"work from home", r"\bhiring\b", r"\bsweldo\b", r"\bsahod\b", r"\bsalary\b", r"commission", r"\bkita\b.*(araw|adlaw|day)",
         r"per day", r"\bp?\d{3,5} ?(/|per|kada|isang) ?(day|adlaw|araw)", r"\binvest", r"\bdoble\b", r"double your", r"crypto"),
    ),
    Indicator(
        "PERSONAL_INFO",
        {"ceb": "Nangayo og personal nga detalye", "tl": "Humihingi ng personal na detalye", "en": "Asks for personal details"},
        {"ceb": "Ayaw ihatag ang imong pangalan, birthday, ID, o card number sa wala nimo kaila.",
         "tl": "Huwag ibigay ang pangalan, birthday, ID, o card number sa hindi mo kilala.",
         "en": "Do not give your name, birthday, ID, or card number to someone you do not know."},
        (r"full name", r"birth ?date", r"birthday", r"\bid\b", r"card number", r"\bcvv\b", r"password", r"account number", r"mother'?s maiden",
         r"ipadala ang (imong|iyong)", r"reply with your"),
    ),
]


def _link_indicator(urls: list[str]) -> list[str]:
    reasons = []
    for host in urls:
        h = host.lower()
        if h in SHORTENERS:
            reasons.append("shortened")
        elif h.endswith(RISKY_TLDS):
            reasons.append("risky_tld")
        elif not any(h == d or h.endswith("." + d) for d in OFFICIAL_DOMAINS):
            # Look-alike: official brand name inside an unofficial domain.
            if re.search(r"gcash|maya|bdo|bpi|globe|smart|lazada|shopee|sss|philhealth|lbc|jnt|jt", h):
                reasons.append("lookalike")
            else:
                reasons.append("unknown")
    return reasons


LINK_INDICATOR = Indicator(
    "SUSPICIOUS_LINK",
    {"ceb": "Kadudahang link", "tl": "Kahina-hinalang link", "en": "Suspicious link"},
    {"ceb": "Ayaw i-click ang link. Adto direkta sa opisyal nga website o app.",
     "tl": "Huwag i-click ang link. Pumunta nang direkta sa opisyal na website o app.",
     "en": "Do not click the link. Go directly to the official website or app."},
)


def find_indicators(masked_text: str) -> list[Indicator]:
    low = masked_text.lower()
    found = []
    hosts = re.findall(r"<url:([^>]+)>", low)
    if hosts and _link_indicator(hosts):
        found.append(LINK_INDICATOR)
    for ind in INDICATORS:
        if any(re.search(p, low) for p in ind.patterns):
            found.append(ind)
    return found


# Small keyword lists to guess the message language when the user does not choose one.
CEB_WORDS = {"nimo", "imong", "ikaw", "dili", "naa", "unsa", "kaayo", "gyud", "karon", "ug", "nga", "sa", "ni", "mo", "kini", "kana", "dayon", "palihug", "salamat", "nakadaog", "adlaw", "ato", "atong", "inyo", "lang", "pud", "sab", "wala", "bitaw", "kaon", "asa"}
TL_WORDS = {"mo", "iyong", "ikaw", "hindi", "may", "ano", "talaga", "ngayon", "at", "ng", "sa", "po", "ito", "iyan", "agad", "pakiusap", "salamat", "nanalo", "araw", "natin", "ninyo", "lang", "rin", "din", "wala", "kayo", "kumain", "saan", "naman", "yung", "mga"}
EN_WORDS = {"you", "your", "the", "is", "are", "to", "and", "please", "thank", "won", "click", "account", "now", "today", "here", "will", "has", "have", "this", "we"}


def guess_language(text: str) -> str:
    words = re.findall(r"[a-z']+", text.lower())
    scores = {
        "ceb": sum(w in CEB_WORDS - TL_WORDS for w in words),
        "tl": sum(w in TL_WORDS - CEB_WORDS for w in words),
        "en": sum(w in EN_WORDS for w in words) * 0.6,
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "ceb"
