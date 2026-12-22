MG.register({
  "name": "callout",
  "zh": "图片标注",
  "purpose": "Circle a detail at source image coordinates and draw a leader to its caption.",
  "reveal": "label",
  "settle": 1.2,
  "fields": {
    "image": {"type": "string", "max": 256},
    "x": {"type": "number", "min": 0, "max": 1, "note": "share of source image from top left"},
    "y": {"type": "number", "min": 0, "max": 1, "note": "share of source image from top left"},
    "label": {"type": "string", "max": 8},
    "text": {"type": "string", "max": 18},
    "at": {"type": "number", "min": 0, "max": 86400, "note": "seconds into the shot", "optional": true}
  },
  "example": {
    "id": "s01",
    "layout": "callout",
    "line": "看这条腕，上面密密排着吸盘。",
    "image": "media/octopus.jpg",
    "x": 0.20,
    "y": 0.575,
    "label": "吸盘",
    "text": "沿着腕的内侧排列"
  }
}, ({ S, wide, a, bg, fg, on, panel, group, rect, path, dot, text, wrap, sv, img, afterFit, enter, trace, at }) => {
  const frame = group(), width = wide ? 822 : 872, height = wide ? 620 : 748;
  const x = 14, y = 8, t = at(0);
  const image = img(S.image,'',sv('foreignObject',{x,y,width,height},frame));
  Object.assign(image.style,{width:'100%',height:'100%',objectFit:'contain'});
  enter(frame,0,0,-26);
  const cx = wide ? 1258 : 450, cy = wide ? 212 : 907;
  const leader = group(), ring = group(), r = wide ? 66 : 75;
  const edge = path(leader,'',bg,15), stroke = path(leader,'',a,7);
  for (const [color,size] of [[bg,16],[a,8]]) {
    trace(dot(ring,0,0,r,'none',{stroke:color,'stroke-width':size}),t,.54);
  }
  // Resolve normalized coordinates against the uncropped image, including letterboxing.
  afterFit(()=>{
    const ratio = image.naturalWidth/image.naturalHeight;
    const ix = x+width/2+(S.x-.5)*Math.min(width,height*ratio);
    const iy = y+height/2+(S.y-.5)*Math.min(height,width/ratio);
    ring.setAttribute('transform',`translate(${ix} ${iy})`);
    const theta = Math.atan2(cy-iy,cx-ix);
    const d = `M${ix+r*Math.cos(theta)} ${iy+r*Math.sin(theta)}L${cx} ${cy}`;
    for (const line of [edge,stroke]) line.setAttribute('d',d);
  });
  for (const line of [edge,stroke]) trace(line,t+.27,.48);
  const copy = group(), bw = wide ? 611 : 762;
  rect(copy,cx-bw/2,cy-77,bw,154,a,26);
  text(copy,S.label,cx,cy,97,bw-46,on);
  const rows = wrap(S.text,wide ? 8 : 10);
  rows.forEach((v,i)=>text(copy,v,cx,(wide ? 425 : 1094)+(i-(rows.length-1)/2)*85,70,bw+18,fg));
  enter(copy,t+.57,0,26);
});
