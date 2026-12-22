MG.register({
  "name": "donut",
  "zh": "环形占比",
  "purpose": "Show one percentage of a whole.",
  "reveal": "value",
  "settle": 1.32,
  "fields": {
    "title": {"type": "string", "max": 16},
    "value": {"type": "number", "min": 0, "max": 100, "note": "percent"},
    "label": {"type": "string", "max": 22},
    "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
  },
  "example": {
    "id": "s01",
    "layout": "donut",
    "line": "每四次出行，有三次是骑车。",
    "title": "骑行占比",
    "value": 75,
    "label": "每四次出行就有三次骑车"
  }
}, ({ S, wide, fg, a, line, soft, bg, group, text, rect, dot, count, trace, enter, tween, ease, wrap, at }) => {
  const dial = group(), info = group(), note = group(), num = group();
  const cx = wide ? 385 : 450, cy = wide ? 320 : 580, r = wide ? 248 : 352;
  const start = at(0), share = S.value/100, thickness = wide ? 66 : 99;
  const point = (angle, rad) => [cx+Math.sin(angle)*rad, cy-Math.cos(angle)*rad];
  for (let i=0;i<60;i++) {
    const [x,y] = point(i*Math.PI/30, r+thickness/2+25);
    dot(dial,x,y,i%5 ? 2.5 : 6,i%5 ? line : soft);
  }
  dot(dial,cx,cy,r,'none',{stroke:line,'stroke-width':thickness});
  const ring = dot(dial,cx,cy,r,'none',{stroke:a,'stroke-width':thickness,transform:'rotate(-90 '+cx+' '+cy+')'});
  trace(ring,start,1.25,share);
  const pin = dot(dial,0,0,thickness*.23,bg,{stroke:fg,'stroke-width':5});
  tween(start,1.25,q=>{
    const [x,y] = point(share*ease(q)*2*Math.PI,r);
    pin.setAttribute('transform','translate('+x+' '+y+')');
    pin.setAttribute('opacity',share && q ? 1 : 0);
  });
  count(num,S.value,cx,cy,wide ? 157 : 221,r*(wide ? 1.54 : 1.53),start,1.25,fg,'%');
  enter(num,start);
  const x = wide ? 805 : 450, align = wide ? 'start' : 'middle';
  text(info,S.title,x,wide ? 211 : 67,wide ? 118 : 110,wide ? 780 : 884,fg,align);
  if (wide) rect(info,x,321,760,4,line);
  const lines = wrap(S.label,wide ? 11 : 11);
  lines.forEach((v,i)=>text(note,v,x,wide ? 422+i*83 : 1101+(i-(lines.length-1)/2)*88,wide ? 66 : 80,wide ? 770 : 880,a,align));
  enter(info,0,wide ? 52 : 0,-22);
  enter(note,start+.64);
});
