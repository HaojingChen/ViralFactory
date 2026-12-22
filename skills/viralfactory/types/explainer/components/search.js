MG.register({
  "name": "search",
  "zh": "搜索框",
  "purpose": "Type a query and reveal matching suggestions.",
  "reveal": "items",
  "settle": 0.65,
  "fields": {
    "query": {"type": "string", "max": 12},
    "items": {
      "type": "array",
      "min": 2,
      "max": 4,
      "of": {
        "type": "object",
        "fields": {
          "text": {"type": "string", "max": 15},
          "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "search",
    "line": "搜索观星地点，看看北坡草地、山顶平台和湖边营地。",
    "query": "观星地点",
    "items": [{"text": "北坡草地"}, {"text": "山顶平台"}, {"text": "湖边营地"}]
  }
}, ({ S, w, wide, a, fg, on, panel, line, group, path, dot, rect, text, at, tween, enter, trace, wrap }) => {
  const x = wide ? 125 : 14, width = w-2*x, cy = wide ? 91 : 141;
  const box = group(), chars = Array.from(S.query), end = Math.min(.82,Math.max(.32,at(0)));
  rect(box,x,cy-(wide ? 81 : 112),width,wide ? 162 : 224,panel,48,{stroke:a,'stroke-width':6});
  dot(box,x+92,cy-11,35,'none',{stroke:a,'stroke-width':12});
  path(box,`M${x+118} ${cy+16}l29 29`,a,13);
  const label = text(box,S.query,x+191,cy,wide ? 88 : 83,width-270,fg,'start');
  const cursor = rect(box,0,cy-42,7,84,a,3);
  tween(0,end,q=>{
    label.textContent = chars.slice(0,Math.ceil(chars.length*q)).join('');
    cursor.setAttribute('x',x+202+label.getComputedTextLength());
    cursor.setAttribute('opacity',q===1 ? 0 : 1);
  });
  enter(box,0,0,-28);
  const start = wide ? 205 : 302, gap = (wide ? 434 : 879)/S.items.length;
  S.items.forEach((row,i)=>{
    const y = start+gap*(i+.5), g = group(), t = Math.max(end*.8,at(i));
    const cx = x+79;
    dot(g,cx,y,wide ? 31 : 42,i ? panel : a);
    text(g,i+1,cx,y,wide ? 39 : 51,58,i ? fg : on);
    const lines = wide ? [row.text] : wrap(row.text,10);
    lines.forEach((v,j)=>text(g,v,x+163,y+(j-(lines.length-1)/2)*84,
      wide ? 66 : 79,width-277,i ? fg : a,'start'));
    path(g,`M${x+width-91} ${y+19}l41 -41m-37 0h37v37`,i ? fg : a,7);
    if (i) trace(path(g,`M${x+28} ${y-gap/2}h${width-56}`,line,3),t);
    enter(g,t,0,37);
  });
});
