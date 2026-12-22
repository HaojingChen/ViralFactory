MG.register({
  "name": "pyramid",
  "zh": "金字塔",
  "purpose": "Build a hierarchy from the base up. Each level has a short description.",
  "reveal": "items",
  "settle": 0.68,
  "fields": {
    "title": {"type": "string", "max": 14},
    "items": {
      "type": "array",
      "min": 3,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 6},
          "text": {"type": "string", "max": 10},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "pyramid",
    "line": "从观察开始，经过提问和实验，再形成结论。",
    "title": "探究的四个层次",
    "items": [
      {"label": "观察", "text": "记录现象"},
      {"label": "提问", "text": "找出疑点"},
      {"label": "实验", "text": "检验假设"},
      {"label": "结论", "text": "解释结果"}
    ]
  }
}, ({ S, wide, w, a, fg, bg, on, mix, line, title, group, path, dot, text, enter, trace, tween, ease, at }) => {
  title(S.title);
  const n = S.items.length, cx = wide ? 450 : 243;
  const base = wide ? 626 : 1172, step = (wide ? 508 : 1015)/n;
  const radius = wide ? 440 : 233;
  S.items.forEach(({label,text:detail},i)=>{
    const t = at(i), layer = group(), tag = group();
    const r = radius*(n-i)/n, top = r-radius/n, y = base-i*step;
    const last = i===n-1, cy = y-step*(last ? .33 : .5);
    const c = last ? a : mix(a,30+55*i/(n-1));
    path(layer,`M${cx-r} ${y}L${cx-top} ${y-step}H${cx+top}L${cx+r} ${y}Z`,bg,8,c);
    tween(t,.57,q=>{
      const k = ease(q);
      layer.setAttribute('opacity',k);
      layer.setAttribute('transform',`translate(0 ${y*(1-k)}) scale(1 ${k})`);
    });
    const end = wide ? 923 : 484;
    const from = cx+r-(y-cy)*radius/(n*step)+17;
    trace(path(tag,`M${from} ${cy}H${end}`,line,4),t,.46);
    dot(tag,end,cy,34,last ? a : bg,{stroke:a,'stroke-width':4});
    text(tag,i+1,end,cy,44,53,last ? on : a,'middle','fn');
    if (wide) {
      text(tag,label,980,cy,60,239,last ? a : fg,'start');
      text(tag,detail,1584,cy,49,339,fg,'end');
    } else {
      text(tag,label,537,cy-39,69,354,last ? a : fg,'start');
      text(tag,detail,537,cy+44,50,354,fg,'start','fb',600);
    }
    enter(tag,t,30,0);
  });
});
