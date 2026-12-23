// CoreFM hardware faceplate. Preview values are illustrative only.
'use strict'
const fs = require('node:fs')
const {Sprite,clamp,tint,mix}=require('./raster')
const dir=__dirname+'/state/assets/'
fs.mkdirSync(dir,{recursive:true})
const pages=[
  ['FM CORE','OPERATORS','ALGO|C RATIO|A RATIO|B1 RATIO|B2 RATIO|HARM|DETUNE|FDBK','3|1.00|2.00|3.00|0.50|62 %|+7 ct|38 %'],
  ['FM ENV','FM ENVELOPE','MIX X/Y|A LEV|A ATK|A DEC|B LEV|B ATK|B DEC|A END','50 %|85 %|10 ms|320 ms|60 %|2 ms|1.2 s|15 %'],
  ['FM ADV+','FM DETAIL','PHSR|MOD KTRK|VEL->FM|XY SPRD|SUB LEV|DRIFT|MOD MODE|GLIDE','45 %|50 %|80 %|24 %|-12 dB|4 %|Ratio|60 ms'],
  ['FILTER','FILTER','FLT TYPE|FREQ|RESO|FLT ENV|FLT ATK|FLT DEC|FLT SUS|FLT REL','LP24|2.48 kHz|28 %|+54 %|8 ms|340 ms|75 %|1.20 s'],
  ['AMP/VOX','AMPLIFIER','AMP ATK|AMP DEC|AMP SUS|AMP REL|DRIVE|POLY/UNI|UNI DET|VOLUME','4 ms|450 ms|90 %|0.6 s|28 %|POLY|12 ct|-6.0 dB'],
  ['LFO','DUAL LFO','LFO1 SPD|LFO1 WAV|LFO1 DST|LFO1 DEP|LFO2 SPD|LFO2 WAV|LFO2 DST|LFO2 DEP','0.50 Hz|Sine|Pitch|14 %|3.25 Hz|Triangle|Cutoff|36 %'],
  ['MOD+','MODULATION','BASE|WIDTH|FLT KTRK|B END|LFO1 MOD|LFO1 FAD|LFO2 MOD|LFO2 FAD','120 Hz|75 %|50 %|20 %|Sync|0.2 s|Free|0.8 s']
]
const ink=[24,30,34],paper=[227,227,213],ice=[134,255,225],orange=[255,100,38],white=[251,248,232]
const pi=Math.PI, sin=Math.sin,cos=Math.cos,abs=Math.abs
const dw=108,dh=102,sy=87,vy=198,ny=65
function face(y){return tint(paper,3-18*(y-58)/179)}

// The static skirt and fluting are identical across frames. Draw them once.
function dial(){
  const base=new Sprite(dw,dh)
  for(let j=0;j<dh;j++) for(let i=0;i<dw;i++){
    const x=i-53.5,y=j-50.5,r=Math.hypot(x,y),a=Math.atan2(x,-y)
    const light=cos(a+0.55), groove=cos(a*68)
    let color=tint(face(j+sy),-89*clamp((43-Math.hypot(x-1,y-5))/11))
    const layer=(rad,c)=>{if(r<rad+.5)color=mix(color,c,rad+.5-r)}
    layer(35,tint([105,103,92],-34*light))
    layer(34, [10,12,13])
    layer(32.4,tint([42,46,48],18*light+18*groove))
    layer(29,tint([64,68,70],32*light))
    layer(27.5,[15,18,19])
    layer(26,tint([78,82,84],40*light))
    layer(25,tint([47,51,54],-y*.64-x*.28+sin(r*5)*1.6))
    if(r>37&&r<43&&abs(a)<2.37)
      color=mix(color,[128,130,120],clamp(2.5-abs(r-40))*clamp(40*(2.37-abs(a))))
    base.pixel(i,j,color)
  }
  for(let t=-12;t<=12;t++){
    const a=pi*t/16,b=t%3===0?49:46
    base.line(53.5+44*sin(a),50.5-44*cos(a),53.5+b*sin(a),50.5-b*cos(a),b===49?1.8:1,ink)
  }
  const sheet=new Sprite(dw,64*dh)
  for(let n=0;n<64;n++){
    const offset=n*dh,angle=(n/63-.5)*1.5*pi
    sheet.stamp(base,0,offset)
    for(let j=7;j<88;j++) for(let i=10;i<98;i++){
      const x=i-53.5,y=j-50.5,a=Math.atan2(x,-y),r=Math.hypot(x,y)
      if(n&&r>37&&r<43)sheet.pixel(i,j+offset,[248,81,12],clamp(2.65-abs(r-40))*clamp(40*(a+2.37))*clamp(40*(angle-a)+.5))
    }
    const ray=(r,s,w,c)=>sheet.line(53.5+r*sin(angle),offset+50.5-r*cos(angle),
      53.5+s*sin(angle),offset+50.5-s*cos(angle),w,c)
    ray(11,28,5.2,[19,22,22])
    ray(11,28,3.3,white)
    ray(25,31,3.3,orange)
  }
  return sheet
}

// Geometric lettering, drawn on a sheared grid.
function logo(s){
  const paths={
    C:[[24,3],[6,3],[3,6],[3,22],[6,25],[24,25]],
    O:[[6,3],[22,3],[25,6],[25,22],[22,25],[6,25],[3,22],[3,6],[6,3]],
    R:[[3,25],[3,3],[22,3],[25,6],[25,12],[22,15],[4,15],null,[15,15],[25,25]],
    E:[[25,3],[3,3],[3,25],[25,25],null,[4,14],[21,14]],
    F:[[25,3],[3,3],[3,25],null,[4,14],[21,14]],
    M:[[3,25],[3,3],[6,3],[16,18],[26,3],[29,3],[29,25]]
  }
  for(let k=0;k<4;k++) for(let y=0;y<28;y++){
    const x=17+k*10+Math.floor((27-y)*.34)
    s.box(x,15+y,6,1,orange)
  }
  let x=74
  for(const ch of 'COREFM'){
    const path=paths[ch]
    for(let i=1;i<path.length;i++){
      if(!path[i]||!path[i-1])continue
      const pt=([a,b])=>[x+a+(25-b)*.17,15+b]
      s.line(...pt(path[i-1]),...pt(path[i]),6.6,ch==='F'||ch==='M'?orange:white)
    }
    x+=ch==='E'?40:33
  }
  s.box(303,13,1,32,[85,91,92])
  s.text(326,12,'4 OPERATOR',white)
  s.text(326,31,'12 VOICE',[169,179,174])
  for(let k=0;k<4;k++) s.box(434+k*7,18,4,22,tint(orange,-k*23))
}

function panel(right,page){
  const s=new Sprite(480,237)
  for(let j=0;j<237;j++) s.box(0,j,480,1,j<58?tint(ink,9-j*.18):face(j))
  s.box(0,56,480,2,[10,13,16])
  s.box(0,58,480,1,white)
  if(!right)logo(s)
  else{
    s.box(16,12,46,34,orange)
    s.text(23,14,'0'+page,ink,false,2)
    s.text(77,14,pages[page-1][1],white,false,2)
    s.box(267,7,199,45,[62,71,70])
    s.box(267,7,199,44,[8,14,16])
  }
  for(let k=0;k<4;k++){
    const cx=k*120+60
    if(k) {
      s.box(k*120-1,70,1,151,[173,175,164])
      s.box(k*120,70,1,151,white)
    }
    s.box(cx-52,192,104,28,white)
    s.box(cx-52,191,104,28,[109,114,106])
    s.box(cx-51,192,102,26,[13,23,25])
    s.box(cx-50,194,100,23,[21,36,37])
    s.box(cx-9,228,18,2,[141,146,136])
  }
  return s
}

// One control per page drives a symbolic trace, not an audio signal.
function scope(page) {
  const s=new Sprite(195,40*32)
  for(let n=0;n<32;n++){
    const v=n/31, top=n*40
    s.box(0,top,195,40,[13,27,29])
    for(let x=1;x<195;x+=12)s.box(x,top,1,40,[25,45,46])
    for(let y=4;y<40;y+=8)s.box(0,top+y,195,1,[25,45,46])
    let prev
    for(let i=0;i<195;i++){
      const t=i/194, a=4*pi*t
      let f
      switch(page){
        case 1:f=sin(a+v*3.1*sin(3*a));break
        case 2:f=sin(a*4)*Math.exp(-t*(6-5.8*v));break
        case 3:f=.5*(sin(a*2)+sin(a*(2+v*2)));break
        case 4:f=.55-1.42/(1+Math.exp((.12+.72*v-t)*32))+.38*Math.exp(-((25*(t-.08-.72*v))**2));break
        case 5:f=-.8+1.6*Math.min(1,t/(.04+.3*v))-.48*clamp((t-.04-.3*v)*5)-1.12*clamp((t-.72)/.28);break
        case 6:f=sin(a*(.5+3*v));break
        case 7:f=sin(a*3)*(.5+.48*sin(a*(.5+v)));break
      }
      const y=top+20-15*f
      if(i){
        s.line(i-1,prev,i,y,4,ice,.07)
        s.line(i-1,prev,i,y,1.3,ice)
      }
      prev=y
    }
  }
  return s
}
const knob=dial()
knob.save(dir+'dial.png')
for(const [name,color] of [['name',ink],['value',ice]]){
  const sheet=new Sprite(8,16*95)
  for(let i=0;i<95;i++) sheet.text(0,i*16,String.fromCharCode(i+32),color)
  sheet.save(dir+name+'.png')
}
const all=new Sprite(960,7*272)
const drivers=[7,3,5,1,0,0,1]
const examples=[.29,.43,.58,.68,.26,.62,.54,.38]
const left=panel(false,1)
left.save(dir+'left.png')
for(let p=1;p<=7;p++){
  const right=panel(true,p),trace=scope(p)
  right.save(dir+'right'+p+'.png')
  trace.save(dir+'trace'+p+'.png')
  const s=new Sprite(960,272)
  s.box(0,0,960,35,[6,8,9])
  s.stamp(left,0,35)
  s.stamp(right,480,35)
  s.stamp(trace,480+269,35+9,40*Math.round(examples[drivers[p-1]]*31),40)
  const [,title,names,values]=pages[p-1]
  for(let i=0;i<8;i++){
    const x=60+i*120
    s.box(x-59,1,118,32,i===p?white:[37,40,42])
    s.text(x,10,i?pages[i-1][0]:'BACK',i===p?ink:white,true)
    s.text(x,35+ny,names.split('|')[i],ink,true)
    s.stamp(knob,x-dw/2,35+sy,dh*Math.round(examples[i]*63),dh)
    s.text(x,35+vy,values.split('|')[i],ice,true)
  }
  s.save(__dirname+'/state/CoreFM-'+p+'.png')
  all.stamp(s,0,(p-1)*272)
}
all.save(__dirname+'/state/CoreFM-All.png')

// Render the compact instrument used by the slot, preset and plug-in views.
function blitScaled(dst,src,x,y,width,height,sx=0,sy=0,sw=src.w,sh=src.h){
  const n=Math.max(2,Math.ceil(sw/width))
  for(let j=0;j<height;j++)for(let i=0;i<width;i++){
    const color=[0,0,0]
    let coverage=0
    for(let b=0;b<n;b++)for(let a=0;a<n;a++){
      const u=sx+Math.floor((i+(a+.5)/n)*sw/width)
      const v=sy+Math.floor((j+(b+.5)/n)*sh/height)
      const at=(u+src.w*v)*4,alpha=src.data[at+3]/255
      coverage+=alpha
      for(let k=0;k<3;k++)color[k]+=src.data[at+k]*alpha
    }
    if(coverage)dst.pixel(x+i,y+j,color.map(v=>v/coverage),coverage/(n*n))
  }
}
function rack(){
  const s=new Sprite(440,136)
  s.box(1,1,438,134,[9,12,12])
  s.box(2,2,436,129,[53,57,55])
  s.box(4,4,432,124,ink)
  s.box(4,4,432,1,[150,156,146])
  for(let y=42;y<126;y++)s.box(8,y,424,1,tint(paper,2-(y-42)*.36))
  s.box(8,42,424,1,white)
  for(const x of [3,422]){
    s.box(x,4,15,125,[33,36,37])
    s.box(x,4,1,125,[126,128,121])
    for(const y of [12,118]){
      s.line(x+6,y,x+8,y,6,[11,12,14])
      s.line(x+6,y-1,x+8,y-1,2,[104,106,100])
    }
  }
  blitScaled(s,left,29,12,154,18,14,12,270,33)
  s.box(205,12,1,19,[91,95,95])
  for(let i=0;i<7;i++){
    s.box(224+i*12,18,7,9,[5,6,6])
    s.box(225+i*12,18,5,7,i?[85,92,90]:orange)
  }
  blitScaled(s,scope(1),326,9,83,26,0,19*40,195,40)
  const names=['ALGO','C','A','B1','B2','HARM','DET','FDBK']
  for(let i=0;i<8;i++){
    const x=45+i*50
    const name=new Sprite(40,16)
    name.text(20,0,names[i],ink,true)
    blitScaled(s,name,x-14,46,28,11)
    blitScaled(s,knob,x-24,58,48,45,0,dh*Math.round(63*examples[i]),dw,dh)
    s.box(x-17,106,34,11,[17,31,34])
    const digits=new Sprite(48,16)
    digits.text(24,0,pages[0][3].split('|')[i],ice,true)
    blitScaled(s,digits,x-13,107,26,9)
  }
  return s
}
const instrument=rack()
for(const [file,w,h,size] of [['wide_v3',480,172,440],['logo',240,196,232],
                              ['plugin_v2',127,70,123],['artwork_v2',134,66,130]]) {
  const sprite=new Sprite(w,h), height=Math.round(size*136/440)
  blitScaled(sprite,instrument,Math.floor((w-size)/2),Math.floor((h-height)/2),size,height)
  sprite.save(dir+'MST_'+file+'.png')
}
