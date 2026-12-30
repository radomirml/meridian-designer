// Shared by the SVG designer and the canvas preview. No device or network access.
const Dial=(()=>{
'use strict';
const labels={
 lightPhase:'Current light phase',nextLight:'Next light phase',lightRemaining:'Time left in phase',
 goldenWindow:'Golden hour window',sunElevation:'Sun elevation',sunAzimuth:'Sun azimuth',
 untilSunset:'Time to sunset',photoLight:'Current or next photo light',photoCountdown:'Photo countdown'
};
const bars={batteryBar:'Battery bar',stepsBar:'Step goal bar',dayBar:'Day progress bar'};
const pad=n=>String(n).padStart(2,'0');
const hm=n=>n==null?'--:--':pad(Math.floor(n/60))+':'+pad(n%60);
const duration=n=>n<60?n+' min':Math.floor(n/60)+'h '+pad(n%60)+'m';
const names=['Night','Astro twilight','Nautical','Blue hour','Golden hour','Golden hour','Daylight'];
const limits=[-18,-12,-6,-4,-.833,6];
const {sin,cos,asin,atan2,tan,PI,round,floor}=Math, rad=PI/180;
const gold=b=>b===4||b===5;
const photo=b=>b===3||gold(b);
const locations={
 London:[51.5074,-.1278,'Europe/London'],Paris:[48.8566,2.3522,'Europe/Paris'],
 Prague:[50.0755,14.4378,'Europe/Prague'],'New York':[40.7128,-74.006,'America/New_York'],
 Sydney:[-33.8688,151.2093,'Australia/Sydney'],'Tromsø':[69.6492,18.9553,'Europe/Oslo']
};
function settings(p,schema){
 const defaults=spec=>Array.isArray(spec)?(typeof spec[0]==='string'?spec[0]:spec[2]):spec;
 const result={};
 for(const [key,group] of Object.entries(schema)){
   const input=p[key]??{};
   if(Object.hasOwn(p,key)&&(!p[key]||typeof input!=='object'||Array.isArray(input)||
       Object.keys(input).some(k=>!Object.hasOwn(group,k))))throw Error('Invalid '+key+' settings');
   result[key]={};
   for(const [prop,spec] of Object.entries(group)){
     const supplied=Object.hasOwn(input,prop),value=supplied?input[prop]:defaults(spec);
     const valid=Array.isArray(spec)?(typeof spec[0]==='string'?spec.includes(value):
       Number.isInteger(value)&&value>=spec[0]&&value<=spec[1]):
       (!supplied&&spec===null)||(typeof value==='string'&&/^#[a-f0-9]{6}$/i.test(value));
     if(!valid)throw Error('Invalid '+key+'.'+prop);
     result[key][prop]=value;
   }
 }
 const {clock,sunRing}=result;
 result.digital=clock.mode==='digital';
 result.ring=sunRing.mode!=='off';
 result.markers=clock.markers==='auto'?(result.ring?'24h':result.digital?'hidden':'classic'):clock.markers;
 return result;
}
function encode(p,schema){
 const row=[p.layout,p.wind||'m/s',p.minutes??true];
 const opts=settings(p,schema);
 if(Object.keys(schema).some(k=>p[k])){
   row.push(Object.entries(schema).map(([k,group])=>!p[k]?null:Object.entries(group).map(([prop,spec])=>{
     const value=opts[k][prop];
     if(Array.isArray(spec))return typeof spec[0]==='string'?spec.indexOf(value):value;
     return value==null?null:parseInt(value.slice(1),16);
   })));
 }
 return row;
}
// https://aa.usno.navy.mil/faq/sun_approx. Time is UTC minutes since 1970.
// Use the actual solar elevation for each minute in the web preview. The
// watch solves just the threshold crossings to stay within its power budget.
function position(t,lat,lon){
 const D=(t-15778800)/1440,g=(357.529+.98560028*D)*rad,q=280.459+.98564736*D;
 const e=(23.439-.00000036*D)*rad,L=(q+1.915*sin(g)+.020*sin(2*g))*rad;
 const dec=asin(sin(e)*sin(L)),ra=atan2(cos(e)*sin(L),cos(L));
 const a=(t%1440/4-180+lon+q)*rad-ra,phi=lat*rad;
 const alt=asin(Math.max(-1,Math.min(1,sin(phi)*sin(dec)+cos(phi)*cos(dec)*cos(a))))/rad;
 const az=(round(atan2(sin(a),cos(a)*sin(phi)-tan(dec)*cos(phi))/rad)+540)%360;
 return {alt,az};
}
function utcOffset(zone){
 if(typeof zone==='number')return ()=>zone;
 const format=new Intl.DateTimeFormat('en-GB',{timeZone:zone,timeZoneName:'longOffset'});
 const cache=new Map();
 return t=>{
   const hour=floor(t/60);
   if(!cache.has(hour)){
     const value=format.formatToParts(new Date(hour*3600000)).find(o=>o.type==='timeZoneName').value;
     const m=/([+-])(\d\d):(\d\d)/.exec(value);
     cache.set(hour,m?(+m[2]*60+ +m[3])*(m[1]==='-'?-1:1):0);
   }
   return cache.get(hour);
 };
}
let lastKey,lastDay;
function solarDay(date,location){
 if(!location)return null;
 const [lat,lon,zone]=location, base=Date.parse(date+'T00:00Z')/60000;
 if(!Number.isFinite(base)||!Number.isFinite(lat)||!Number.isFinite(lon)||Math.abs(lat)>90||
    Math.abs(lon)>180||!(typeof zone==='string'||Number.isInteger(zone)&&Math.abs(zone)<=840))return null;
 const key=[base,lat,lon,zone].join('/');
 if(lastKey===key)return lastDay;
 const offset=utcOffset(zone);
 const events=[],times=[],wall=t=>t+offset(t)-base;
 let initial,prev,start=base-offset(base);
 for(let t=start-1440;t<=start+2980;t++){
   const m=wall(t),{alt}=position(t+.5,lat,lon);
   let level=0;
   while(level<6&&alt>=limits[level])level++;
   if(m>=0&&m<1440){
     if(initial==null)initial=level;
     times[m]??=t;
   }
   if(prev!=null&&level!==prev){
     const horizon=level===5&&prev===4?1:level===4&&prev===5?-1:0;
     events.push({t,level,horizon,m:(m%1440+1440)%1440,today:m>=0&&m<1440});
   }
   prev=level;
 }
 const arcs=events.filter(e=>e.today);
 const rise=arcs.find(e=>e.horizon===1)?.m, set=arcs.find(e=>e.horizon===-1)?.m;
 lastKey=key;
 return lastDay={arcs,events,initial,rise,set,times,lat,lon,wall};
}
// Preview the next local hour, including clock changes and midnight.
function hourlySample(day,minute,condition,widthOf){
 const remaining=60-minute%60;
 const t=day?.times[minute];
 const next=t==null?minute+remaining:day.wall(t+remaining);
 const missing=condition===8;
 const time=missing?'--:--':hm(next%1440),temperature=missing?'--':'16°';
 const left=widthOf(time),right=widthOf(temperature);
 // A 28px icon with a six-pixel gap on each side.
 return {time,condition,temperature,width:left+40+right,
   timeX:-(40+right)/2,iconX:(left-right)/2,tempX:(40+left)/2};
}
function readings(day,minute){
 const values=Object.fromEntries(Object.keys(labels).map(k=>[k,'--']));
 Object.assign(values,{sunrise:'--:--',sunset:'--:--',nextSun:'--:--',icon:null});
 if(!day)return {...values,photoLight:'NO LOCATION',lightPhase:'No location'};
 if(day.times[minute]==null)return values;
 const {times,events,initial,lat,lon}=day;
 const t=times[minute],{alt,az}=position(t,lat,lon);
 let current=initial,begin,end;
 for(const e of events){
   if(e.t<=t){current=e.level;if(!gold(current))begin=null}
   if(gold(e.level)&&begin==null)begin=e.m;
   if(e.t>t&&!gold(e.level)&&begin!=null&&end==null)end=e.m;
 }
 const future=events.filter(e=>e.t>t);
 const next=future.find(e=>!e.horizon),sun=future.find(e=>e.horizon),set=future.find(e=>e.horizon===-1);
 const light=future.find(e=>!e.horizon&&photo(e.level));
 const active=photo(current),photoBand=active?current:light?.level;
 const remaining=next?duration(next.t-t)+' left':'--';
 return {...values,sunrise:hm(day.rise),sunset:hm(day.set),nextSun:hm(sun?.m),icon:sun?(sun.horizon>0?'U':'D'):null,
   lightPhase:names[current],lightRemaining:remaining,nextLight:next?names[next.level]+' in '+duration(next.t-t):'--',
   goldenWindow:begin==null||end==null?'--':hm(begin)+'-'+hm(end),
   sunElevation:alt.toFixed(1)+'°',sunAzimuth:az+'° '+['N','NE','E','SE','S','SW','W','NW'][floor((az+22.5)/45)%8],
   untilSunset:set?duration(set.t-t):'--',photoBand,photoLight:names[photoBand]?.toUpperCase()||'--',
   photoCountdown:active?remaining:light?'In '+duration(light.t-t):'--'};
}
function shortcuts(day){
 const result=[];
 if(day)for(const e of day.arcs){
   const label=e.horizon===1?'Sunrise':e.horizon===-1?'Sunset':e.level===3?'Blue hour':gold(e.level)?'Golden hour':null;
   if(label)result.push([e.m,label]);
 }
 return result;
}
function ringColor(opts,b){
 const map=opts.mode==='astronomical'?['night','astro','nautical','civil','civil','day','day']:
    opts.mode==='photography'?['night','astro','nautical','blue','gold','gold','day']:null;
 return opts[map?map[b]:b>=5?'day':'night'];
}
function photoColor(opts,values,ink,light){
 if(values.photoBand==null)return ink;
 if(opts.ring)return values.photoBand===3?opts.sunRing.blue:opts.sunRing.gold;
 return values.photoBand===3?(light?'#116698':'#46b7ff'):(light?'#a54200':'#ff9d37');
}
// All dimensions are native watch pixels, with the origin at the dial center.
function inset(opts,r){
 return opts.ring?1-opts.sunRing.radius/100+(floor(opts.sunRing.width/2)+6)/r:0;
}
function rim(pen,opts,r,day,minute,ink,muted,paper){
 const o=opts.sunRing,radius=o.radius*r/100;
 if(opts.ring){
   pen.arc(radius,0,1440,o.width,day?ringColor(o,day.initial):muted);
   if(day){
     day.arcs.forEach((e,i)=>{
       const a=round(e.m/4)*4,b=round((day.arcs[i+1]?.m??1440)/4)*4;
       if(b>a)pen.arc(radius,a,b,o.width,ringColor(o,e.level));
     });
     for(const [i,t] of [day.rise,day.set,minute].entries()){
       if(t==null||(i===2&&o.indicator==='off'))continue;
       const a=(t-720)*PI/720,x=sin(a),y=-cos(a),half=floor(o.width/2);
       const color=i===2?o.pointer||ink:ink;
       for(let k=0;k<2;k++){
         if(i===2&&o.indicator==='dot')pen.dot(x*radius,y*radius,half+3-k*2,k?color:paper);
         else{
           const h=half+(i===2?5:2);
           pen.line(x*(radius-h),y*(radius-h),x*(radius+h),y*(radius+h),(i===2?7:5)-3*k,k?color:paper);
         }
       }
     }
   }
 }
 // Return the same positions to the Designer for field overlap checks.
 const marks=[];
 if(opts.markers==='24h'||opts.markers==='24hLabels'){
   const d=(.91-inset(opts,r))*r;
   for(let h=0;h<24;h++){
     const label=h%3===0;
     if(!label&&opts.markers==='24hLabels')continue;
     const a=(h-12)*PI/12,dx=sin(a),dy=-cos(a),x=d*dx,y=d*dy;
     const half=.02*r;
     if(label)pen.text(x,y,pad(h),22,h%6?muted:ink);
     else pen.line(x-half*dx,y-half*dy,x+half*dx,y+half*dy,2,muted);
     marks.push({x,y,label,halfWidth:label?11:1+half*Math.abs(dx),halfHeight:label?11:1+half*Math.abs(dy)});
   }
 }
 return marks;
}
function clockBox(c){
 const stack=c.arrangement==='stacked',full=c.seconds==='full',small=c.seconds==='small';
 let size=['small','medium','large','xl'].indexOf(c.size);
 if(!stack&&full&&size===3)size=2;
 const w=[30,40,52,60][size],h=[40,54,70,82][size],gap=floor(w*.38);
 const font='Clock'+c.font[0].toUpperCase()+c.font.slice(1)+size;
 return {stack,full,small,w,h,gap,font,width:stack?2*w:4*w+gap+(full?2*w+gap:small?38:0),
   height:stack?2*h+8+(full?h+8:small?34:0):h};
}
function clock(pen,c,x,y,minute,seconds,is24,ink){
 const {stack,full,small,w,h,gap,font,width,height}=clockBox(c);
 const hr=floor(minute/60),hour=c.format==='12h'||c.format==='watch'&&!is24?hr%12||12:hr;
 const sep=c.separatorColor||ink;
 let px=stack?x:x-width/2+w,py=stack?y-height/2+h/2:y;
 function pair(value,color){
   pen.glyph(font,w,h,pad(value),px,py,color);
 }
 function advance(){
   if(stack)py+=h+8;
   else{
     for(const sign of [-1,1])pen.dot(px+w+gap/2,y+sign*h*.22,gap*.24,sep);
     px+=2*w+gap;
   }
 }
 pair(hour,c.hourColor||ink);advance();pair(minute%60,c.minuteColor||ink);
 if(full){advance();pair(seconds,sep)}
 else if(small)pen.text(stack?x:px+w+19,py+h/2+(stack?17:-13),pad(seconds),22,sep);
}
const barWidth=(r,size)=>r*(.6+.3*(size-1));
function bar(pen,opts,x,y,r,size,ratio,accent,light){
 const {segments,thickness,color,track}=opts.bars;
 const width=barWidth(r,size),gap=segments===1?0:3,step=(width+gap)/segments;
 for(let i=0;i<segments;i++){
   const px=round(x-width/2+i*step),w=round(x-width/2+(i+1)*step)-px-gap;
   pen.rect(px,y-thickness/2,w,thickness,track||(light?'#c5c1b9':'#383c46'));
   if(ratio*segments>i)pen.rect(px,y-thickness/2,round(w*Math.min(1,ratio*segments-i)),thickness,color||accent);
 }
}
// Keep the watch and both previews legible on dark line art.
function dialInk(color,darkArt){
 if(!darkArt||!color)return color;
 const rgb=parseInt(color.slice(1),16);
 return (rgb>>16)*299+((rgb>>8)&255)*587+(rgb&255)*114<100000?null:color;
}
return {dialInk,labels,bars,locations,settings,encode,solarDay,position,readings,hourlySample,shortcuts,hm,inset,rim,photoColor,clockBox,clock,barWidth,bar};
})();
