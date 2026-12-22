MG.register({
  "name": "race",
  "zh": "排名赛跑",
  "purpose": "Reorder four bars at each period. Supply periods in chronological order.",
  "reveal": "items",
  "settle": 0.78,
  "fields": {
    "title": {"type": "string", "max": 14},
    "teams": {"type": "array", "min": 4, "max": 4, "of": {"type": "string", "max": 5}},
    "items": {
      "type": "array",
      "min": 2,
      "max": 6,
      "of": {
        "type": "object",
        "fields": {
          "label": {"type": "string", "max": 6, "note": "year or period"},
          "values": {
            "type": "array",
            "min": 4,
            "max": 4,
            "of": {"type": "number", "min": 0, "max": 99999, "note": "same order as teams"}
          },
          "at": {"type": "number", "min": 0, "max": 86400, "optional": true, "note": "seconds into the shot"}
        }
      }
    }
  },
  "example": {
    "id": "s01",
    "layout": "race",
    "line": "从二〇二二年到二〇二三年，再到二〇二四年，南湾队冲到了第一。",
    "title": "帆船赛年度积分",
    "teams": ["东岬", "北港", "南湾", "西滩"],
    "items": [
      {"label": "2022", "values": [86, 70, 43, 54]},
      {"label": "2023", "values": [92, 105, 84, 61]},
      {"label": "2024", "values": [107, 126, 158, 83]}
    ]
  }
}, ({ S, wide, w, a, b, fg, line, mix, group, path, rect, text, enter, at, tween, ease, clamp }) => {
  const periods = S.items, peak = Math.max(1,...periods.flatMap(d=>d.values));
  const top = wide ? 133 : 277, step = wide ? 126 : 228;
  const start = wide ? 316 : 17, length = wide ? 1003 : 866;
  const head = group();
  text(head,S.title,12,wide ? 51 : 47,wide ? 76 : 74,wide ? 1070 : 865,fg,'start');
  path(head,`M12 ${top-17}H${w-12}`,line,4);
  enter(head,0,-30,0);
  const times = [], years = periods.map((d,i)=>{
    const year = group();
    text(year,d.label,w-15,wide ? 50 : 176,wide ? 104 : 122,wide ? 432 : 554,a,'end','fn');
    tween(at(i),.71,q=>times[i]=q);
    return year;
  });
  const ranks = periods.map(({values})=>values.map((v,i)=>
    values.filter((u,j)=>u>v || (u===v && j<i)).length));
  const rows = S.teams.map((name,i)=>{
    const g = group(), c = [b,mix(fg,63),a,mix(fg,39)][i];
    const dy = wide ? 0 : -47, height = wide ? 62 : 68;
    text(g,name,wide ? start-33 : start,dy,wide ? 56 : 69,wide ? 263 : 475,fg,wide ? 'end' : 'start');
    rect(g,start,-dy-height/2,length,height,mix(fg,9),8);
    const bar = rect(g,start,-dy-height/2,0,height,c,8);
    const decimals = Math.max(...periods.map(d=>(d.values[i].toFixed(6).replace(/0+$/,'').split('.')[1]||'').length));
    const fmt = n=>n.toLocaleString('en-US',{minimumFractionDigits:decimals,maximumFractionDigits:decimals});
    const score = text(g,fmt(peak),w-13,dy,wide ? 66 : 75,wide ? 241 : 351,fg,'end','fn');
    return {g,bar,score,fmt};
  });
  // Sum successive movements so overlapping cues on short shots still seek deterministically.
  return ()=>{
    const current = times.reduce((k,q,i)=>q>0 ? i : k,0);
    years.forEach((year,i)=>year.setAttribute('opacity',i===current ? ease(times[i]*2) : 0));
    const moving = rows.map(({g,bar,score,fmt},i)=>{
      let v=0, rank=ranks[0][i], crossing=0;
      periods.forEach((d,k)=>{
        const q = times[k], eased = q*q*(3-2*q);
        v += (d.values[i]-(k ? periods[k-1].values[i] : 0))*eased;
        if (k) {
          const diff = ranks[k][i]-ranks[k-1][i];
          rank += diff*eased;
          if (diff>0) crossing = Math.max(crossing,Math.sin(q*Math.PI));
        }
      });
      g.setAttribute('transform',`translate(0 ${top+(rank+.5)*step})`);

      bar.setAttribute('width',length*clamp(v/peak));
      score.textContent = fmt(Math.max(0,v));
      return {g,rank,crossing,i};
    });
    // Briefly yield the lane to an overtaking bar instead of superimposing two names.
    moving.sort((l,r)=>l.crossing-r.crossing || l.i-r.i);
    moving.forEach(({g,rank},i)=>{
      const space = Math.min(1,...moving.slice(0,i).map(d=>Math.abs(rank-d.rank)));
      g.setAttribute('opacity',ease(times[0])*clamp((space-(wide ? .46 : .72))*4));
    });
  };
});
