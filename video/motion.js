window.__timelines = window.__timelines || {};
window.spectreScene = function (id, duration, moves) {
  const selector = "#film-" + id;
  const find = (name) => selector + " " + name;
  const tl = gsap.timeline({paused:true});
  tl.fromTo(find(".rail"),{opacity:.74},{opacity:1,duration:.38,ease:"power2.out"},0);
  if (moves.intro) {
    tl.fromTo(find(".intro-media"),{scale:1.035},{scale:1.115,duration:duration-.08,ease:"none"},0);
  }
  for (const clip of moves.entries || []) {
    const [element, start, stagger, x = 0, y = 26] = clip;
    tl.fromTo(find(element),{opacity:0,x,y},{opacity:1,x:0,y:0,duration:.47,stagger,ease:"power3.out"},start);
  }
  for (const clip of moves.drift || []) {
    const [element,start,seconds,from,to] = clip;
    tl.fromTo(find(element),{scale:from},{scale:to,duration:seconds,ease:"sine.inOut"},start);
  }
  if (moves.cross) {
    tl.fromTo(find(".live-cut"),{opacity:1},{opacity:0,duration:.26,ease:"power2.inOut"},moves.cross);
    tl.fromTo(find(".still-cut"),{opacity:0},{opacity:1,duration:.26,ease:"power2.inOut"},moves.cross);
    tl.to(find(".clip-note"),{opacity:0,duration:.2},moves.cross);
  }
  if (moves.line) {
    tl.fromTo(find(".guide"),{scaleX:0},{scaleX:1,duration:1.1,ease:"power2.out"},moves.line);
  }
  if (moves.flash) {
    tl.fromTo(find(".break"),{opacity:.17},{opacity:0,duration:.23,ease:"power3.out"},0);
  }
  tl.set(find(".grid"),{opacity:.38},duration-.01);
  window.__timelines[id] = tl;
};
