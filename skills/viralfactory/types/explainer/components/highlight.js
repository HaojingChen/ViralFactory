MG.register({
  "name": "highlight",
  "zh": "划重点",
  "purpose": "Sweep a marker or underline across each phrase as it is spoken.",
  "reveal": "items",
  "settle": 0.7,
  "fields": {
    "title": {"type": "string", "max": 12},
    "items": {
      "type": "array",
      "min": 2,
      "max": 4,
      "of": {
        "type": "object",
        "fields": {
          "text": {"type": "string", "max": 14},
          "underline": {"type": "boolean", "optional": true},
          "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "highlight",
    "line": "潮水退去后，礁石露出水面，小鱼留在水洼里。",
    "title": "观察潮间带",
    "items": [{"text": "潮水退去后，", "underline": false}, {"text": "礁石露出水面，", "underline": true}, {"text": "小鱼留在水洼里。", "underline": false}]
  }
}, ({ S, wide, w, h, fg, a, on, line, group, rect, path, text, wrap, at, tween, ease, enter, trace, afterFit }) => {
  const head = group(), left = wide ? 589 : 29, top = wide ? 0 : 219;
  const gap = (h-top)/S.items.length, size = Math.min(gap*.61,wide ? 103 : 94);
  const rows = wrap(S.title,wide ? 5 : 12);
  rows.forEach((v,i)=>text(head,v,wide ? 234 : 450,(wide ? 317 : 89)+(i-(rows.length-1)/2)*119,103,wide ? 455 : 862));
  path(head,wide ? 'M511 30V610' : 'M22 195H878',line,5);
  enter(head);
  S.items.forEach(({text:phrase,underline},i)=>{
    const g = group(), cy = top+gap*(i+.5), t = at(i);
    const node = text(g,phrase,left+19,cy,size,w-left-68,fg,'start');
    const mark = rect(g,left,cy+(underline ? .64 : -.65)*size,0,underline ? 13 : size*1.36,a,8);
    const copy = text(g,phrase,left+19,cy,size,w-left-68,underline ? fg : on,'start');
    let width;
    afterFit(()=>{ width = node.getComputedTextLength()+38; });
    tween(t,.59,q=>{
      const fraction = ease(q);
      mark.setAttribute('width',fraction*width);
      copy.style.clipPath = `inset(0 ${100*(1-fraction)}% 0 0) fill-box`;
    });
    enter(g,.04+i*.075,0,23);
  });
});
