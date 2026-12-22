MG.register({
  "name": "mindmap",
  "zh": "思维导图",
  "purpose": "Grow labelled branches out from a central idea.",
  "reveal": "items",
  "settle": 0.78,
  "fields": {
    "center": {"type": "string", "max": 8},
    "items": {
      "type": "array",
      "min": 3,
      "max": 6,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 7},
          "text": {"type": "string", "max": 9},
          "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "mindmap",
    "line": "露营要考虑营地、装备、食物和天气。",
    "center": "周末露营",
    "items": [{"label": "营地", "text": "林间空地"}, {"label": "装备", "text": "双层帐篷"}, {"label": "食物", "text": "便携干粮"}, {"label": "天气", "text": "夜间降温"}]
  }
}, ({ S, wide, w, h, a, b, on, panel, group, rect, path, text, at, trace, enter, wrap }) => {
  const x = w/2, y = h/2, wires = group(), n = S.items.length;
  const hub = group(), hw = wide ? 400 : 640;
  rect(hub,x-hw/2,y-111,hw,222,a,52);
  const rows = wrap(S.center,wide ? 4 : 6);
  rows.forEach((v,j)=>text(hub,v,x,y+(j-(rows.length-1)/2)*88,79,hw-40,on));
  enter(hub,0,0,-25);
  S.items.forEach(({label,text:note},i)=>{
    const side = i%2 ? 1 : -1, idx = Math.floor(i/2);
    const count = side>0 ? Math.floor(n/2) : Math.ceil(n/2);
    const bw = wide ? 443 : Math.min(574,900/count-24), bh = wide ? 174 : count===3 ? 322 : 280;
    const offset = idx-(count-1)/2;
    const cx = x+(wide ? side*557 : offset*900/count);
    const cy = y+(wide ? offset*(count===2 ? 340 : 209) : side*425);
    const t = at(i), c = side>0 ? b : a;
    const d = wide ? `M${x} ${y}C${cx} ${y} ${x} ${cy} ${cx} ${cy}`
      : `M${x} ${y}C${x} ${y+side*286} ${cx} ${y+side*119} ${cx} ${cy}`;
    trace(path(wires,d,c,8),t,.53);
    const g = group();
    rect(g,cx-bw/2,cy-bh/2,bw,bh,panel,27,{stroke:c,'stroke-width':4});
    const headings = !wide && count===3 ? wrap(label,5) : [label];
    headings.forEach((v,j)=>text(g,v,cx,cy-bh*.21+(j-(headings.length-1)/2)*68,
      wide ? 63 : 71,bw-32,c));
    const lines = wrap(note,wide ? 9 : 6);
    lines.forEach((v,j)=>text(g,v,cx,cy+bh*.21+(j-(lines.length-1)/2)*54,wide ? 43 : 47,bw-33));
    enter(g,t+.21,wide ? -side*43 : 0,wide ? 0 : -side*34);
  });
});
