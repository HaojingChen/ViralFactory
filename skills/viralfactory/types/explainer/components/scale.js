MG.register({
  "name": "scale",
  "zh": "天平",
  "purpose": "Load two pans and tilt the beam toward the larger value.",
  "reveal": "items",
  "settle": 1.05,
  "fields": {
    "title": {"type": "string", "max": 14},
    "unit": {"type": "string", "max": 4},
    "items": {
      "type": "array",
      "min": 2,
      "max": 2,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 6},
          "value": {"type": "number", "min": 0, "max": 99999},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "scale",
    "line": "装好行李后，背包重三公斤，提包重五公斤。",
    "title": "行李有多重",
    "unit": "公斤",
    "items": [{"label": "背包", "value": 3}, {"label": "提包", "value": 5}]
  }
}, ({ S, wide, w, a, b, bg, fg, soft, mix, title, group, rect, dot, path, text, count, enter, trace, tween, at, ease }) => {
  title(S.title);
  const cx = w/2, y = wide ? 217 : 327, arm = wide ? 458 : 237;
  const drop = wide ? 200 : 330, base = wide ? 590 : 830, half = wide ? 208 : 192;
  const frame = group(), metal = mix(fg,67), pivot = group();
  path(frame,`M${cx-33} ${base}L${cx} ${y-39}L${cx+33} ${base}Z`,metal,9,metal);
  rect(frame,cx-(wide ? 184 : 161),base-10,wide ? 368 : 322,28,fg,14);
  enter(frame,0);
  const bar = path(frame,`M${-arm} 0H${arm}`,fg,19);
  dot(pivot,cx,y,42,bg,{stroke:fg,'stroke-width':10});
  dot(pivot,cx,y,19,a);
  enter(pivot,0);
  const weights = [0,0], max = Math.max(...S.items.map(d=>d.value))||1;
  const pans = S.items.map(({value,label},i)=>{
    const g = group(frame), load = group(g), sign = i ? 1 : -1;
    const t = at(i), c = i ? b : a, x = cx+sign*arm;
    dot(g,0,0,18,bg,{stroke:fg,'stroke-width':8});
    for (const side of [-1,1]) trace(path(g,`M0 12L${side*half} ${drop}`,soft,5),0,.46);
    path(g,`M${-half} ${drop}h${2*half}q-42 54 ${-half} 54t${-half} -54Z`,c,6,c);
    const size = (wide ? 66 : 100)*Math.sqrt(value/max);
    if (size) {
      const block = group(load);
      block.setAttribute('transform',`translate(0 ${drop-size-7})`);
      dot(block,0,-size*.72,size*.26,'none',{stroke:c,'stroke-width':size*.14});
      path(block,`M${-size*.54} ${-size*.43}h${1.08*size}l${size*.44} ${size*1.43}h${-size*1.96}Z`,c,4,c);
    }
    enter(load,t,0,-83,.56);
    const tag = group(), cy = wide ? 546 : 981;
    text(tag,label,x,cy,wide ? 51 : 65,wide ? 490 : 404,fg);
    count(tag,value,x,cy+(wide ? 64 : 123),wide ? 63 : 91,wide ? 499 : 408,t,.84,c,S.unit);
    enter(tag,t,0,26);
    tween(t,.95,q=>weights[i]=value/max*(ease(q)+.09*Math.sin(3*Math.PI*q)*(1-q)));
    return g;
  });
  return ()=>{
    const dy = (wide ? 47 : 105)*(weights[1]-weights[0]);
    const dx = Math.sqrt(arm*arm-dy*dy);
    bar.setAttribute('transform',`translate(${cx} ${y}) rotate(${Math.atan2(dy,dx)*180/Math.PI})`);
    pans.forEach((g,i)=>g.setAttribute('transform',`translate(${i ? dx+cx : cx-dx} ${i ? y+dy : y-dy})`));
  };
});
