/* Estação Lume: executes deterministic policies locally. No API calls, model calls, or storage. */
(() => {
  "use strict";
  const POLICIES = [
    {id:"LUME-01",task_id:"kit",task:"Preparar o kit de boas-vindas",owner:"RH",days:-2,role:"todas",requires:[]},
    {id:"LUME-02",task_id:"ambiente",task:"Preparar o ambiente de treinamento",owner:"TI",days:-2,role:"todas",requires:[]},
    {id:"LUME-03",task_id:"acolhimento",task:"Realizar a sessão de acolhimento",owner:"RH",days:0,role:"todas",requires:["kit"]},
    {id:"LUME-04",task_id:"laboratorio",task:"Apresentar o laboratório fictício de dados",owner:"Liderança",days:1,role:"dados",requires:["ambiente"]},
    {id:"LUME-05",task_id:"dupla",task:"Apresentar a dupla de acompanhamento",owner:"Liderança",days:2,role:"atendimento",requires:["acolhimento"]}
  ];
  const CONFLICT = {id:"LUME-EX",task_id:"ambiente",task:"Preparar o ambiente de treinamento",owner:"TI",days:1,role:"todas",requires:[]};
  const SCENARIOS = {
    completo:{request:{funcao:"dados",inicio:"2027-01-11"},policies:POLICIES},
    incompleto:{request:{funcao:"atendimento"},policies:POLICIES},
    conflito:{request:{funcao:"dados",inicio:"2027-01-11"},policies:[...POLICIES,CONFLICT]}
  };
  const QUESTIONS={funcao:"Qual é a função no cenário fictício (dados ou atendimento)?",inicio:"Qual é a data fictícia de início no formato AAAA-MM-DD?"};
  function addDays(iso, days){
    const date = new Date(iso + "T00:00:00Z");
    date.setUTCDate(date.getUTCDate() + days);
    const year = date.getUTCFullYear();
    if (!(year >= 1 && year <= 9999)) throw new RangeError("O prazo está fora do intervalo de datas suportado.");
    return date.toISOString().slice(0, 10);
  }
  function validISO(value){if(typeof value!=="string"||!/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(value)||value.startsWith("0000"))return false;const d=new Date(value+"T00:00:00Z");return !Number.isNaN(d.getTime())&&d.toISOString().slice(0,10)===value}
  function buildChecklist(request,policies){
    const result={versao_politicas:"lume-1.0",checklist:[]};
    const questions=Object.keys(QUESTIONS).filter(k=>!request[k]).map(k=>QUESTIONS[k]);
    const role=request.funcao,start=request.inicio;
    if(role&&(typeof role!=="string"||!["dados","atendimento"].includes(role)))questions.push(QUESTIONS.funcao);
    if(start&&!validISO(start))questions.push(QUESTIONS.inicio);
    if(questions.length)return {...result,status:"esclarecimento_necessario",perguntas:questions};
    const applicable=new Map();
    for(const p of policies){if(p.role!=="todas"&&p.role!==role)continue;if(!applicable.has(p.task_id))applicable.set(p.task_id,[]);applicable.get(p.task_id).push(p)}
    const conflicts=[];
    for(const [task_id,variants] of applicable){const versions=new Set(variants.map(p=>JSON.stringify([p.task,p.owner,p.days,p.requires])));if(versions.size>1)conflicts.push({task_id,politicas:variants.map(p=>p.id)})}
    if(conflicts.length)return {...result,status:"conflito_de_politicas",conflitos:conflicts};
    const tasks=[];
    for(const [task_id,variants] of applicable){const p=variants[0];tasks.push({task_id,tarefa:p.task,responsavel:p.owner,prazo:addDays(start,p.days),depende_de:[...p.requires],politicas:variants.map(variant=>variant.id)})}
    tasks.sort((a,b)=>a.prazo.localeCompare(b.prazo));
    const seen=new Set();let last="";
    for(const t of tasks){if(t.prazo<last||!t.depende_de.every(d=>seen.has(d)))throw new Error("A sequência viola prazos ou dependências.");seen.add(t.task_id);last=t.prazo}
    return {...result,status:"aguardando_aprovacao_humana",funcao:role,inicio:start,modo:"demo",checklist:tasks};
  }
  // Test harness: exposed only as a pure function, never makes network calls.
  if(typeof module!=="undefined"&&module.exports)module.exports={buildChecklist,SCENARIOS,validISO};
  if(typeof document==="undefined")return;
  const $=id=>document.getElementById(id);
  const selectedButtons=[...document.querySelectorAll("[data-scenario]")];
  let selected="completo",latest=null,running=false;
  function selectScenario(name){if(running)return;selected=name;latest=null;selectedButtons.forEach(b=>{const yes=b.dataset.scenario===name;b.classList.toggle("is-selected",yes);b.setAttribute("aria-pressed",String(yes))});const req=SCENARIOS[name].request;$("request-role").textContent=req.funcao==="dados"?"Dados":"Atendimento";$("request-start").textContent=req.inicio?"11 jan. 2027":"Não informado";$("request-policy").textContent="lume-1.0"+(name==="conflito"?" + variante":"");$("execution-tag").textContent="AGUARDANDO EXECUÇÃO";$("execution-tag").classList.remove("completed");$("result-title").textContent="Pronto para começar";$("result-summary").textContent="Clique em executar para acompanhar as verificações.";$("result-symbol").textContent="↗";$("results").innerHTML='<div class="empty-state"><span>◇</span><strong>Um fluxo transparente, do início ao fim.</strong><p>Execute o cenário selecionado para conferir o resultado.</p></div>';$("export-btn").disabled=true;document.querySelectorAll(".step").forEach(e=>e.classList.remove("done","warning"))}
  selectedButtons.forEach(b=>b.addEventListener("click",()=>selectScenario(b.dataset.scenario)));
  function el(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n}
  function addReview(parent,isWarning,title,body){const box=el("div","review-card"+(isWarning?" warning":""));box.append(el("span","",isWarning?"!":"✓"));const content=el("div");content.append(el("strong","",title),el("p","",body));box.append(content);parent.append(box)}
  function render(result){const box=$("results");box.replaceChildren();const status=result.status;let title,summary,tag;
    if(status==="aguardando_aprovacao_humana"){
      title="Checklist preparado";summary="4 tarefas encontradas, ordenadas e referenciadas. Uma pessoa precisa validar o plano.";tag="REVISÃO OBRIGATÓRIA";
      box.append(el("span","result-badge","✓ Plano gerado sem inconsistências"),el("p","result-lead","Os prazos consideram a data de início fictícia e as dependências entre tarefas."));
      const table=el("table","tasks");const head=el("thead");const header=el("tr");for(const name of ["Atividade","Responsável","Prazo","Política"])header.append(el("th","",name));head.append(header);table.append(head);const tbody=el("tbody");
      for(const t of result.checklist){const row=el("tr");const a=el("td");a.append(el("strong","",t.tarefa),el("small","",t.depende_de.length?"Depende de: "+t.depende_de.join(", "):"Sem pré-requisito"));row.append(a,el("td","",t.responsavel),el("td","",t.prazo));const p=el("td");p.append(el("span","policy-tag",t.politicas.join(", ")));row.append(p);tbody.append(row)}table.append(tbody);box.append(table);addReview(box,false,"Ponto de intervenção humana","O checklist não está aprovado. RH e responsáveis devem conferir prazos, atribuições e políticas antes de qualquer execução.");
    }else if(status==="esclarecimento_necessario"){
      title="Informação pendente";summary="O sistema identificou que a solicitação não pode avançar sem um dado obrigatório.";tag="ESCLARECIMENTO";box.append(el("span","result-badge warning","! Execução bloqueada com segurança"),el("p","result-lead","Nenhum checklist foi gerado. O sistema evitou inventar uma data de início."));
      for(const q of result.perguntas){const note=el("div","notice-item");note.append(el("strong","","PERGUNTA PARA A PESSOA RESPONSÁVEL"),el("p","",q));box.append(note)}addReview(box,true,"Ponto de intervenção humana","Uma pessoa deve fornecer a informação pendente antes de retomar o processamento.");
    }else{
      title="Conflito identificado";summary="Duas políticas fictícias definem prazos incompatíveis para uma mesma tarefa.";tag="CONFLITO DETECTADO";box.append(el("span","result-badge warning","! Divergência nas regras aplicáveis"),el("p","result-lead","O sistema interrompeu a montagem do checklist e preservou as referências conflitantes."));
      for(const c of result.conflitos){const note=el("div","notice-item");note.append(el("strong","","TAREFA: "+c.task_id.toUpperCase()),el("p","","Políticas incompatíveis: "+c.politicas.join(" × ")));box.append(note)}addReview(box,true,"Ponto de intervenção humana","RH deve resolver a divergência entre as políticas LUME-02 e LUME-EX. Nenhuma regra é escolhida automaticamente.");
    }
    $("result-title").textContent=title;$("result-summary").textContent=summary;$("result-symbol").textContent=status==="aguardando_aprovacao_humana"?"✓":"!";$("execution-tag").textContent=tag;$("execution-tag").classList.add("completed");$("export-btn").disabled=false;
  }
  function sleep(ms){return new Promise(r=>setTimeout(r,ms))}
  async function run(){if(running)return;running=true;$("run-btn").disabled=true;$("run-btn").firstChild.textContent="Processando cenário ";$("execution-tag").textContent="EXECUTANDO REGRAS";$("execution-tag").classList.remove("completed");$("result-title").textContent="Validando pedido...";$("result-summary").textContent="Execução local; cada etapa corresponde a uma verificação do código.";$("results").replaceChildren(el("div","empty-state","Processando regras fictícias no navegador..."));$("export-btn").disabled=true;const scenario=SCENARIOS[selected];
    try{const result=buildChecklist(scenario.request,scenario.policies);const count=result.status==="esclarecimento_necessario"?1:result.status==="conflito_de_politicas"?2:4;const steps=[...document.querySelectorAll(".step")];steps.forEach(s=>s.classList.remove("done","warning"));for(let i=0;i<count;i++){await sleep(250);steps[i].classList.add(i===count-1&&count<4?"warning":"done")}latest=result;render(result)}catch(err){$("result-title").textContent="Falha na validação";$("result-summary").textContent="O motor de regras interrompeu a execução: "+err.message}finally{running=false;$("run-btn").disabled=false;$("run-btn").firstChild.textContent="Executar cenário ";}}
  $("run-btn").addEventListener("click",run);
  $("export-btn").addEventListener("click",()=>{if(!latest)return;const blob=new Blob([JSON.stringify(latest,null,2)+"\n"],{type:"application/json"});const url=URL.createObjectURL(blob);const link=document.createElement("a");link.href=url;link.download="estacao-lume-"+selected+".json";link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
})();
