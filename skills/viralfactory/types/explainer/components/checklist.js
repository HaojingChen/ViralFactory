MG.register({
  "name": "checklist",
  "zh": "打勾清单",
  "purpose": "Check off completed tasks and cross out missing ones.",
  "reveal": "items",
  "settle": 0.75,
  "fields": {
    "title": {"type": "string", "max": 12},
    "items": {
      "type": "array",
      "min": 2,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 12},
          "done": {"type": "boolean"},
          "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "checklist",
    "line": "出发前，带了水壶和手电，忘了雨衣，还带了地图。",
    "title": "出发前检查",
    "items": [{"label": "水壶", "done": true}, {"label": "手电", "done": true}, {"label": "雨衣", "done": false}, {"label": "地图", "done": true}]
  }
}, ({ S, wide, w, h, a, fg, line, panel, on, group, text, path, rect, dot, wrap, tween, at, enter, trace }) => {
  const head = group(), cx = wide ? 324 : 450, cy = wide ? 245 : 88;
  const rows = wrap(S.title,wide ? 5 : 12);
  rows.forEach((v,i)=>text(head,v,cx,cy+(i-(rows.length-1)/2)*112,101,wide ? 605 : 875));
  const x = wide ? 729 : 13, top = wide ? 0 : 244, n = S.items.length;
  const gap = (h-top)/n, bh = Math.min(gap*.85,wide ? 172 : 262);
  enter(head);
  S.items.forEach(({label,done},i)=>{
    const g = group(), t = at(i), y = top+gap*(i+.5), r = Math.min(51,bh*.33);
    const px = (wide ? 88 : 58)+i*(wide ? 472 : 784)/n, py = wide ? 438 : 188;
    const bar = rect(head,px,py,(wide ? 472 : 784)/n-12,21,line,9);
    rect(g,x,y-bh/2,w-x-13,bh,panel,26);
    const bx = x+bh*.23+r;
    rect(g,bx-r,y-r,2*r,2*r,done ? a : 'none',r*.32,{stroke:done ? a : fg,'stroke-width':6});
    const mark = group(g);
    mark.setAttribute('transform',`translate(${bx} ${y}) scale(${r/50})`);
    if (done) trace(path(mark,'M-28 0l19 20 38 -44',on,12),t+.16,.4);
    else ['M-22 -22l44 44','M22 -22l-44 44'].forEach((d,j)=>trace(path(mark,d,fg,11),t+.15+j*.16,.24));
    const tx = bx+r+44;
    text(g,label,tx,y,wide ? 65 : 79,w-tx-51,fg,'start');
    tween(t+.18,.41,q=>bar.setAttribute('fill',q>.4 ? done ? a : fg : line));
    enter(g,t,43,0);
  });
});
