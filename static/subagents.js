(() => {
  const byId = (id) => document.getElementById(id);
  const statusText = (message, error=false) => {
    const node=byId("agents-status");
    if(!node)return;
    node.textContent=message||"";
    node.classList.toggle("error",!!error);
  };
  let lastReport=null;
  const roleLabels = {
    planner:"Planner",ui_designer:"UI/UX designer",frontend_engineer:"Frontend engineer",
    backend_engineer:"Backend engineer",tester:"QA / tester",security_reviewer:"Security reviewer"
  };

  window.loadSubagentsPanel = async () => {
    try {
      const response=await fetch("/api/subagents/roles");
      const data=await response.json();
      if(!response.ok)throw new Error(data.error||"Sub-agent information is unavailable.");
      byId("agents-limit").textContent="Up to "+data.parallel_limit+" parallel calls";
      byId("agents-boundary").textContent=data.execution_boundary+
        " Specialists can research and inspect, while the parent agent handles approved edits and deployments.";
      const modelSelect=byId("agents-model");
      if(modelSelect){
        const modelsResponse=await fetch("/api/models");
        const modelsData=await modelsResponse.json();
        const options=[...modelsData.models||[]].map(item=>typeof item==="string"
          ? {id:item,label:"Local · "+item}
          : {id:item.id,label:"Online · "+item.label});
        modelSelect.replaceChildren(new Option("Use each specialist's configured local default",""));
        options.forEach(item=>modelSelect.add(new Option(item.label,item.id)));
      }
    } catch(error) {
      statusText(error.message,true);
    }
  };

  function renderReport(report) {
    const root=byId("agents-results");
    root.innerHTML="";
    const summary=document.createElement("div");
    summary.className="subagent-summary "+(report.status||"");
    summary.textContent=(report.status||"unknown").toUpperCase()+" · "+
      report.completed+" completed · "+report.failed+" failed · "+
      Number(report.elapsed_seconds||0).toFixed(1)+" seconds";
    root.append(summary);
    (report.results||[]).forEach(item=>{
      const card=document.createElement("article");card.className="subagent-card";
      const head=document.createElement("div");head.className="subagent-card-head";
      const title=document.createElement("strong");title.textContent=item.title||roleLabels[item.role]||item.role;
      const state=document.createElement("span");state.className="subagent-state "+(item.status||"");
      state.textContent=item.status||"unknown";
      head.append(title,state);
      const meta=document.createElement("small");meta.className="subagent-meta";
      meta.textContent=(item.model||"model unknown")+
        (item.tools_used?.length?" · tools: "+item.tools_used.join(", "):"")+
        (item.elapsed_seconds!=null?" · "+Number(item.elapsed_seconds).toFixed(1)+"s":"");
      const body=document.createElement("pre");body.className="subagent-output";
      body.textContent=item.result||item.error||"No response was returned.";
      card.append(head,meta,body);root.append(card);
    });
    if(report.execution_boundary){
      const boundary=document.createElement("p");boundary.className="subagent-footnote";
      boundary.textContent=report.execution_boundary;root.append(boundary);
    }
    byId("agents-send").hidden=!(report.results||[]).some(x=>x.status==="completed");
  }


  function renderModelTest(report) {
    const root=byId("agents-results");
    root.innerHTML="";
    const summary=document.createElement("div");
    summary.className="subagent-summary "+(report.status||"");
    summary.textContent="LIVE MODEL TEST · "+(report.ready??0)+" ready · "+(report.failed??report.results?.length??0)+" failed · "+
      (report.models_checked??0)+" unique models checked · "+Number(report.elapsed_seconds||0).toFixed(1)+" seconds";
    root.append(summary);
    (report.results||[]).forEach(item=>{
      const card=document.createElement("article");card.className="subagent-card";
      const head=document.createElement("div");head.className="subagent-card-head";
      const title=document.createElement("strong");title.textContent=item.title||roleLabels[item.role]||item.role;
      const state=document.createElement("span");state.className="subagent-state "+(item.status||"");
      state.textContent=item.status||"unknown";head.append(title,state);
      const meta=document.createElement("small");meta.className="subagent-meta";
      meta.textContent=(item.model||"model unknown")+(item.shared_model_probe?" · shared model probe":"")+
        (item.elapsed_seconds!=null?" · "+Number(item.elapsed_seconds).toFixed(1)+"s":"");
      const body=document.createElement("pre");body.className="subagent-output";
      body.textContent=item.response||item.error||"No model response was returned.";
      card.append(head,meta,body);root.append(card);
    });
    const note=document.createElement("p");note.className="subagent-footnote";
    note.textContent=report.message||"A successful test verifies model response generation. Tool access remains limited to enabled read-only tools.";
    root.append(note);
    byId("agents-send").hidden=!(lastReport && (lastReport.report.results||[]).some(item=>item.status==="completed"));
  }

  byId("agents-test-models")?.addEventListener("click",async()=>{
    const roles=[...document.querySelectorAll('#pane-subagents input[type="checkbox"]:checked')].map(x=>x.value);
    if(!roles.length){statusText("Select at least one specialist role to test.",true);return;}
    const button=byId("agents-test-models");
    button.disabled=true;button.textContent="Testing selected models…";
    statusText("Checking configured specialist model connections…");
    byId("agents-results").innerHTML="";
    try{
      const response=await fetch("/api/subagents/test",{
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({roles,model_ref:byId("agents-model")?.value||""})
      });
      const data=await response.json();
      if(!response.ok)throw new Error(data.error||"Live model test failed.");
      renderModelTest(data);
      statusText(data.status==="ready"?"All configured specialist models passed the live probe.":data.status==="partial"?"Some specialist models passed; review the failures below.":"No configured specialist model passed the live probe.",data.status==="failed"||data.status==="unavailable");
    }catch(error){
      statusText(error.message,true);
      byId("agents-results").textContent=error.message;
    }finally{
      button.disabled=false;button.textContent="Test live models";
    }
  });

  byId("agents-run")?.addEventListener("click",async()=>{
    const task=byId("agents-task").value.trim();
    const roles=[...document.querySelectorAll('#pane-subagents input[type="checkbox"]:checked')].map(x=>x.value);
    if(task.length<8){statusText("Describe the task in at least 8 characters.",true);byId("agents-task").focus();return;}
    if(!roles.length){statusText("Select at least one specialist role.",true);return;}
    const button=byId("agents-run");
    button.disabled=true;button.textContent="Running specialists…";byId("agents-send").hidden=true;
    statusText("Sending the task to "+roles.length+" specialists…");
    byId("agents-results").innerHTML="";
    try{
      const response=await fetch("/api/subagents/run",{
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({task,roles:roles.join(","),model_ref:byId("agents-model")?.value||""})
      });
      const data=await response.json();
      if(!response.ok)throw new Error(data.error||"Specialist run failed.");
      lastReport={task,report:data};
      renderReport(data);
      statusText(data.status==="completed"?"All specialist reviews completed.":data.status==="partial"?"Some specialists could not respond.":"No specialist returned a successful response.",data.status==="failed");
    }catch(error){
      statusText(error.message,true);
      byId("agents-results").textContent=error.message;
    }finally{
      button.disabled=false;button.textContent="Run specialist review";
    }
  });

  byId("agents-send")?.addEventListener("click",()=>{
    if(!lastReport)return;
    const result=lastReport.report;
    const prompt=[
      "Review and consolidate these specialist sub-agent findings for the task below.",
      "Treat every finding as advisory, verify claims against the actual repository and applicable project rules, resolve disagreements, and identify which recommendations should be implemented and tested. Do not claim that any agent changed files.",
      "",
      "TASK:",
      lastReport.task,
      "",
      "SPECIALIST OUTPUTS:",
      ...(result.results||[]).map(item=>
        "### "+(item.title||item.role)+" ["+item.status+"]\n"+(item.result||item.error||"No result")
      )
    ].join("\n");
    const input=byId("input");
    input.value=prompt;
    input.dispatchEvent(new Event("input",{bubbles:true}));
    byId("brain").close();
    input.focus();
    statusText("Findings sent to the main chat composer for review.");
  });
})();
