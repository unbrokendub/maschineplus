// Small RGBA sprite renderer. All coordinates are native display pixels.
'use strict'
const fs = require('node:fs')
const { deflateSync } = require('node:zlib')
const font = {}
const bdf = fs.readFileSync(__dirname + '/../../themes/terminus-8x16/src/ter-u16n.bdf','utf8')
for (const glyph of bdf.matchAll(/ENCODING (\d+)\n[^]*?BITMAP\n([A-Fa-f0-9\n]+)ENDCHAR/g)) {
  font[glyph[1]] = glyph[2].trim().split('\n').map(h => parseInt(h,16))
}
if (font[65]?.length !== 16) throw Error('Expected the regular Terminus 8x16 font')

function uint(n) {
  const b = Buffer.alloc(4)
  b.writeUInt32BE(n >>> 0)
  return b
}
function chunk(tag, data) {
  const payload = Buffer.concat([Buffer.from(tag),data])
  let crc = -1
  for (const byte of payload) {
    crc ^= byte
    for (let i=0;i<8;i++) crc = (crc>>>1) ^ ((crc&1) ? 0xedb88320 : 0)
  }
  return Buffer.concat([uint(data.length),payload,uint(~crc)])
}
const clamp = x => Math.max(0,Math.min(x,1))
const tint = (rgb,k) => [rgb[0]+k,rgb[1]+k,rgb[2]+k]
const mix = (a,b,t) => a.map((v,i)=>v+(b[i]-v)*clamp(t))
class Sprite {
  constructor(w,h) {
    this.w=w
    this.h=h
    this.data=new Uint8ClampedArray(w*h*4)
  }
  save(file) {
    const {w,h,data}=this, stride=4*w
    const scan=Buffer.alloc((stride+1)*h)
    for (let y=0;y<h;y++) scan.set(data.subarray(y*stride,(y+1)*stride),y*(stride+1)+1)
    fs.writeFileSync(file,Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),
      chunk('IHDR',Buffer.concat([uint(w),uint(h),Buffer.from([8,6,0,0,0])])),
      chunk('IDAT',deflateSync(scan,{level:9})),chunk('IEND',Buffer.alloc(0))]))
  }
  pixel(x,y,rgb,a=1) {
    if (a<=0 || x<0 || y<0 || x>=this.w || y>=this.h) return
    const i=4*(y*this.w+x), d=this.data
    const old=(1-a)*d[i+3]/255, opacity=old+a
    for (let c=0;c<3;c++) d[i+c]=(old*d[i+c]+a*rgb[c])/opacity
    d[i+3]=255*opacity
  }
  box(x,y,w,h,rgb,a=1) {
    for(let j=0;j<h;j++) for(let i=0;i<w;i++) this.pixel(x+i,y+j,rgb,a)
  }
  stamp(src,x,y,top=0,h=src.h,left=0,w=src.w) {
    for(let j=0;j<h;j++) for(let i=0;i<w;i++){
      const n=((j+top)*src.w+i+left)*4
      this.pixel(x+i,y+j,src.data.subarray(n,n+3),src.data[n+3]/255)
    }
  }
  line(x,y,x2,y2,width,color,opacity=1) {
    const dx=x2-x,dy=y2-y,r=width/2+0.5
    for (let j=Math.floor(Math.min(y,y2)-r);j<Math.max(y,y2)+r;j++) {
      for (let i=Math.floor(Math.min(x,x2)-r);i<Math.max(x,x2)+r;i++) {
        const t=clamp(((i-x)*dx+(j-y)*dy)/(dx*dx+dy*dy||1))
        this.pixel(i,j,color,opacity*clamp(r-Math.hypot(i-x-dx*t,j-y-dy*t)))
      }
    }
  }
  text(x,y,s,color,center=false,scale=1) {
    if (center) x-=4*s.length*scale
    for (const ch of s) {
      const mask=font[ch.charCodeAt(0)] || font[63]
      for(let j=0;j<16;j++) for(let i=0;i<8;i++)
        if(mask[j]&(128>>i)) this.box(x+i*scale,y+j*scale,scale,scale,color)
      x+=8*scale
    }
  }
}
module.exports={Sprite,clamp,tint,mix}
