MG.register({
  "name": "iconarray",
  "zh": "人形图",
  "purpose": "Highlight a share of 20 people symbols and count the represented population.",
  "reveal": "value",
  "settle": 1.45,
  "fields": {
    "title": {"type": "string", "max": 14},
    "value": {
      "type": "number",
      "min": 0,
      "max": 20,
      "note": "number of lit symbols out of 20, fractions allowed"
    },
    "each": {"type": "number", "min": 1, "max": 9999, "note": "people per symbol"},
    "unit": {"type": "string", "max": 3},
    "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
  },
  "example": {
    "id": "s01",
    "layout": "iconarray",
    "line": "每个人形代表十人，有一百四十名读者选择了夜场。",
    "title": "夜场读者占比",
    "value": 14,
    "each": 10,
    "unit": "人"
  }
}, ({ S, wide, w, svg, sv, fg, a, mix, light, soft, title, group, path, dot, rect, text, count, enter, at, ease, tween, clamp }) => {
  const start = at(0), key = group(), num = group(), array = group();
  const cols = wide ? 10 : 5, dx = wide ? 155 : 173, dy = wide ? 164 : 192;
  const firstY = wide ? 225 : 259, size = wide ? 1.06 : 1.24;
  title(S.title);
  function person(parent,x,y,scale,color) {
    const g = group(parent);
    g.setAttribute('transform',`translate(${x} ${y}) scale(${scale})`);
    dot(g,0,-45,17,color);
    path(g,'M-35 7V-6Q-35 -22 -19 -22H19Q35 -22 35 -6V7H25V-4H21V57Q13 67 5 57V17H-5V57Q-13 67 -21 57V-4H-25V7Z',color,4,color);
    return g;
  }
  const defs = sv('defs',{},svg);
  const fills = Array.from({length:20},(_,i)=>{
    const x = w/2+(i%cols-(cols-1)/2)*dx, y = firstY+Math.floor(i/cols)*dy;
    person(array,x,y,size,mix(fg,light ? 39 : 29));
    const id = 'lit-'+i, mask = sv('clipPath',{id},defs);
    const cut = rect(mask,-44,-70,0,140,fg);
    person(array,x,y,size,a).setAttribute('clip-path','url(#'+id+')');
    return cut;
  });
  enter(array,0,0,18);
  tween(start,1.36,q=>fills.forEach((r,i)=>r.setAttribute('width',88*clamp(S.value*ease(q)-i))));
  const y = wide ? 556 : 1100;
  person(key,wide ? 62 : 48,y,wide ? .73 : .66,soft);
  text(key,'= '+S.each+S.unit,wide ? 128 : 99,y,wide ? 68 : 56,wide ? 564 : 319,soft,'start');
  count(num,S.value*S.each,w-19,y,wide ? 118 : 111,wide ? 783 : 440,start,1.36,a,S.unit,'end');
  enter(key,0,0,30);
  enter(num,start,0,24);
});
