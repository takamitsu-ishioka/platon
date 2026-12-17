/* Optional dependency-free Node test of the playback state machine.
 * This is a DOM/timer test double, not a browser rendering test.
 * Run from the repository root: node tests/player_state.js
 */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
class Element {
  constructor(tag){
    this.tag=tag;this.children=[];this.hidden=false;this.checked=true;
    this.scrollTop=0;this.clientHeight=340;this.scrollHeight=340;
    this.classList={toggle(){},add(){}};
  }
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=items;}
  contains(el){return el===this||this.children.some(c=>c.contains(el));}
  addEventListener(){}
  setAttribute(k,v){this[k]=v;}
}
const ids=Object.fromEntries(["screen","bubble","pause-at-note","speed","notes","seek","count","prev","next","play","fast","reset"].map(id=>[id,new Element(id)]));
ids.speed.value=4;
const evt=[{speaker:"A",text:"abcdefgh",images:[{src:"media/a.svg",alt:"diagram"}],commentary:"note"},
           {speaker:"B",text:"second",images:[{src:"media/b.png",alt:"second diagram"}]},
           {speaker:"C",text:"third",hold_ms:3000},
           {speaker:"D",text:"last",strong:true}];
let id=0,queue=new Map();
const environment={window:{PLATON_EVENTS:evt},document:{documentElement:{lang:"ja"},getElementById:k=>ids[k],createElement:t=>new Element(t)},
  setTimeout:(fn,delay)=>{queue.set(++id,{fn,delay});return id;},
  clearTimeout:k=>queue.delete(k),
  requestAnimationFrame:fn=>{throw Error("unexpected scroll animation");},
  cancelAnimationFrame(){}};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../assets/replay.js"),"utf8"),environment);
const galleries=()=>ids.screen.children.filter(n=>n.className==="event-images");
const visible=()=>galleries().filter(n=>!n.hidden);
function tick(){const first=queue.entries().next().value;assert.ok(first,"expected timer");queue.delete(first[0]);first[1].fn();}
function until(test){for(let i=0;i<100&&!test();i++)tick();assert.ok(test(),"condition not reached");}
assert.equal(ids.count.textContent,"1 / 4");
assert.equal(visible().length,0);
ids.play.onclick();
const gallery=galleries()[0];
tick();
assert.equal(galleries()[0],gallery);
assert.equal(visible().length,0);
// The picture waits until there was time to read the text; the commentary waits for the picture.
const wait=()=>{assert.equal(queue.size,1);return [...queue.values()][0].delay;};
until(()=>wait()>22/4);
assert.equal(visible().length,0);assert.equal(wait(),8*80/4);
ids.play.onclick();ids.play.onclick(); // pausing here does not skip the wait
assert.equal(visible().length,0);assert.equal(wait(),8*80/4);
tick();
assert.equal(visible().length,1);assert.equal(ids.bubble.hidden,true);assert.equal(wait(),1800/4);
until(()=>!ids.bubble.hidden);
assert.equal(visible().length,1);
assert.equal(ids.play.title,"再生");
assert.equal(gallery.children[0].src,"media/a.svg");
assert.equal(gallery.children[0].alt,"diagram");
ids.play.onclick();
until(()=>ids.count.textContent==="2 / 4");
assert.equal(visible().length,1);
until(()=>visible().length===2);
assert.equal(visible()[0],gallery);
ids.notes.checked=false;ids.notes.onchange();
assert.equal(visible().length,2);
ids.prev.onclick();
assert.equal(visible().length,1);
ids.next.onclick();
assert.equal(visible().length,2);
ids.seek.oninput({target:{value:"2"}});
assert.equal(visible().length,2);
ids.reset.onclick();
assert.equal(visible().length,0);
assert.equal(ids.count.textContent,"1 / 4");
ids.play.onclick();
until(()=>ids.count.textContent==="2 / 4");
assert.equal(ids.bubble.hidden,true);
assert.equal(visible().length,1);
until(()=>ids.count.textContent==="3 / 4");
assert.equal(visible().length,2);
until(()=>[...queue.values()][0].delay>22/4);
assert.equal([...queue.values()][0].delay,3000/4);
until(()=>ids.count.textContent==="4 / 4");
until(()=>ids.play.title==="再生");
// Fast forward: starts when paused, overrides the speed, toggles back, and ends with a pause.
const delay=()=>{assert.equal(queue.size,1);return [...queue.values()][0].delay;};
ids.reset.onclick();
ids.fast.onclick();
assert.equal(ids.fast["aria-pressed"],"true");
assert.equal(ids.play.title,"一時停止");
assert.equal(delay(),0);
tick();
assert.equal(visible().length,1);
ids.fast.onclick();
assert.equal(ids.fast["aria-pressed"],"false");
assert.equal(delay(),1800/4); // 発言は一度に出終わっているので、図のあとの待ちになる
ids.seek.oninput({target:{value:"2"}});
ids.play.onclick();
assert.equal(delay(),3000/4);
ids.fast.onclick();
assert.equal(delay(),0);
ids.play.onclick();
assert.equal(ids.play.title,"再生");
assert.equal(ids.fast["aria-pressed"],"false");
assert.equal(queue.size,0);
ids.fast.onclick();
until(()=>ids.count.textContent==="4 / 4"&&ids.play.title==="再生");
assert.equal(ids.fast["aria-pressed"],"false");
assert.deepEqual(ids.screen.children.filter(n=>/^line/.test(n.className)).map(n=>n.className),["line","line","line","line strong"]);
console.log("Player state OK: stream, image timing and persistence, notes pause/resume, hold, fast forward, seek, buttons, reset, hidden notes.");
