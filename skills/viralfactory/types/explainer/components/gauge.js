MG.register({
  "name": "gauge",
  "zh": "仪表盘",
  "purpose": "Swing a needle across three equal bands from 0 to 100.",
  "reveal": "value",
  "settle": 1.25,
  "fields": {
    "title": {"type": "string", "max": 14},
    "value": {"type": "number", "min": 0, "max": 100, "note": "percent"},
    "label": {"type": "string", "max": 12},
    "reverse": {"type": "boolean", "optional": true, "note": "green at zero and red at 100"},
    "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
  },
  "example": {
    "id": "s01",
    "layout": "gauge",
    "line": "蓄水池已蓄满百分之七十八，水量充足。",
    "title": "蓄水池水位",
    "value": 78,
    "label": "水量充足"
  }
}, ({ S, wide, light, D, a, fg, bg, soft, group, path, dot, text, count, enter, trace, at, tween, ease }) => {
  const cx = wide ? 428 : 450, cy = wide ? 429 : 616, r = wide ? 338 : 364;
  const start = at(0), dial = group(), head = group(), readout = group();
  // These are signal colors, with a darker set for bright backgrounds.
  const bright = light || D.style==='bold';
  const bands = bright ? ['#c7283e','#b97604','#00805a'] : ['#ff656d','#ffce54','#46d7a5'];
  if (S.reverse) bands.reverse();
  const xy = (v,radius)=>{
    const theta = (v/100-.5)*Math.PI*1.23;
    return [cx+radius*Math.sin(theta),cy-radius*Math.cos(theta)];
  };
  bands.forEach((c,i)=>{
    const p = xy(i*100/3+.56,r), q = xy((i+1)*100/3-.56,r);
    trace(path(dial,`M${p}A${r} ${r} 0 0 1 ${q}`,c,wide ? 58 : 67,'none',{'stroke-linecap':'butt'}),.08*i,.53);
  });
  for (let i=0;i<=40;i++) {
    const major = i%5===0;
    path(dial,`M${xy(i*2.5,r-53)}L${xy(i*2.5,r-(major ? 86 : 67))}`,major ? fg : soft,major ? 6 : 3);
  }
  for (const v of [0,100]) {
    const [x,y] = xy(v,r-92);
    text(dial,v,x,y+57,wide ? 45 : 51,106,soft,'middle','fn');
  }
  enter(dial,0,0,24);
  const pin = group();
  path(pin,`M-17 36L0 ${-r+14}L17 36Z`,fg,4,fg);
  dot(pin,0,0,47,fg);
  dot(pin,0,0,27,bg);
  dot(pin,0,0,14,a);
  tween(start,1.13,q=>{
    const k = ease(q), angle = (S.value*k/100-.5)*221.4;
    pin.setAttribute('transform',`translate(${cx} ${cy}) rotate(${angle})`);
    pin.setAttribute('opacity',Math.min(1,q*8));
  });
  const x = wide ? 1202 : cx;
  text(head,S.title,x,wide ? 121 : 84,wide ? 85 : 99,wide ? 775 : 875);
  enter(head,0,0,-42);
  count(readout,S.value,x,wide ? 318 : 949,wide ? 206 : 199,wide ? 740 : 860,start,1.13,a,'%');
  text(readout,S.label,x,wide ? 529 : 1136,wide ? 69 : 77,wide ? 740 : 870,fg);
  enter(readout,start,0,24);
});
