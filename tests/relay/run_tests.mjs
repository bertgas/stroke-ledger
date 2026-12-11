import relay from '../../worker/map-relay.js';
const calls=[];let mode='ok';
globalThis.fetch=async(u,o={})=>{calls.push(String(u));
  if(String(u).includes('nominatim')){return new Response(JSON.stringify(String(u).includes('golf')?[{lat:'36.568',lon:'-121.95',type:'golf_course',category:'leisure',display_name:'Pebble Beach Golf Links'}]:[{lat:'36.57',lon:'-121.94',type:'village',category:'place',display_name:'Pebble Beach'}]),{status:200})}
  if(mode==='fail1'&&String(u).includes('overpass-api.de'))return new Response('busy',{status:504});
  if(mode==='allfail')throw new Error('x');
  return new Response(JSON.stringify({elements:[{type:'way',id:1}],q:decodeURIComponent(o.body||'')}),{status:200})};
const req=(p,origin='https://bertgas.github.io',m='GET')=>relay.fetch(new Request('https://relay.example.workers.dev'+p,{method:m,headers:origin?{Origin:origin}:{}}));
let ok=0,n=0;const check=(name,c)=>{n++;if(c)ok++;console.log((c?'PASS ':'FAIL ')+name)};
let r=await req('/map?lat=36.5684&lon=-121.9502');let j=await r.json();
check('map ok, CORS for the app, query rounded to 3 decimals',r.status===200&&r.headers.get('access-control-allow-origin')==='https://bertgas.github.io'&&j.q.includes('around:2000,36.568,-121.950')&&r.headers.get('x-map-source')==='overpass-api.de');
mode='fail1';calls.length=0;r=await req('/map?lat=36.568&lon=-121.95');check('main server 504 -> mirror answers',r.status===200&&r.headers.get('x-map-source')==='overpass.private.coffee');
mode='allfail';r=await req('/map?lat=36.568&lon=-121.95');j=await r.json();check('all servers fail -> 502 listing each',r.status===502&&j.tried.length===3);
mode='ok';r=await req('/map?lat=36.568&lon=-121.95','https://evil.example');check('other websites refused (403)',r.status===403);
r=await req('/map?lat=36.568&lon=-121.95',null);check('no Origin refused (403)',r.status===403);
r=await req('/map?lat=abc&lon=1');check('bad lat/lon -> 400',r.status===400);
r=await req('/geo?q=Pebble%20Beach');j=await r.json();check('geo: town result skipped, "... golf" finds Pebble Beach Golf Links',r.status===200&&j.lat===36.568&&/Golf Links/.test(j.name));
r=await req('/map?lat=1&lon=1','https://bertgas.github.io','OPTIONS');check('preflight answered',r.status===200&&r.headers.get('access-control-allow-methods')==='GET');
console.log(`\n${ok}/${n} passed`);process.exit(ok===n?0:1);
