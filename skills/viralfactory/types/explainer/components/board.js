MG.register({
  "name": "board",
  "zh": "推理画板",
  "purpose": "Follow clues on a continuous board. Items arrive in order. Refer to earlier card ids for marks, stamps and links. See [the board guide](../README.md#reasoning-board).",
  "reveal": "items",
  "settle": 1.16,
  "fields": {
    "board": {
      "type": "string",
      "max": 18,
      "note": "consecutive shots share this id, max 5 shots and 6 cards per board"
    },
    "surface": {
      "type": "string",
      "max": 5,
      "enum": ["desk", "cork", "glass"],
      "note": "first board shot of film, default cork",
      "optional": true
    },
    "camera": {
      "type": "string",
      "max": 7,
      "enum": ["front", "oblique"],
      "note": "first board shot of film, default front",
      "optional": true
    },
    "heading": {"type": "string", "max": 14, "note": "first shot of this board", "optional": true},
    "move": {
      "type": "string",
      "max": 4,
      "enum": ["pan", "cut", "whip"],
      "note": "incoming board, default cut",
      "optional": true
    },
    "aim": {"type": "string", "max": 16, "note": "piece id or all (default) at rest", "optional": true},
    "items": {
      "type": "array",
      "min": 1,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into shot"}
        },
        "kinds": {
          "photo": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "image": {"type": "string", "max": 512},
            "label": {"type": "string", "max": 9},
            "search": {"type": "string", "max": 120, "optional": true},
            "focus": {
              "type": "array",
              "min": 2,
              "max": 2,
              "of": {"type": "number", "min": 0, "max": 1},
              "optional": true
            }
          },
          "sticky": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "text": {"type": "string", "max": 16, "note": "auto wrap or two rows of up to 8"}
          },
          "clipping": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "text": {"type": "string", "max": 14},
            "sourceLine": {"type": "string", "max": 10}
          },
          "number": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "label": {"type": "string", "max": 8},
            "value": {"type": "number", "min": -999999, "max": 999999},
            "unit": {"type": "string", "max": 3}
          },
          "bar": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "label": {"type": "string", "max": 8},
            "labels": {"type": "array", "min": 2, "max": 5, "of": {"type": "string", "max": 3}},
            "values": {"type": "array", "min": 2, "max": 5, "of": {"type": "number", "min": 0, "max": 9999}}
          },
          "line": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "label": {"type": "string", "max": 8},
            "labels": {"type": "array", "min": 2, "max": 5, "of": {"type": "string", "max": 3}},
            "values": {"type": "array", "min": 2, "max": 5, "of": {"type": "number", "min": 0, "max": 9999}}
          },
          "radar": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "label": {"type": "string", "max": 8},
            "labels": {"type": "array", "min": 3, "max": 5, "of": {"type": "string", "max": 3}},
            "values": {"type": "array", "min": 3, "max": 5, "of": {"type": "number", "min": 0, "max": 100}}
          },
          "gauge": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "label": {"type": "string", "max": 8},
            "value": {"type": "number", "min": 0, "max": 100, "note": "percent"}
          },
          "tape": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "text": {"type": "string", "max": 8}
          },
          "receipts": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "labels": {"type": "array", "min": 2, "max": 2, "of": {"type": "string", "max": 5}},
            "values": {"type": "array", "min": 2, "max": 2, "of": {"type": "number", "min": 0, "max": 99999}},
            "unit": {"type": "string", "max": 2}
          },
          "merge": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "parts": {"type": "array", "min": 2, "max": 2, "of": {"type": "string", "max": 5}},
            "text": {"type": "string", "max": 7}
          },
          "loop": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "parts": {"type": "array", "min": 3, "max": 3, "of": {"type": "string", "max": 5}}
          },
          "metaphor": {
            "id": {"type": "string", "max": 16},
            "slot": {"type": "number", "min": 1, "max": 6, "enum": [1, 2, 3, 4, 5, 6], "optional": true},
            "parts": {"type": "array", "min": 2, "max": 2, "of": {"type": "string", "max": 5}},
            "text": {"type": "string", "max": 9, "note": "shared property"}
          },
          "stamp": {"target": {"type": "string", "max": 16}, "text": {"type": "string", "max": 4}},
          "mark": {
            "target": {"type": "string", "max": 16},
            "style": {"type": "string", "max": 9, "enum": ["circle", "underline", "cross", "tick", "arrow"]}
          },
          "link": {
            "from": {"type": "string", "max": 16},
            "to": {"type": "string", "max": 16},
            "style": {"type": "string", "max": 6, "enum": ["string", "arrow"]},
            "label": {"type": "string", "max": 4}
          }
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "board",
    "line": "排队要二十分钟，加开一扇窗，等候只剩五分钟。",
    "board": "午间",
    "surface": "cork",
    "heading": "午间排队实验",
    "items": [
      {"kind": "number", "id": "before", "label": "原来等候", "value": 20, "unit": "分钟", "at": 0.06},
      {"kind": "sticky", "id": "fix", "text": "加开一扇窗", "at": 0.55},
      {"kind": "link", "from": "before", "to": "fix", "label": "试试", "style": "string", "at": 0.87},
      {"kind": "bar", "id": "now", "label": "等候分钟", "labels": ["原来", "现在"], "values": [20, 5], "at": 1.24},
      {"kind": "link", "from": "fix", "to": "now", "label": "结果", "style": "arrow", "at": 1.6}
    ]
  }
},
({ S, D, W, H, u, wide, zoneTop, zoneBot, el, img, svg, at, dur, SPD, ease, back, clamp, EN, light }) => {
  // One plane in board coordinates. Its origin and random seed are independent of
  // the current shot, so a backwards seek and a cold start give the same frame.
  const cork = S.surface === 'cork', glass = S.surface === 'glass', tilt = S.camera === 'oblique';
  const page = getComputedStyle(svg), css = k => page.getPropertyValue('--'+k).trim();
  // Bold's default palette changes on every cut. Keep its ink on the same stationery.
  const bold=D.style==='bold';
  const accent=bold ? D.theme?.accent || D.look?.colors?.accent || '#ff3d7f' :
    css(D.style === 'paper' ? 'accent2' : 'accent'), ground=bold ? css('fg') : css('bg');
  const title = css('ft'), body = css('fb'), numerals = css('fn'), hand = '"LXGW WenKai", '+body;
  const ink = '#202931', red = '#bc2528', ivory = '#fff9e9', tau = 2*Math.PI;
  const margin = tilt ? .25 : 0, rw = W/u, rh = H/u;
  const plane = el('canvas','abs',{left:-margin*W+'px',top:-margin*H+'px',
    width:W*(1+2*margin)+'px',height:H*(1+2*margin)+'px',
    transform:tilt ? 'perspective('+Math.round(3200*u)+'px) rotateX(14deg) rotateY(-13deg) rotateZ(-2deg)' : 'none'});
  plane.width = Math.ceil(W*(1+2*margin));
  plane.height = Math.ceil(H*(1+2*margin));
  const c = plane.getContext('2d');
  // Keep the subtitle wash parallel to the screen, independent of the lens.
  const wash=light?'#fff9e1ba':'#090912c4';
  el('div','abs',{inset:0,background:`radial-gradient(ellipse at 48% 42%,transparent 36%,#130a0644 98%),
    linear-gradient(transparent ${zoneBot/H*100}%,${wash} 94%,${ground} 108%)`});
  const make = (w,h) => {
    const cv = document.createElement('canvas');
    cv.width=w; cv.height=h;
    return cv.getContext('2d');
  };
  const lerp = (x,y,q) => x+(y-x)*q;
  const smooth = p => (p=clamp(p), p*p*(3-2*p));
  const phase = (t,start,span) => start<0 ? 1 : clamp((t-start)/Math.max(.001,Math.min(span/SPD,dur-.07-start)));
  const seed = n => () => ((n = Math.imul(n,1664525)+1013904223 >>> 0) / 4294967296);
  const gradient = (g,...colors) => {colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g;};
  const linear = (y,h,...colors) => gradient(c.createLinearGradient(0,y,0,y+h),...colors);
  const box = (x,y,w,h,color) => {c.fillStyle=color;c.fillRect(x,y,w,h);};
  function disk(x,y,r,color) {
    c.fillStyle=color;c.beginPath();c.arc(x,y,r,0,tau);c.fill();
  }
  function shape(points,fill,stroke,width=1) {
    c.beginPath();
    points.forEach(([x,y],i)=>i ? c.lineTo(x,y) : c.moveTo(x,y));
    if(fill){c.fillStyle=fill;c.fill();}
    if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke();}
  }
  function line(x,y,X,Y,color,width=3) {shape([[x,y],[X,Y]],null,color,width);}
  function word(str,x,y,fs,mw,color=ink,font=title,weight=800,align='center') {
    c.font=weight+' '+fs+'px '+font;
    const length=c.measureText(str).width;
    if(length>mw)c.font=weight+' '+fs*mw/length+'px '+font;
    c.fillStyle=color;c.textAlign=align;c.textBaseline='middle';
    c.fillText(str,x,y,mw);
  }
  const number = (v,q=1) => (v*ease(q)).toLocaleString('en-US',{maximumFractionDigits:Number.isInteger(v)?0:2});
  // Keep the accent recognizable even on white stationery or an almost black look.
  const swatch=make(1,1);
  function dark(color) {
    swatch.fillStyle=color;swatch.fillRect(0,0,1,1);
    const [r,g,b]=swatch.getImageData(0,0,1,1).data;
    return r*.21+g*.72+b*.07<140;
  }
  const accentInk=dark(accent)?'#fff':ink, pigment=dark(accent)?accent:'#155365';
  const mint=['navy','neon'].includes(D.style);
  const adhesive=mint?'#96e3de':'#ffdb65';
  const pictures = new Map();
  for(const item of [...(S.previous||[]),...S.items]) if(item.image && !pictures.has(item.image)) {
    const im=img(item.image); im.remove(); pictures.set(item.image,im);
  }

  // Seamless wood growth rings, cork chips or frosted office glazing.
  function material() {
    const size=1024, g=make(size,size), rand=seed(5267);
    if(glass) {
      g.fillStyle=gradient(g.createLinearGradient(0,0,size,size),'#365b6b','#a6c4c5','#406479');
      g.fillRect(0,0,size,size);
      g.filter='blur(14px)';
      for(let i=0;i<42;i++){
        g.fillStyle=i%3 ? 'rgba(16,49,68,.17)' : 'rgba(243,250,238,.32)';
        g.fillRect(rand()*size,rand()*size,70+rand()*140,rand()*580);
      }
      g.filter='none';
      for(let x=0;x<size;x+=512){
        g.fillStyle='rgba(13,42,57,.48)';g.fillRect(x,0,14,size);
        g.fillStyle='rgba(232,255,255,.55)';g.fillRect(x+14,0,4,size);
        g.fillStyle='rgba(255,255,255,.09)';g.fillRect(x+23,0,13,size);
      }
      g.fillStyle='rgba(239,255,255,.13)';g.transform(1,-.29,0,1,0,0);
      for(const y of [230,285,740,795,1254,1309])g.fillRect(0,y,size,38);
    } else if(cork) {
      g.fillStyle='#bc8251';g.fillRect(0,0,size,size);
      for(let i=0;i<67000;i++){
        const x=rand()*size,y=rand()*size,s=1+rand()**3*8;
        g.fillStyle=rand()<.56 ? 'rgba(255,217,147,'+rand()*.36+')' : 'rgba(66,27,9,'+rand()*.39+')';
        g.beginPath();
        for(let j=0;j<6;j++){
          const a=j*tau/6, r=s*(.3+rand());
          g.lineTo(x+Math.cos(a)*r,y+Math.sin(a)*r*.72);
        }
        g.fill();
      }
    } else {
      const pixels=g.createImageData(size,size);
      for(let y=0;y<size;y++)for(let x=0;x<size;x++){
        const band=y%256, t=tau*x/size, b=tau*y/size;
        const grain=y+7*Math.sin(t+2*b)+4*Math.sin(2*t-4*b)+1.2*Math.sin(4*t+7*b);
        const knot=Math.sin(.54*grain+3*Math.sin(.11*grain));
        const v=8*knot+5*Math.cos(1.7*grain)+11*Math.sin(grain*.08)+rand()*13+
          [4,-10,9,-4][y>>8]+(band<3?-55:band<5?29:0);
        const j=(x+size*y)*4;
        pixels.data.set([130+v,76+v*.82,42+v*.6,255],j);
      }
      g.putImageData(pixels,0,0);
      for(let i=0;i<4200;i++){
        g.fillStyle=rand()>.5?'#ffeab31a':'#3012062b';
        g.fillRect(rand()*size,rand()*size,3+rand()**4*105,.35+rand()*.9);
      }
    }
    return c.createPattern(g.canvas,'repeat');
  }
  const surface=material();
  const grain=make(256,256), random=seed(92);
  for(let i=0;i<6000;i++){
    grain.fillStyle=i%2?'#36170410':'#ffffff2b';
    grain.fillRect(random()*256,random()*256,random()*3+.6,.8);
  }
  const fiber=c.createPattern(grain.canvas,'repeat');
  function pin(x,y,r=16) {
    c.save();c.translate(x,y);
    disk(5,9,r+1,'#250f0b48');disk(2,4,r,'#59181c');
    disk(0,0,r,gradient(c.createRadialGradient(-.4*r,-.5*r,1,0,0,r),'#ffab83','#e73728','#9d1517'));
    disk(-.32*r,-.45*r,.2*r,'#fff8e7d9');c.restore();
  }
  function tape(x,y,w,h,angle=0,alpha=1) {
    c.save();c.translate(x,y);c.rotate(angle);c.globalAlpha*=alpha;
    const pts=[],r=seed(42);
    for(const sign of [1,-1])for(let i=0;i<=28;i++)pts.push([sign*(w/2-9*r()),sign*h*(i/28-.5)]);
    shape(pts,linear(-h/2,h,'#e7e1ce','#fffef5','#f1ecd9'));
    shape(pts,fiber);c.restore();
  }
  function paper(w,h,fill,fold=false) {
    c.save();
    const l=-w/2,t=-h/2,b=-t,r=-l;
    const pts=[[l,t],[r,t],[r,b-(fold?35:0)],[r-(fold?35:0),b],[l,b],[l,t]];
    c.shadowColor=glass?'#00314165':'#250e07a0';c.shadowOffsetY=10*u;c.shadowOffsetX=5*u;
    c.shadowBlur=17*u;shape(pts,fill);c.restore();
    shape(pts,fiber,'#5a40262a',1);
    if(fold)shape([[r-35,b],[r-35,b-35],[r,b-35]],'#fff9ce','#85652544');
  }
  function arrow(x,y,X,Y,q,color=red,size=7){
    if(!q)return;
    const a=Math.atan2(Y-y,X-x),d=Math.hypot(Y-y,X-x);
    c.save();c.translate(x,y);c.rotate(a);
    line(0,0,d*q,0,color,size);
    const end=clamp((q-.72)/.28);
    shape([[d*q-21*end,-12*end],[d*q,0],[d*q-22*end,13*end]],null,color,size);
    c.restore();
  }
  function rows(text,n) {
    const chars=Array.from(text);
    if(text.includes('\n'))return text.split('\n');
    if(chars.length<=n)return [text];
    const mid=Math.ceil(chars.length/2);
    return [chars.slice(0,mid).join(''),chars.slice(mid).join('')];
  }
  function chart(it,w,q) {
    const {kind,values:v,labels:l}=it;
    word(it.label,0,-118,48,w-86,ink);
    line(-w*.43,-79,w*.43,-79,'#1e34494a',2);
    if(kind==='gauge') {
      const arc=(r,color,p,width)=>{
        c.beginPath();c.arc(0,99,r,Math.PI,Math.PI*(1+p));c.lineWidth=width;c.strokeStyle=color;c.stroke();
      };
      const p=it.value*ease(q)/100;
      arc(139,'#e0ded3',1,27);arc(139,pigment,p,27);
      const a=Math.PI*(1+p);disk(139*Math.cos(a),99+139*Math.sin(a),15,red);
      word(number(it.value,q)+'%',0,71,78,228,ink,numerals);
    } else if(kind==='radar') {
      const pts=r=>v.map((val,i)=>{
        const a=i*tau/v.length;
        return [Math.sin(a)*r*1.35,40-Math.cos(a)*r];
      });
      for(const r of [30,60,86]){
        const p=pts(r);shape([...p,p[0]],null,'#20434e50',2);
      }
      const poly=pts(86).map(([x,y],i)=>[x*v[i]*ease(q)/100,40+(y-40)*v[i]*ease(q)/100]);
      shape([...poly,poly[0]],'#21848d44',pigment,5);
      poly.forEach(([x,y])=>disk(x,y,6,red));
      pts(110).forEach(([x,y],i)=>word(l[i],x*1.12,y+6,27,87,ink,body));
    } else {
      const step=(w-54)/v.length;
      const pts=v.map((val,i)=>[(i-(v.length-1)/2)*step,85-113*ease(q)*val/Math.max(...v,1)]);
      for(const y of [-28,29,86])line(-w*.435,y,w*.435,y,'#203b4e30',2);
      if(kind==='line')shape(pts,null,pigment,7);
      pts.forEach(([x,y],i)=>{
        const color=i===v.length-1?red:pigment,b=Math.min(step*.54,92);
        if(kind==='line')disk(x,y,10,color);
        else box(x-b/2,y,b,86-y,color);
        const value=number(v[i],q), labelW=step-14;
        if(kind==='line')box(x-labelW/2,y-43,labelW,32,ivory);
        word(value,x,y-28,32,labelW,color,numerals);
        word(l[i],x,120,34,step-10,ink,body);
      });
    }
  }
  function diagram(it,w,q) {
    const dx=w*.24;
    if(it.kind==='loop'){
      const points=[[0,-102],[dx,84],[-dx,84]];
      points.forEach(([x,y],i)=>{
        const [X,Y]=points[(i+1)%3];
        const inset=i===1?.405:.23;
        arrow(lerp(x,X,inset),lerp(y,Y,inset),lerp(X,x,inset),lerp(Y,y,inset),ease(q*3-i));
        word(it.parts[i],x,y,40,w*.34,ink,hand);
      });
      return;
    }
    if(it.kind==='merge'){
      for(const x of [-dx,dx]) {
        line(x,-53,x,lerp(-53,0,ease(q*2)),pigment,6);
        line(x,0,x*(1-ease(q*2-.5)),0,pigment,6);
      }
      arrow(0,0,0,49,ease(q*2-1));
    } else word(EN?'≈':'像',0,-70,54,74,red,hand);
    it.parts.forEach((p,i)=>word(p,(i?1:-1)*dx,-94+(it.kind==='merge'?0:24),46,w*.34));
    c.save();c.globalAlpha*=ease(q*2-.8);
    box(-w*.425,62,w*.85,79,accent);word(it.text,0,99,52,w*.78,accentInk);c.restore();
  }
  function receipt(it,w,q) {
    const r=w*.46;
    it.values.forEach((v,i)=>{
      c.save();c.translate((i?1:-1)*w*.244,-29);c.rotate((i?1:-1)*.028);
      paper(r,283,'#fffef4');
      for(let x=-r/2;x<r/2-9;x+=12)shape([[x,141],[x+6,149],[x+12,141]],'#fffef4');
      word(it.labels[i],0,-78,40,r-23);
      c.setLineDash([6,7]);line(-r*.42,-37,r*.42,-37,'#685e52',2);c.setLineDash([]);
      word(number(v,q)+it.unit,0,13,56,r-29,ink,numerals);
      for(let j=0;j<42;j++)box((j-21)*r*.017,60,j%3?1.6:3,29,'#303239');
      c.restore();
    });
    const delta=Math.round((it.values[1]-it.values[0])*100)/100;
    box(-w*.34,87,w*.68,91,ink);
    word((delta>0?'+':'')+number(delta,q)+it.unit,0,129,64,w*.61,ivory,numerals);
  }
  function piece(p,t) {
    const {it,w,h,start}=p, {kind}=it;
    const q=phase(t,start,.43);
    if(!q)return;
    const k=1-ease(q), amount=phase(t,start,.94);
    c.save();c.translate(p.x+k*28,p.y-k*105);c.rotate(p.angle+k*.13);
    c.scale(1+.2*k,1+.2*k);c.globalAlpha*=clamp(q*4);
    const top=-h/2, left=-w/2;
    if(kind==='tape') {
      c.shadowColor='#151b224f';c.shadowBlur=10*u;c.shadowOffsetY=6*u;
      tape(0,0,w,h);c.shadowColor='transparent';
      word(it.text,0,-4,82,w-70,ink,hand);
    } else if(kind==='receipts')receipt(it,w,amount);
    else {
      const sticky=kind==='sticky',clip=kind==='clipping';
      paper(w,h,sticky?linear(top,h,adhesive,mint?'#c9f5ed':'#fff3ac',mint?'#ace9dc':'#fff0a1'):linear(top,h,'#fffdf4','#f6efdd'),sticky);
      if(kind==='photo') {
        const im=pictures.get(it.image), dw=w-34,dh=h-96;
        if(im?.naturalWidth) {
          const scale=Math.max(dw/im.naturalWidth,dh/im.naturalHeight),[fx,fy]=it.focus||[.5,.5];
          c.drawImage(im,(im.naturalWidth-dw/scale)*fx,(im.naturalHeight-dh/scale)*fy,
            dw/scale,dh/scale,left+17,top+17,dw,dh);
        }
        word(it.label,0,h/2-42,49,w-57,ink,hand);
      } else if(sticky || clip) {
        const parts=rows(it.text,clip?7:8);
        if(sticky){
          box(left,top,w,47,'#8c5a1414');
          for(let y=-76;y<140;y+=65)line(left+22,y,-left-24,y,'#8b67132b',1.5);
        } else {
          for(const y of [top+15,top+22,h/2-12])line(left+14,y,-left-14,y,ink,2);
          box(left+28,h/2-60,9,32,red);
          word(it.sourceLine,left+52,h/2-46,33,w-76,ink,body,600,'left');
        }
        parts.forEach((v,i)=>word(v,0,(clip?-20:7)+(i-(parts.length-1)/2)*(clip?69:88),
          sticky?78:63,w-78,ink,sticky?hand:title));
      } else if(kind==='number') {
        box(left+21,top+21,w-42,77,accent);
        word(it.label,0,top+56,47,w-60,accentInk);
        word(number(it.value,amount),0,11,145,w-56,ink,numerals,900);
        line(left+32,102,-85,102,ink,2);line(85,102,-left-32,102,ink,2);
        word(it.unit,0,101,42,145,pigment,body);
      } else if(it.parts)diagram(it,w,amount);
      else chart(it,w,amount);
    }
    if(kind!=='tape'){
      if(cork)pin(kind==='receipts'?-w*.23:0,top+7,17);
      else if(glass || kind==='sticky')tape(0,top+5,161,48,-.055,.83);
    }
    c.restore();
  }
  function mark(p,it,q) {
    if(!q)return;
    c.save();c.translate(p.x,p.y);c.rotate(p.angle);
    const w=p.w/2,h=p.h/2;
    if(it.kind==='stamp'){
      const impact=clamp(q*.43/.18), recoil=Math.sin(clamp((q-.42)*2)*Math.PI);
      const sc=1+1.1*(1-impact)**2-.09*recoil;
      c.translate(w*.52,h+13+4*recoil);c.rotate(-.205);c.scale(sc,sc);c.globalAlpha*=impact;
      const width=it.text.length>2?230:168;
      box(-width/2,-48,width,96,'#fff7e9');
      c.strokeStyle=red;c.lineWidth=7;c.strokeRect(-width/2,-48,width,96);
      c.lineWidth=2;c.strokeRect(-width/2+8,-40,width-16,80);
      word(it.text,0,-4,54,width-25,red);
      const r=seed(24);
      for(let i=0;i<200;i++)box((r()-.5)*width,r()*100-50,1+r()*4,2,'#fff7e9a3');
    } else {
      q=ease(q);
      const photo=p.it.kind==='photo',clip=p.it.kind==='clipping';
      const y=photo?-31:clip?-17:0;
      const ry=photo?h-51:clip?h-42:h*.82;
      c.globalAlpha*=.88;c.shadowColor=cork?'#c52d1c88':'transparent';c.shadowBlur=5*u;
      if(it.style==='circle'){
        c.strokeStyle=red;c.lineWidth=10;c.beginPath();
        c.ellipse(0,y,w*.93,ry,-.05,-1.1,-1.1+q*6.62);c.stroke();
      } else if(it.style==='underline'){
        const Y=clip?(p.it.text.length>7?53:27):photo?h-12:h*.72;
        c.strokeStyle=red;c.lineWidth=10;c.beginPath();c.moveTo(-w*.79,Y+5);
        c.quadraticCurveTo(-w*.79*(1-q),Y-8*q,w*.79*(2*q-1),Y);c.stroke();
      } else if(it.style==='cross'){
        const d=clamp(q*2),e=clamp(q*2-1);
        line(-w*.72,-h*.69,w*.72*(2*d-1),h*.69*(2*d-1),red,13);
        if(e)line(w*.68,-h*.74,w*.68*(1-2*e),h*.74*(2*e-1),red,13);
      } else if(it.style==='tick'){
        const v=clamp(q*3),b=clamp((q*3-1)/2);
        line(w-94,h-72,w-94+40*v,h-72+49*v,red,15);
        line(w-54,h-23,w-54+90*b,h-23-139*b,red,15);
      } else arrow(-w-36,-h-15,-w*.61,-h*.45,q,red,12);
    }
    c.restore();
  }
  // Long and diagonal links turn in the aisle, clear of intermediate papers.
  function routed(a,b,it,q) {
    const string=it.style==='string',offset=string?-7:13;
    const lane=wide?256:463;
    const axis=p=>wide?p.x:p.y;
    const side=p=>wide?p.y:p.x;
    const point=(x,y)=>wide?[x,y]:[y,x];
    const end=p=>point(axis(p),side(p)+(p.row?-1:1)*((wide?p.h:p.w)/2+offset));
    const centre=(axis(a)+axis(b))/2;
    const bends=[end(a),point(axis(a),lane),point(axis(b),lane),end(b)];
    const length=bends.slice(1).map(([x,y],i)=>Math.hypot(x-bends[i][0],y-bends[i][1]));
    let left=ease(q)*length.reduce((x,y)=>x+y,0);
    for(let i=0;i<3 && left>0;i++){
      const [x,y]=bends[i],[X,Y]=bends[i+1], f=clamp(left/length[i]);
      if(!string && i===2)arrow(x,y,X,Y,f,red,8);
      else line(x,y,lerp(x,X,f),lerp(y,Y,f),red,8);
      if(string)pin(x,y,12);
      left-=length[i];
    }
    if(string && q>.8)pin(...bends[3],12);
    const [x,y]=point(centre,lane);
    c.save();c.globalAlpha*=ease(2*q-.72);
    box(x-77,y-25,154,50,ink);word(it.label,x,y-2,34,136,ivory,body);c.restore();
  }
  function link(a,b,it,q) {
    if(!q)return;
    if(Math.abs(a.row-b.row)+Math.abs(a.col-b.col)>1)return routed(a,b,it,q);
    const dx=b.x-a.x,dy=b.y-a.y, horizontal=Math.abs(dx)>Math.abs(dy);
    const string=it.style==='string', sg=string?-9:15;
    const edge=p=>Math.min((p.w/2+sg)/Math.abs(dx),(p.h/2+sg)/Math.abs(dy));
    const shift=horizontal?0:-Math.min(a.w,b.w)*.18;
    const x=a.x+dx*edge(a)+shift,y=a.y+dy*edge(a),X=b.x-dx*edge(b)+shift,Y=b.y-dy*edge(b);
    const r=ease(q),midX=(x+X)/2,midY=(y+Y)/2;
    if(string){
      const px=lerp(x,X,r),py=lerp(y,Y,r);
      line(x+2,y+6,px+2,py+6,'#29091062',10);
      line(x,y,px,py,'#870e1a',10);line(x,y-2,px,py-2,'#fa472f',5);
      pin(x,y,13);pin(px,py,14);
    } else {
      c.save();c.shadowBlur=cork?5*u:0;c.shadowColor='#6f0b1d66';
      arrow(x,y,X,Y,r,glass?'#fffbea':'#971822',10);c.restore();
    }
    c.save();c.globalAlpha*=ease(q*2-.6);
    c.translate(midX+(horizontal?0:39),midY+(horizontal?-47:0));c.rotate(-.045);
    const w=Math.min(142,34+it.label.length*35);
    if(!horizontal)c.translate(w/2-13,0);
    box(-w/2,-28,w,56,ink);word(it.label,0,-3,36,w-18,'#fff',body);c.restore();
  }

  // A serpentine grid. Portrait reads down a column before turning to the right.
  function stage(old,fresh) {
    const cards=new Map(), effects=[], slots=new Set(), cues=[];
    for(const [i,it] of [...old,...fresh].entries()) {
      const start=i<old.length?-1:Math.min(at(i-old.length),Math.max(0,dur-.08));
      const kind=it.kind;
      let target;
      if(['mark','stamp','link'].includes(kind)){
        effects.push({it,start});
        target=kind==='link'?[cards.get(it.from),cards.get(it.to)]:[cards.get(it.target)];
      } else {
        const slot=it.slot||[1,2,3,4,5,6].find(n=>!slots.has(n));
        slots.add(slot);
        const col=slot<=3?slot-1:6-slot, row=slot<=3?0:1;
        const x=wide?col*676:row*929+[0,26,-12][col];
        const y=wide?row*508+[16,-22,24][col]:col*498;
        const w=(wide?510:716)-(kind==='sticky'?(wide?65:60):0);
        const h=({tape:162,clipping:278,photo:396,sticky:354})[kind]||364;
        const angle=[-.053,.042,-.038,.034,-.06,.03][slot-1]*(glass?.62:1);
        const p={it,x,y,w,h,angle,start,row,col};
        cards.set(it.id,p);target=[p];
      }
      if(start>=0)cues.push({start,target});
    }
    const all=[...cards.values()];
    function frame(list) {
      const l=Math.min(...list.map(p=>p.x-p.w/2)),r=Math.max(...list.map(p=>p.x+p.w/2));
      const t=Math.min(...list.map(p=>p.y-p.h/2)),b=Math.max(...list.map(p=>p.y+p.h/2));
      const z=Math.min((wide?1740:923)/(r-l+70),((zoneBot-zoneTop)/u-(wide?58:84))/(b-t+74),wide?1.65:1.48);
      return [(l+r)/2,(t+b)/2,z*(tilt?.95:1)];
    }
    function aim(list,id) {
      if(!id || id==='all')return frame(list);
      const focus=cards.get(id);
      // On a phone there is room above the focus for its nearest premise.
      const near=list.filter(p=>p!==focus && Math.abs(p.x-focus.x)<80 && Math.abs(p.y-focus.y)<520);
      return frame(!wide && near.length?[focus,near[0]]:[focus]);
    }
    const last=aim(all,fresh.length?S.aim:S.oldAim);
    const previous=all.filter(p=>p.start<0);
    // The renderer skips the first 0.7 s of the opener. Compose simultaneous
    // arrivals together so that the cover shows both the question and its print.
    const opening=previous.length?[]:all.filter(p=>p.start<=.25);
    const first=previous.length?aim(previous,S.oldAim):frame(opening.length?opening:[all[0]]);
    if(!previous.length)first[2]*=.84;
    // Move toward the named item, easing from the preceding camera pose, then
    // widen to the requested resting composition. No frame-to-frame integration.
    function camera(t) {
      if(t>=dur-.08)return last;
      let pose=first;
      const pan=(goal,q)=>{pose=pose.map((v,i)=>lerp(v,goal[i],q));};
      for(const cue of cues) {
        const target=frame(opening.length && cue.start<=.25?opening:cue.target);
        const q=smooth((t-Math.max(0,cue.start-.16/SPD))/(.74/SPD));
        pan(target,q);
      }
      const pull=Math.min(dur*.65,cues.at(-1).start+.45/SPD);
      pan(last,smooth((t-pull)/Math.max(.001,dur-.09-pull)));
      return pose;
    }
    return (t,index,offset,heading)=>{
      const [x,y,z]=fresh.length?camera(t):last;
      c.save();c.translate(offset,0);
      c.beginPath();c.rect(-margin*rw,-margin*rh,rw*(1+2*margin),rh*(1+2*margin));c.clip();
      c.save();c.translate(rw/2,(zoneTop+zoneBot)/u/2+(wide?40:48));
      c.scale(z,z);c.translate(-x,-y);
      c.save();
      if(glass) {
        // A distant, defocused office moves less than the evidence on the pane.
        c.translate(x*.88-(index%4)*73,y*.89-(index%4)*67);
        c.scale(3.85/z,3.85/z);
        c.translate(-512,-512);
      } else c.translate(index*93,index*133);
      box(-6000,-6000,12000,12000,surface);c.restore();
      // Let peripheral cards drop away when the lens closes on one card.
      function opacity(p) {
        const edgeX=rw*.5-Math.abs(p.x-x)*z,edgeY=(zoneBot-zoneTop)/u*.5-Math.abs(p.y-y)*z;
        return smooth((edgeX+p.w*z*.02)/(p.w*z*.42))*smooth((edgeY+p.h*z*.24)/(p.h*z*.52));
      }
      for(const p of all){c.globalAlpha=opacity(p);piece(p,t);}
      for(const {it,start} of effects){
        const q=phase(t,start,it.kind==='stamp'?.43:.57);
        if(it.kind==='link'){
          const a=cards.get(it.from),b=cards.get(it.to);
          c.globalAlpha=Math.min(opacity(a),opacity(b));link(a,b,it,q);
        } else {
          const target=cards.get(it.target);c.globalAlpha=opacity(target);mark(target,it,q);
        }
      }
      c.restore();
      if(heading){
        const ht=wide?65:78, left=wide?76:69, top=zoneTop/u-(wide?40:74);
        const length=Math.min(rw-left*2-115,heading.length*ht*.61+58);
        c.save();c.translate(left,top);c.rotate(-.018);
        tape(115+length/2,ht/2,length+16,ht,-.006);
        box(0,0,114,ht,accent);
        word(String(index).padStart(2,'0'),57,ht*.46,ht*.68,96,accentInk,numerals);
        word(heading,118+length/2,ht*.47,ht*.62,length-30,ink,hand);c.restore();
      }
      c.restore();
    };
  }
  const outgoing=S.departing?stage(S.previous,[]):null;
  const current=stage(outgoing?[]:S.previous||[],S.items);
  const blur=outgoing && S.move==='whip' ? make(plane.width,plane.height) : null;
  return t=>{
    c.setTransform(u,0,0,u,W*margin,H*margin);
    c.lineCap='round';c.lineJoin='round';
    // Extend the tilted plane beyond the edges of the lens.
    c.clearRect(-rw,-rh,rw*3,rh*3);
    const whip=S.move==='whip',p=outgoing?smooth(t/Math.min(dur*.38,(whip?.42:.76)/SPD)):1;
    if(p<1)outgoing(t,S.boardIndex-1,-p*rw*(1+2*margin),S.oldHeading);
    if(p>0)current(t,S.boardIndex,(1-p)*rw*(1+2*margin),S.heading);
    // Integrate horizontal motion over a short shutter interval.
    if(blur && p>0 && p<1) {
      const spread=u*93*Math.sin(p*Math.PI);
      blur.clearRect(0,0,plane.width,plane.height);
      blur.drawImage(plane,0,0);
      c.save();c.resetTransform();
      for(let i=1;i<=24;i++){
        c.globalAlpha=1/(i+1);
        c.drawImage(blur.canvas,(i%2?1:-1)*Math.ceil(i/2)*spread/12,0);
      }
      c.restore();
    }
  };
});
