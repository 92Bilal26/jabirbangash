import {transcriptMatches} from './transcripts.js';

const digitMap=new Map([...['۰','۱','۲','۳','۴','۵','۶','۷','۸','۹','٠','١','٢','٣','٤','٥','٦','٧','٨','٩'].map((x,i)=>[x,String(i%10)])]);

export function normalizeSearch(value=''){
  let text=String(value).normalize('NFKC').toLocaleLowerCase().replace(/[۰-۹٠-٩]/gu,char=>digitMap.get(char)||char);
  const aliases=[
    [/(?:ییلو|پیلا|پیلی|پیلا|زرد|yelllow|peela|peeli|pila|pili|zard)/gu,' yellow '],
    [/(?:اورنج|نارنجی|oranj|naarangi|narangi|naranji)/gu,' orange '],
    [/(?:سبز|ہرا|ہری|sabz|hara|hari)/gu,' green '],
    [/(?:نیلا|نیلی|neela|neeli|nila|nili)/gu,' blue '],
    [/(?:بھورا|بھوری|bhoora|bhura|bhoori)/gu,' brown '],
    [/(?:کالا|کالی|سیاہ|kala|kaala|kali|siyah)/gu,' black '],
    [/(?:سفید|safed)/gu,' white '],
    [/حصہ|پارٹ/gu,' part '], [/کلاس/gu,' class '], [/بیلٹ|بیلت|بلٹ/gu,' belt '],
  ];
  for(const [pattern,replacement] of aliases)text=text.replace(pattern,replacement);
  const nums={one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10};
  for(const [word,num] of Object.entries(nums))text=text.replace(new RegExp(`\\b${word}\\b`,'g'),String(num));
  return text.replace(/[^\p{L}\p{N}]+/gu,' ').trim().replace(/\s+/g,' ');
}

function videoCorpus(video){
  const derived=[video.beltLevel,video.beltLabel,video.beltLevel&&`belt ${video.beltLevel}`,video.partNumber&&`part ${video.partNumber}`,video.classNumber&&`class ${video.classNumber}`,video.beltTestStatus&&'belt test'];
  return normalizeSearch([video.title,video.description,...(video.categories||[]),...(video.playlistNames||[]),...(video.keywords||[]),...derived].filter(Boolean).join(' '));
}

function queryScore(video,query,titleText,transcriptHit){
  let score=0;
  if(titleText===query)score+=160;
  else if(query.split(' ').every(word=>titleText.includes(word)))score+=100;
  if(video.beltLevel&&query.includes(normalizeSearch(video.beltLevel)))score+=55;
  const part=query.match(/\bpart\s+(\d+)\b/),klass=query.match(/\bclass\s+(\d+)\b/);
  if(part&&Number(video.partNumber)===Number(part[1]))score+=55;
  if(klass&&Number(video.classNumber)===Number(klass[1]))score+=50;
  if(video.beltTestStatus==='confirmed'&&query.includes('belt test'))score+=45;
  if(titleText&&query.split(' ').some(word=>titleText.includes(word)))score+=20;
  if(transcriptHit)score+=5;
  return score;
}

export function searchVideos(videos,{query='',category='',playlist='',type='',watched='',sort='newest',state={},transcripts={}}={}){
  const q=normalizeSearch(query),tokens=q.split(' ').filter(Boolean);
  const result=[];
  for(const video of videos){
    const cats=video.categories||[];
    if(category&&!cats.includes(category))continue;
    if(playlist&&!(video.playlistIds||[]).includes(playlist))continue;
    if(type==='shorts'&&!video.isShort)continue;
    if(type==='full'&&video.isShort)continue;
    if(watched==='watched'&&!state.history?.includes(video.id))continue;
    if(watched==='unwatched'&&state.history?.includes(video.id))continue;
    const corpus=videoCorpus(video),titleText=normalizeSearch(video.title||'');
    const hit=transcriptMatches(transcripts,video.id,query)[0]||null;
    const metadataHit=!q||corpus.includes(q)||tokens.every(token=>corpus.includes(token));
    if(!metadataHit&&!hit)continue;
    const score=q?queryScore(video,q,titleText,hit):0;
    result.push({...video,_searchScore:score,_transcriptHit:hit});
  }
  result.sort((a,b)=>q?(b._searchScore-a._searchScore||String(b.publishedAt).localeCompare(String(a.publishedAt))):(sort==='oldest'?String(a.publishedAt).localeCompare(String(b.publishedAt)):String(b.publishedAt).localeCompare(String(a.publishedAt))));
  return result;
}
