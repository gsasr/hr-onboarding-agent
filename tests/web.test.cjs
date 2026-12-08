'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { buildChecklist, SCENARIOS, validISO } = require('../web/app.js');
const contract = JSON.parse(fs.readFileSync(path.join(__dirname,'../docs/demo-contract.json'),'utf8'));

for (const scenario of Object.keys(SCENARIOS)) {
  test(`web engine matches canonical Python fixture: ${scenario}`, () => {
    const {request, policies} = SCENARIOS[scenario];
    const actual = buildChecklist(request, policies);
    assert.deepEqual(actual, contract.scenarios[scenario].result);
  });
}
test('canonical fixture must contain only synthetic policies', () => {
  assert.equal(contract.version,'lume-1.0');
  assert.deepEqual(contract.policies.map(p=>p.id),['LUME-01','LUME-02','LUME-03','LUME-04','LUME-05','LUME-EX']);
  assert.equal(SCENARIOS.conflito.policies.length,6);
});
test('invalid, missing and malformed dates do not generate a checklist', () => {
  for(const start of ['20270111','2027-02-30','0000-01-03',20270111,'2027-01-11T00:00:00Z','<script>alert(1)</script>']) {
    const actual = buildChecklist({funcao:'dados', inicio:start}, SCENARIOS.completo.policies);
    assert.equal(actual.status,'esclarecimento_necessario');
    assert.equal(actual.checklist.length,0);
  }
  assert.equal(validISO('2027-01-11'),true);
  assert.equal(validISO('2027-02-30'),false);
});
test('roles restrict tasks and dependencies are preserved', () => {
  const result = buildChecklist({funcao:'atendimento',inicio:'2027-01-11'},SCENARIOS.completo.policies);
  assert.deepEqual(result.checklist.map(t=>t.task_id),['kit','ambiente','acolhimento','dupla']);
  assert.deepEqual(result.checklist[3].depende_de,['acolhimento']);
});
test('unexpected roles fail closed',()=>{
  const result = buildChecklist({funcao:'executivo',inicio:'2027-01-11'},SCENARIOS.completo.policies);
  assert.equal(result.status,'esclarecimento_necessario');
  assert.equal(result.checklist.length,0);
});
test('duplicate policies with the same content do not invent conflicts',()=>{
  const policies=[...SCENARIOS.completo.policies,{...SCENARIOS.completo.policies[0],id:'LUME-01-B'}];
  const result=buildChecklist(SCENARIOS.completo.request,policies);
  assert.equal(result.status,'aguardando_aprovacao_humana');
  assert.deepEqual(result.checklist[0].politicas, ['LUME-01', 'LUME-01-B']);
});
test('calculated dates cannot exceed the Python date range', () => {
  const policies = SCENARIOS.completo.policies;
  for (const inicio of ['0001-01-01', '9999-12-31']) {
    assert.throws(() => buildChecklist({funcao:'dados', inicio}, policies), RangeError);
  }
});
test('unsupported dependency order fails closed',()=>{
  const policies=[
    {id:'T-1',task_id:'first',task:'First',owner:'RH',days:1,role:'todas',requires:[]},
    {id:'T-2',task_id:'second',task:'Second',owner:'RH',days:0,role:'todas',requires:['first']}
  ];
  assert.throws(()=>buildChecklist({funcao:'dados',inicio:'2027-01-11'},policies),/dependências/);
});
