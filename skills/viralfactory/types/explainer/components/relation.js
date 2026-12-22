MG.register({
  "name": "relation",
  "zh": "人物关系",
  "purpose": "Connect a central person to two to four people with labelled ties.",
  "reveal": "items",
  "settle": 0.65,
  "fields": {
    "title": {"type": "string", "max": 16},
    "center": {"type": "string", "max": 6},
    "items": {
      "type": "array",
      "min": 2,
      "max": 4,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 6},
          "text": {"type": "string", "max": 6, "note": "relationship"},
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "relation",
    "line": "林川的搭档是小夏，导师是周远，队友是阿森。",
    "title": "探险队的人物关系",
    "center": "林川",
    "items": [{"label": "小夏", "text": "搭档"}, {"label": "周远", "text": "导师"}, {"label": "阿森", "text": "队友"}]
  }
}, ({ S, wide, w, a, b, fg, bg, on, mix, title, group, path, rect, dot, text, enter, at, trace, tween, back }) => {
  title(S.title);
  const cx = w/2, cy = wide ? 357 : 627, n = S.items.length;
  const links = group(), nodes = group();
  function portrait(name,x,y,i,start) {
    const hub = i === 0, r = hub ? (wide ? 112 : 129) : (wide ? 78 : 106);
    const holder = group(nodes), g = group(holder), c = hub ? a : fg;
    holder.setAttribute('transform',`translate(${x} ${y})`);
    dot(g,0,0,r+8,bg,{stroke:c,'stroke-width':7});
    const bust = group(g);
    bust.setAttribute('transform','scale('+r/100+')');
    dot(bust,0,0,98,mix(hub ? a : b,hub ? 28 : 14));
    path(bust,'M-74 61Q-61 19 0 20Q61 19 74 61Q0 136 -74 61Z','none',0,c);
    dot(bust,0,-22,43,c);
    const hair = ['M-45 -24Q-54 -83 8 -76L49 -81L43 -38L18 -47Q12 -30 -45 -24',
      'M-43 -4Q-65 -78 0 -73Q57 -74 48 -6L25 -41L-26 -38Z',
      'M-41 -23Q-40 -82 5 -77Q47 -72 46 -30L21 -50Q-21 -19 -41 -23'][i%3];
    path(bust,hair,'none',0,hub ? mix(a,62,fg) : mix(b,70,fg));
    [-16,16].forEach(x=>dot(bust,x,-16,4.5,bg));
    path(bust,'M-10 0Q0 8 10 0',bg,4);
    const width = wide ? r*2.96 : hub ? 455 : 356;
    rect(g,-width/2,r*.76,width,wide ? 66 : 80,hub ? a : bg,22);
    text(g,name,0,r*.76+(wide ? 31 : 38),wide ? hub ? 55 : 52 : hub ? 70 : 64,width-22,hub ? on : fg);
    tween(start,.44,q=>{g.setAttribute('opacity',Math.min(1,q*4));g.setAttribute('transform','scale('+(0.68+.32*back(q))+')');});
  }
  portrait(S.center,cx,cy,0,0);
  S.items.forEach(({label,text:tie},i)=>{
    const right = i%2, last = n===3 && i===2, low = i>=2;
    let x, y;
    if (wide) {
      x = right ? 1370 : 230;
      y = n===2 || (right && n===3) ? cy : low ? 493 : 219;
    } else {
      x = last || n===2 ? cx : right ? 713 : 187;
      y = (n===2 ? right : low) ? 1030 : 218;
    }
    const t = at(i), c = right ? b : a;
    const route = wide ? `M${cx} ${cy}L${x} ${y}` : `M${cx} ${cy}Q${x} ${cy} ${x} ${y}`;
    trace(path(links,route,c,wide ? 7 : 10),t,.5);
    const below = y>cy;
    const mx = wide ? (cx+x)/2 : x===cx ? cx : x+(right ? -20 : 20);
    const my = wide ? (cy+y)/2 : below ? 858 : 442;
    const tw = wide ? 228 : 341;
    const tag = group(links);
    rect(tag,mx-tw/2,my-(wide ? 37 : 38),tw,wide ? 74 : 76,bg,37,{stroke:c,'stroke-width':3});
    text(tag,tie,mx,my,wide ? 48 : 55,tw-30,c);
    enter(tag,t+.13,0,12,.32);
    portrait(label,x,y,i+1,t+.2);
  });
});
