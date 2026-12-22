MG.register({
  "name": "beforeafter",
  "zh": "前后对比",
  "purpose": "Wipe from the first reading to a split view. Optional photos fill each side.",
  "reveal": "items",
  "settle": 0.96,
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
          "image": {"type": "string", "max": 200, "optional": true, "note": "local photo path"},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "beforeafter",
    "line": "改造前，穿过街区要走十八分钟，改造后只要六分钟。",
    "title": "步行到车站",
    "unit": "分钟",
    "items": [{"label": "改造前", "value": 18}, {"label": "改造后", "value": 6}]
  }
}, ({ S, wide, w, h, a, fg, bg, mix, line, title, svg, sv, group, path, rect, dot, text, count, enter, at, tween, ease }) => {
  title(S.title);
  const mid = w/2, top = wide ? 132 : 167, bottom = h-25, height = bottom-top;
  const max = Math.max(1,...S.items.map(d=>d.value));
  const board = group(), defs = sv('defs',{},svg);
  const cut = sv('clipPath',{id:'after-mask'},defs);
  const mask = rect(cut,w,top,0,height,fg);
  S.items.forEach(({label,value,image},i)=>{
    const side = group(board), c = i ? a : fg, start = at(i);
    const x = i*mid+mid/2, y = top+height/2;
    if (i) side.setAttribute('clip-path','url(#after-mask)');
    rect(side,0,top,w,height,i ? mix(a,15) : mix(fg,8));
    if (image) {
      sv('image',{href:image,x:0,y:top,width:w,height,preserveAspectRatio:'xMidYMid slice'},side);
      rect(side,0,top,w,height,bg,0,{opacity:.65});
    }
    const content = group(side), tag = group(content);
    const span = mid-(wide ? 170 : 105);
    text(tag,label,x,y-(wide ? 154 : 326),wide ? 71 : 70,span+26);
    count(tag,value,x,y-(wide ? 12 : 82),wide ? 157 : 144,span+(wide ? 34 : 0),start,.84,c);
    text(tag,S.unit,x,y+(wide ? 110 : 68),wide ? 51 : 64,span,fg);
    const by = y+(wide ? 176 : 247), bh = wide ? 25 : 64;
    rect(tag,x-span/2,by,span,bh,line,5);
    const fill = rect(tag,x-span/2,by,0,bh,c,5);
    tween(start,.84,q=>fill.setAttribute('width',span*value/max*ease(q)));
    if (!i) tween(at(1),.89,q=>content.setAttribute('transform',`translate(${mid/2*(1-ease(q))} 0)`));
    enter(tag,start,0,36);
  });
  enter(board,0,0,24);
  const slider = group(board), cy = top+height/2;
  path(slider,`M0 ${top}V${bottom}`,a,9);
  dot(slider,0,cy,wide ? 58 : 45,bg,{stroke:a,'stroke-width':7});
  path(slider,`M-8 ${cy-13}l-13 13 13 13M8 ${cy-13}l13 13 -13 13`,a,7);
  tween(at(1),.89,q=>{
    const k = ease(q), x = w-mid*k;
    mask.setAttribute('x',x);
    mask.setAttribute('width',w-x);
    slider.setAttribute('transform',`translate(${x} 0)`);
    slider.setAttribute('opacity',Math.min(1,q*8));
  });
});
