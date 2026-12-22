MG.register({
  "name": "flow",
  "zh": "流程分支",
  "purpose": "Walk through a process, optionally splitting the final step into two outcomes.",
  "reveal": "items",
  "settle": 0.65,
  "fields": {
    "title": {"type": "string", "max": 16},
    "items": {
      "type": "array",
      "min": 2,
      "max": 5,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 9},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    },
    "branch": {"type": "string", "max": 9, "optional": true, "note": "alternative to last item"}
  },
  "example": {
    "id": "s01",
    "layout": "flow",
    "line": "包裹先扫描，再分拣，最后送到家或自提。",
    "title": "包裹怎么到你手里",
    "items": [{"label": "扫描"}, {"label": "分拣"}, {"label": "送到家"}],
    "branch": "自提"
  }
}, ({ S, wide, w, a, fg, on, panel, line, title, group, path, rect, dot, text, enter, at, trace, wrap }) => {
  title(S.title);
  const links = group(), n = S.items.length, branch = S.branch;
  const step = (wide ? 1620 : 1070)/n;
  const bw = wide ? Math.min(445,step-97) : 815;
  const bh = wide ? 182 : Math.min(277,step-84);
  function node(label,i,alt=false) {
    const last = i===n-1, split = branch && last;
    const width = split && !wide ? 420 : bw;
    const x = wide ? step*(i+.5)-10 : split ? alt ? 681 : 219 : w/2;
    const y = wide ? split ? alt ? 515 : 246 : 376 : 130+step*(i+.5);
    const t = at(i), g = group();
    if (i) {
      const gap = wide ? step-bw : step-bh;
      const x0 = wide ? x-bw/2-gap : w/2, y0 = wide ? 376 : y-bh/2-gap;
      const tipX = wide ? x-bw/2-14 : x, tipY = wide ? y : y-bh/2-10;
      const d = wide ? `M${x0} ${y0}h${gap*.42}V${y}H${tipX}` : `M${x0} ${y0}v${gap*.39}H${x}V${tipY}`;
      trace(path(links,d,a,8),t,.38);
      const head = group(links);
      path(head,`M${tipX} ${tipY}`+(wide ? 'l-23 -14v28Z' : 'l-14 -23h28Z'),a,5,a);
      enter(head,t+.19,0,0,.18);
    }
    const left = x-width/2, top = y-bh/2, fill = last && !alt ? a : panel;
    rect(g,left,top,width,bh,fill,24,{stroke:last ? a : line,'stroke-width':4});
    const hue = last && !alt ? on : fg;
    if (wide) {
      rect(g,x-49,top-23,98,47,a,19);
      text(g,String(i+1).padStart(2,'0')+(split ? alt ? 'B' : 'A' : ''),x,top,33,82,on);
      const lines = wrap(label,5);
      lines.forEach((v,j)=>text(g,v,x,y+9+(j-(lines.length-1)/2)*61,54,width-28,hue));
    } else {
      dot(g,left+65,y,split ? 40 : 52,last && !alt ? on : a);
      text(g,i+1,left+65,y,split ? 46 : 62,75,last && !alt ? a : on);
      const lines = split ? wrap(label,4) : [label];
      const size = split ? Math.min(75,(bh-14)/(1.19*lines.length)) : 90;
      lines.forEach((v,j)=>text(g,v,x+55,y+(j-(lines.length-1)/2)*size*1.12,size,width-149,hue));
    }
    enter(g,t+(i ? .19 : 0),wide ? -36 : 0,wide ? 0 : -38,.4);
  }
  S.items.forEach((v,i)=>node(v.label,i));
  if (branch) node(branch,n-1,true);
});
