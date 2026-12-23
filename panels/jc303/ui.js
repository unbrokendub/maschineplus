// Display sprites for JC-303. All geometry is in hardware pixels.
'use strict'
const fs=require('node:fs')
const {Sprite,tint,mix,clamp}=require('../corefm/raster')
const dir=__dirname+'/state/assets/'
fs.mkdirSync(dir,{recursive:true})
const ink=[30,39,48],base=[200,204,205],silver=[226,230,229],light=[250,250,242]
const led=[255,89,44],warm=[255,175,88],black=[11,16,19],red=[202,44,26]
const {sin,cos,abs,hypot,PI}=Math
const titles=['BASS LINE','DEVIL MOD','FILTERS','MODULATION']
const tabs=['BACK','SYNTH','MOD','FILTER','LFO']
const names=[...fs.readFileSync(__dirname+'/params.h','utf8').matchAll(/^    \{"([^"]+)"/gm)].map(m=>m[1])
if(names.length!==32)throw Error('Incorrect parameter table')
const examples=[
  ['0% SQ','+0 ct','820 Hz','55.0%','65.0%','505 ms','70.0%','-15.0 dB'],
  ['3.0 ms','60 ms','1230 ms','200 ms','15 ms','0.0%','0.0%','0.0%'],
  ['Diode','25.0%','+2.0 dB','0.0%','20.0%','100.0%','150 Hz','Circuit'],
  ['Triangle','2.00 Hz','Cutoff','32.0%','0 deg','Free','+0.0%','100 vel']
]
const values=[[0,.5,Math.log(820/40)/Math.log(2394/40),.55,.65,.61,.7,.75],[.25,.16,.4,.06,0,0,0,0],
  [.143,.25,.125,0,.2,.5,.32,1],[0,.565,0,.32,0,0,.5,.786]]
function metal(y){return tint(base,12-y*.096+1.6*sin(y*13.72))}
function knob(){
  const s=new Sprite(108,102),out=new Sprite(108,102*64)
  for(let y=0;y<102;y++)for(let x=0;x<108;x++){
    let u=x-53.5,v=y-49.5,r=hypot(u,v),a=Math.atan2(u,-v)
    const sun=cos(a+.58),knurl=Math.pow(.5+.5*cos(a*42),1.6)
    let c=tint(metal(y+87),-115*clamp((43-hypot(u-2,v-6))/13))
    function ring(radius,color){if(r<radius+.5)c=mix(c,color,radius+.5-r)}
    ring(34,tint(base,-115-50*sun))
    ring(33,black)
    ring(31,tint(ink,15+23*sun-22*knurl))
    ring(27.5,tint(ink,43+40*sun))
    ring(26.5,black)
    ring(25,tint(base,23+36*sun))
    ring(23.5,tint(base,-54+45*sun))
    ring(22.5,tint(silver,-21+19*cos(2*a+1.1)-v*.65+3*sin(r*4)))
    if(abs(a)<2.36 && r>36)c=mix(c,[99,106,109],2.2-abs(r-39))
    s.pixel(x,y,c)
  }
  for(let i=-10;i<=10;i++){
    const a=PI*.075*i, radius=i%2?46:49
    s.line(53.5+43*sin(a),49.5-43*cos(a),53.5+radius*sin(a),49.5-radius*cos(a),i%2?1:1.9,ink)
  }
  s.box(16,87,7,2,ink)
  s.box(85,87,7,2,ink)
  s.box(88,84,1,8,ink)
  for(let n=0;n<64;n++){
    const a=(n/63-.5)*PI*1.5, top=102*n
    out.stamp(s,0,top)
    for(let i=0;i<n*3;i++){
      const b=(i/189-.5)*PI*1.5
      out.line(53.5+39*sin(b),top+49.5-39*cos(b),53.5+39*sin(b+.025),top+49.5-39*cos(b+.025),3.7,red)
    }
    const pointer=(a0,b,w,c)=>out.line(53.5+a0*sin(a),top+49.5-a0*cos(a),53.5+b*sin(a),top+49.5-b*cos(a),w,c)
    pointer(6,29,5,black)
    pointer(7,29,2.4,[249,62,20])
  }
  return out
}
function logo(s,x,y){
  const paths={
    J:[[2,18],[2,21],[6,25],[20,25],[24,21],[24,1]],
    C:[[24,1],[6,1],[2,5],[2,21],[6,25],[24,25]],
    '-':[[3,13],[15,13]],
    3:[[2,1],[21,1],[24,4],[24,10],[21,13],[8,13],null,[21,13],[24,16],[24,22],[21,25],[2,25]],
    0:[[7,1],[19,1],[24,6],[24,20],[19,25],[7,25],[2,20],[2,6],[7,1]]
  }
  for(let ch of 'JC-303'){
    const path=paths[ch]
    for(let i=1;i<path.length;i++){
      const u=path[i-1],v=path[i]
      if(u&&v)s.line(x+u[0],y+u[1],x+v[0],y+v[1],5.8,ink)
    }
    x+=ch==='-'?22:34
  }
}
function panel(p,side){
  const s=new Sprite(480,237)
  for(let y=0;y<237;y++)s.box(0,y,480,1,metal(y))
  s.box(0,0,480,2,light)
  s.box(0,54,480,3,ink)
  s.box(0,57,480,1,light)
  if(!side){
    logo(s,20,14)
    s.box(231,11,2,32,ink)
    s.text(251,10,'BASS LINE',ink)
    s.text(251,29,'MONOPHONIC',ink)
    for(let i=0;i<4;i++) {
      let x=374+22*i
      s.box(x,15,16,23,ink)
      s.box(x+2,17,12,19,i===p?led:[74,73,71])
      s.box(x+3,18,10,2,i===p?[255,184,121]:[94,93,89])
      s.box(x+3,40,10,2,ink)
    }
  }else{
    s.box(14,11,44,32,ink)
    s.text(20,12,'0'+(p+1),light,false,2)
    s.text(73,12,titles[p],ink,false,2)
    s.box(254,6,211,43,light)
    s.box(254,5,211,43,[71,74,75])
    s.box(255,6,209,41,black)
  }
  for(let k=0;k<4;k++){
    const x=60+k*120
    if(k)s.box(x-60,67,1,150,[132,138,140])
    s.text(x,65,names[p*8+side*4+k],ink,true)
    s.box(x-50,191,100,30,light)
    s.box(x-50,190,100,30,[90,93,93])
    s.box(x-49,191,98,28,[17,18,18])
    s.box(x-47,194,94,23,[40,29,24])
    s.box(x-48,226,96,4,[ink,ink,red,red,red,red,red,ink][side*4+k])
  }
  return s
}
function graph(p){
  const s=new Sprite(205,37*32)
  for(let n=0;n<32;n++){
    const top=n*37,v=n/31
    s.box(0,top,205,37,[26,20,19])
    for(let i=2;i<205;i+=10)for(let y=3;y<37;y+=5)s.pixel(i,y+top,[99,60,46])
    let last
    for(let x=0;x<205;x++){
      const t=x/204,a=3*t%1
      let z
      if(p===0) z=a*(1-v)+v*(a<.5?0:1)
      if(p===1) z=1-Math.exp(-t/(.025+.4*v))
      if(p===2) z=Math.max(0,Math.min(1,(1-2*v)*(1/(1+Math.exp((t-.53)*24)))+v+(.2+v*.45)*Math.exp(-((t-.5)**2)*130)))
      if(p===3) z=1-Math.abs(2*((t*(1+v*5))%1)-1)
      const y=top+31-25*z
      if(x>0){
        s.line(x-1,last,x,y,4.7,led,.09)
        s.line(x-1,last,x,y,1.55,led)
      }
      last=y
    }
  }
  return s
}
const strip=knob()
strip.save(dir+'dial.png')
const letters=new Sprite(8,16*95)
for(let i=0;i<95;i++)letters.text(0,i*16,String.fromCharCode(i+32),warm)
letters.save(dir+'value.png')
const all=new Sprite(960,272*4)
let first
for(let p=0;p<4;p++){
  const page=new Sprite(960,272)
  page.box(0,0,960,35,[0,0,0])
  for(let k=0;k<2;k++){
    const side=panel(p,k)
    side.save(dir+'p'+(p+1)+(k?'r':'l')+'.png')
    page.stamp(side,k*480,35)
  }
  const scope=graph(p)
  scope.save(dir+'trace'+(p+1)+'.png')
  page.stamp(scope,737,43,37*Math.round(31*values[p][p?1:0]),37)
  for(let i=0;i<8;i++){
    const x=120*i+60
    if(i<5){
      page.box(x-58,4,116,24,[72,72,72])
      page.box(x-57,5,114,22,i===p+1?[179,179,179]:[0,0,0])
      page.text(x,8,tabs[i],i===p+1?black:light,true)
    }
    page.stamp(strip,x-54,122,102*Math.round(63*values[p][i]),102)
    page.text(x,233,examples[p][i],warm,true)
  }
  page.save(__dirname+'/state/JC-303-'+(p+1)+'.png')
  all.stamp(page,0,p*272)
  if(!p){
    // Preserve the rack thumbnail independently of the current knob taper.
    first=page
    first.stamp(panel(0,0),0,35)
    for(let i=0;i<4;i++){
      const x=120*i+60
      first.stamp(strip,x-54,122,102*Math.round(63*(i===2 ? .47 : values[p][i])),102)
      first.text(x,233,examples[p][i],warm,true)
    }
  }
}
all.save(__dirname+'/state/JC-303-pages.png')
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
const rack=new Sprite(418,154)
rack.box(0,1,418,153,[62,68,71])
rack.box(2,1,414,149,base)
rack.box(3,2,412,2,light)
blitScaled(rack,first,10,6,398,96,0,35,960,237)
rack.box(10,104,398,36,ink)
for(let k=0;k<16;k++){
  const x=18+24*k
  rack.box(x+4,108,8,4,k%5?red:led)
  rack.box(x,116,16,19,black)
  rack.box(x,115,16,17,k%4===0?[248,113,58]:silver)
  rack.box(x,115,16,2,light)
}
for(const [file,w,h,size] of [['wide_v3',480,172,418],['logo',240,196,230],
                              ['plugin_v2',127,70,121],['artwork_v2',134,66,128]]){
  const sprite=new Sprite(w,h), height=Math.round(size*154/418)
  blitScaled(sprite,rack,Math.floor((w-size)/2),Math.floor((h-height)/2),size,height)
  sprite.save(dir+'MST_'+file+'.png')
}
