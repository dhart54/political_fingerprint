import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {admit,applies} from './provision.mjs';
const hash=b=>createHash('sha256').update(b).digest('hex');
const source=Buffer.from('synthetic source');
const url=id=>'https://www.govinfo.gov/content/pkg/BILLS-'+id+'/html/BILLS-'+id+'.htm';
const e={status:'reviewed',issue:'sample',actor:'House',role:'chamber',measure:'119hr999999',
  edition:'EH',date:'2025-05-02',action:'house:119:1:4',stage:'passed',
  url:url('119hr999999eh'),sourcePin:hash(source)};
const q={id:'limit',section:'2',condition:'only when X',covers:['a','b'],unlisted:['c']};
const row={...e,scope:'entities',time:'if enacted',section:'1',question:'On Passage',
  actions:['a','b','c'],qualifications:[q]};
const raw=Buffer.from(JSON.stringify(row)), pin={...e,pin:hash(raw)};
const ask={...e,...q,target:'a'};
test('conditional, adjacent, unknown',()=>{
  for (const [target,result] of [['a','conditional'],['b','conditional'],['c','not-listed'],['d','held']])
    assert.equal(applies(pin,source,raw,{...ask,target}),result);
});
test('no inheritance or changed predicates',()=>{
  for(const key of ['actor','role','issue','measure','edition','date','action','stage','url','section','condition','id'])
    assert.equal(applies(pin,source,raw,{...ask,[key]:'other'}),'held');
});
test('invalid partitions even with matching digests',()=>{
  for(const mod of [{unlisted:[]},{unlisted:['b','c']},{covers:['a','a']},{covers:['a','z']},{condition:''}]){
    const b=Buffer.from(JSON.stringify({...row,qualifications:[{...q,...mod}]}));
    assert.equal(admit({...pin,pin:hash(b)},source,b).record,null);
  }
});
test('held, missing, substituted bytes',()=>{
  for(const args of [[null,source,raw],[{...pin,status:'held'},source,raw],[pin,null,raw],
    [pin,raw,source],[pin,source,Buffer.concat([raw,raw])]])assert.equal(admit(...args).record,null);
});
test('identical title never joins a different Congress',()=>{
  const title='Illustrative test proposal';
  const older={...row,title,measure:'118hr999999',action:'house:118:1:4',date:'2023-05-02'};
  const bytes=Buffer.from(JSON.stringify(older));
  const reference={...pin,title,pin:hash(bytes)};
  assert.equal(admit(reference,source,bytes).reason,'binding');
});
test('fresh pins cannot convert Senate bills into House bills',()=>{
  function check(mod,state='held'){
    const r={...row,...mod};
    r.url=mod.url??url(r.measure+r.edition.toLowerCase());
    if(r.edition==='IH')r.action=mod.action??r.measure+'ih';
    const src=Buffer.from(JSON.stringify([r.measure,r.edition,r.action,r.url]));
    r.sourcePin=hash(src);
    const b=Buffer.from(JSON.stringify(r));
    assert.equal(admit({...r,pin:hash(b)},src,b).state,state);
  }
  const ih={edition:'IH',actor:'Z999999',role:'primary',stage:'introduced',question:undefined};
  for(const base of [{},ih]){
    check(base,'admitted');
    for(const measure of ['119s1','119HR1','119hr01','119hr0','119hr1 ','119hres1','119hr','119hr1x'])
      check({...base,measure});
    check({...base,url:url('119hr2eh')});
  }
  check({measure:'119s1',edition:'ES'});
  check({edition:'ES'});
  check({...ih,actor:'House'});
  check({...ih,action:'119s1ih'});
  check({...ih,question:'On Passage'});
  check({actor:'Z999999'});
  check({question:'On Motion to Suspend the Rules and Pass'});
  for(const action of ['senate:119:1:4','house:118:1:4','house:119:0:4','house:119:1:04'])
    check({action});
});
