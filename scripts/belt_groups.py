"""Evidence-based belt, class-part, and belt-test labels from public metadata."""
import re
import unicodedata

DIGITS=str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')
BELTS={
    'yellow':('Yellow Belt',r'yellow|yelllow|peela|peeli|pila|pili|zard|پیلا|پیلی|زرد|ییلو'),
    'orange':('Orange Belt',r'orange|oranj|naarangi|narangi|naranji|اورنج|نارنجی'),
    'green':('Green Belt',r'green|sabz|hara|hari|سبز|ہرا|ہری'),
    'blue':('Blue Belt',r'blue|neela|neeli|nila|nili|نیلا|نیلی'),
    'brown':('Brown Belt',r'brown|bhoora|bhura|bhoori|بھورا|بھوری'),
    'black':('Black Belt',r'black|kala|kaala|kali|siyah|کالا|کالی|سیاہ'),
    'white':('White Belt',r'white|safed|سفید'),
    'red':('Red Belt',r'red|surkh|laal|لال|سرخ'),
    'purple':('Purple Belt',r'purple|jamni|jāmni|جامنی'),
}
BELT_WORD=re.compile(r'\bbelt(?:s)?\b|بیلٹ|بیلت|بلٹ',re.I)
TEST_WORD=re.compile(r'\b(?:test|testing|exam|examination|grading)\b|امتحان|ٹیسٹ',re.I)
NON_BELT_TEST=re.compile(r'\b(?:army|navy|police|rangers|recruitment)\b',re.I)
PART_RE=re.compile(r'\bpart\s*[(:#-]?\s*(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b|پارٹ\s*(\d+)|حصہ\s*(\d+)',re.I)
CLASS_RE=re.compile(r'\bclass\s*(?:no\.?|number)?\s*[:#-]?\s*(\d+)\b|کلاس\s*(\d+)',re.I)
WORDS={'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10}

def norm(text):
    text=unicodedata.normalize('NFKC',str(text or '')).casefold().translate(DIGITS)
    # Normalize common English, Urdu, and Roman Urdu belt spellings to one query vocabulary.
    aliases=[(r'\b(?:yelllow|peela|peeli|pila|pili|zard)\b|پیلا|پیلی|زرد|ییلو',' yellow '),
             (r'\b(?:oranj|naarangi|narangi|naranji)\b|اورنج|نارنجی',' orange '),
             (r'\b(?:sabz|hara|hari)\b|سبز|ہرا|ہری',' green '),
             (r'\b(?:neela|neeli|nila|nili)\b|نیلا|نیلی',' blue '),
             (r'\b(?:bhoora|bhura|bhoori)\b|بھورا|بھوری',' brown '),
             (r'\b(?:kala|kaala|kali|siyah)\b|کالا|کالی|سیاہ',' black '),
             (r'\b(?:safed)\b|سفید',' white '),
             (r'حصہ|پارٹ',' part '), (r'کلاس',' class '), (r'بیلٹ|بیلت|بلٹ',' belt ')]
    for pattern,replacement in aliases:text=re.sub(pattern,replacement,text,flags=re.I)
    for word,num in WORDS.items():text=re.sub(rf'\b{word}\b',str(num),text)
    return re.sub(r'[^\w]+',' ',text,flags=re.UNICODE).strip()

def detect_belt(title,playlist_names=()):
    text=str(title or '')
    if not BELT_WORD.search(text):return None
    for key,(label,pattern) in BELTS.items():
        if re.search(rf'(?<![a-z])(?:{pattern})(?![a-z])',text,re.I):return key
    return None

def parse_number(match):
    if not match:return None
    value=next((x for x in match.groups() if x),None)
    return WORDS.get(value.casefold(),int(value) if value and value.isdigit() else None)

def topic_key(title):
    text=norm(title)
    if re.search(r'\b(?:kick|kicking|kicks)\b',text):return 'kicking'
    if re.search(r'\b(?:knife|self defence|self defense|defence|defense)\b',text):return 'self-defence'
    if re.search(r'\b(?:punch|punching|punches)\b',text):return 'punching'
    if re.search(r'\b(?:block|blocking|stance)\b',text):return 'blocking-and-stance'
    return 'general-training'

def annotate(video):
    title=video.get('title',''); text=' '.join([title,*(video.get('playlistNames') or [])])
    belt=detect_belt(title,video.get('playlistNames',[]))
    has_belt_word=bool(BELT_WORD.search(text))
    has_test=bool(TEST_WORD.search(title))
    if has_test and NON_BELT_TEST.search(title) and not has_belt_word:
        test_status=None
    elif has_test and (belt or has_belt_word or any('karate' in x.casefold() for x in video.get('playlistNames',[]))):
        test_status='confirmed' if belt else 'review'
    elif has_test and not NON_BELT_TEST.search(title):
        test_status='review'
    else:test_status=None
    part=parse_number(PART_RE.search(title))
    class_match=CLASS_RE.search(title)
    class_number=parse_number(class_match)
    number_confidence='explicit-class-label' if class_number is not None else None
    if class_number is None and belt:
        tail=re.search(rf'(?i)(?:{BELTS[belt][1]})(?:\s+belt)?\s+(\d+)\b',title)
        if tail:class_number=int(tail.group(1));number_confidence='title-inferred'
    is_class=bool(belt and not test_status and (part is not None or class_number is not None or re.search(r'\b(?:training|tutorial|technique|kicks?|skills?)\b',title,re.I)))
    result={}
    if belt:
        result.update({'beltLevel':belt,'beltLabel':BELTS[belt][0],'beltEvidence':'explicit-title'})
    if test_status:
        result['beltTestStatus']=test_status
        result['beltTestEvidence']='belt-and-test-in-title' if belt else 'ambiguous-test-or-belt-reference'
        if test_status=='review':result['beltReviewReason']='Test wording is present, but the belt association is not explicit.'
    if is_class:
        topic=topic_key(title)
        result.update({'beltClass':True,'beltSeriesId':f'{belt}-{topic}','beltSeriesTitle':f'{BELTS[belt][0]} {topic.replace("-"," ").title()}','beltSeriesConfidence':'inferred-from-shared-belt-and-topic'})
        if part is not None:result.update({'partNumber':part,'partEvidence':'explicit-title'})
        if class_number is not None:result.update({'classNumber':class_number,'classNumberEvidence':number_confidence})
    return result

def apply_belt_labels(videos,overrides=None):
    overrides=overrides or {}
    managed=('beltLevel','beltLabel','beltEvidence','beltTestStatus','beltTestEvidence','beltReviewReason','beltClass','beltSeriesId','beltSeriesTitle','beltSeriesConfidence','partNumber','partEvidence','classNumber','classNumberEvidence','missingParts')
    for video in videos:
        for key in managed:video.pop(key,None)
        video.update(annotate(video))
        if video.get('id') in overrides:video.update(overrides[video['id']])
    grouped={}
    for video in videos:
        if video.get('beltClass') and video.get('partNumber') is not None:grouped.setdefault(video['beltSeriesId'],[]).append(video)
    stop={'how','to','learn','easily','easy','way','the','a','an','for','of','by','master','jabir','bangash','tutorial','properly','correct','your','you','can','do','before','body'}
    def stem(title,belt):
        text=norm(title)
        text=re.sub(r'\b(?:yellow|orange|green|blue|brown|black|white|red|purple|belt|part|class)\b',' ',text)
        text=re.sub(r'\b\d+\b',' ',text)
        words=[x for x in text.split() if x not in stop]
        return '-'.join(words[:4]) or 'topic'
    for series,items in list(grouped.items()):
        counts={n:sum(1 for v in items if v['partNumber']==n) for n in {v['partNumber'] for v in items}}
        if any(count>1 for count in counts.values()):
            for video in items:
                suffix=stem(video.get('title',''),video['beltLevel'])
                video['beltSeriesId']=f"{series}-{suffix}"
                video['beltSeriesTitle']=f"{video['beltLabel']} {suffix.replace('-', ' ').title()}"
    grouped={}
    for video in videos:
        if video.get('beltClass') and video.get('partNumber') is not None:grouped.setdefault(video['beltSeriesId'],[]).append(video)
    for series,items in grouped.items():
        parts={v['partNumber'] for v in items}
        for video in items:
            upper=max(parts,default=0)
            video['missingParts']=[n for n in range(1,upper+1) if n not in parts]
    return videos
