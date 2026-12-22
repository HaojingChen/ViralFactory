MG.register({
  "name": "waffle",
  "zh": "百格图",
  "purpose": "Light one square per percentage point, including partial squares.",
  "reveal": "value",
  "settle": 1.4,
  "fields": {
    "title": {"type": "string", "max": 14},
    "value": {"type": "number", "min": 0, "max": 100, "note": "percent"},
    "label": {"type": "string", "max": 16},
    "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
  },
  "example": {
    "id": "s01",
    "layout": "waffle",
    "line": "一百块试验田里，有六十八块已经发芽。",
    "title": "试验田发芽率",
    "value": 68,
    "label": "每格代表一块田"
  }
}, ({ S, wide, a, fg, mix, light, soft, group, rect, text, count, wrap, enter, tween, at, ease, clamp }) => {
  const step = wide ? 60 : 71, left = wide ? 65 : 95, top = wide ? 20 : 169;
  const x = wide ? 786 : 450, start = at(0), cells = group(), lit = group();
  const head = group(), num = group(), note = group(), anchor = wide ? 'start' : 'middle';
  const marks = [];
  for (let i=0;i<100;i++) {
    const cx = left+(i%10+.5)*step, cy = top+(Math.floor(i/10)+.5)*step;
    const width = step*.83, x = cx-width/2, y = cy-width/2;
    rect(cells,x,y,width,width,mix(fg,light ? 37 : 27),7);
    marks.push(rect(lit,x,y,0,width,a,7));
  }
  enter(cells,0,0,19);
  tween(start,1.29,q=>marks.forEach((m,i)=>{
    m.setAttribute('width',step*.83*clamp(S.value*ease(q)-i));
  }));
  text(head,S.title,x,wide ? 128 : 65,wide ? 91 : 95,wide ? 793 : 872,fg,anchor);
  count(num,S.value,x,wide ? 323 : 989,wide ? 208 : 166,wide ? 803 : 862,start,1.29,a,'%',anchor);
  const lines = wide ? wrap(S.label,10) : [S.label];
  lines.forEach((v,i)=>text(note,v,x,wide ? 519+(i-(lines.length-1)/2)*78 : 1147,wide ? 66 : 64,
    wide ? 804 : 874,soft,anchor));
  enter(head,0,0,-32);
  enter(num,start);
  enter(note,start+.39);
});
