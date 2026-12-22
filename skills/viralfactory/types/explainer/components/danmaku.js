MG.register({
  "name": "danmaku",
  "zh": "弹幕",
  "purpose": "Slide rows of comments across the backdrop and pause in formation.",
  "reveal": "items",
  "settle": 1.05,
  "fields": {
    "items": {
      "type": "array",
      "min": 4,
      "max": 8,
      "of": {
        "type": "object",
        "fields": {
          "text": {"type": "string", "max": 10},
          "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "danmaku",
    "line": "快看，出发了！风好大，跟上队伍，到山顶啦！",
    "items": [{"text": "快看！"}, {"text": "出发了"}, {"text": "风好大"}, {"text": "跟上队伍"}, {"text": "快到了吗？"}, {"text": "到山顶啦！"}]
  }
}, ({ S, wide, w, h, fg, a, on, panel, line, group, dot, rect, text, at, tween }) => {
  const n = S.items.length, lanes = wide ? Math.ceil(n/2) : n, gap = h/lanes;
  S.items.forEach(({text:comment},i)=>{
    const g = group(), row = i%lanes, bright = i%4===1 || i===n-1;
    const fs = wide ? 68 : Math.min(87,gap*.5), height = Math.min(gap*.81,fs*1.88);
    const width = Math.min(wide ? 735 : 836,Math.max(345,Array.from(comment).length*fs+134));
    const y = gap*(row+.5), margin = (wide ? 781 : w)-width;
    const offset = [.12,.83,.32,.71,.14,.6,.36,.93][i]*margin;
    const x = (wide && i>=lanes ? 819 : 0)+offset;
    rect(g,0,-height/2,width,height,bright ? a : panel,height/2,{stroke:bright ? a : line,'stroke-width':4});
    dot(g,55,0,14,bright ? on : a);
    text(g,comment,width/2+21,0,fs,width-124,bright ? on : fg);
    tween(at(i),.98,q=>{
      const d = (1-q)**2;
      g.setAttribute('transform',`translate(${x+(w+220-x)*d} ${y})`);
      g.setAttribute('opacity',Math.min(1,q*4));
    });
  });
});
