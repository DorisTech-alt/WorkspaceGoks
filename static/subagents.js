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

  async function loadTaskBoard() {
    const board=byId("agents-board");
    if(!board)return;
    try{
      const response=await fetch("/api/subagents/tasks");
      const tasks=await response.json();
      if(!response.ok)throw new Error(tasks.error||"Could not load specialist tasks.");
      board.replaceChildren();
      if(!tasks.length){
        board.append(Object.assign(document.createElement("p"),{className:"muted",textContent:"No specialist tasks have been run yet."}));
        return;
      }
      tasks.forEach(task=>{
        const card=document.createElement("article");card.className="subagent-task-row";
        const head=document.createElement("div");head.className="subagent-task-row-head";
        const title=document.createElement("strong");title.textContent=task.task||"Specialist task";
        const state=document.createElement("span");state.className="subagent-state "+task.status;state.textContent=task.status;
        head.append(title,state);
        const meta=document.createElement("small");meta.className="subagent-meta";
        const progress=task.progress||{};
        meta.textContent=(progress.finished||0)+"/"+(progress.total||task.roles_requested?.length||0)+" specialists finished · "+(task.roles_requested||[]).map(x=>roleLabels[x]||x).join(", ");
        const note=document.createElement("p");note.className="subagent-task-message";note.textContent=task.message||"";
        const actions=document.createElement("div");actions.className="subagent-task-actions";
        const view=document.createElement("button");view.className="mini";view.type="button";view.textContent="View results";
        view.addEventListener("click",()=>viewTask(task.id));
        actions.append(view);
        if(["partial","failed","interrupted"].includes(task.status)){
          const retry=document.createElement("button");retry.className="mini";retry.type="button";retry.textContent="Retry";
          retry.addEventListener("click",()=>retryTask(task.id,retry));
          actions.append(retry);
        }
        card.append(head,meta,note,actions);board.append(card);
      });
    }catch(error){
      board.textContent=error.message;
    }
  }

  async function viewTask(taskId){
    try{
      const response=await fetch("/api/subagents/tasks/"+encodeURIComponent(taskId));
      const task=await response.json();
      if(!response.ok)throw new Error(task.error||"Could not open specialist task.");
      lastReport={task:task.task,report:task};
      renderReport(task);
      statusText(task.message||"Loaded saved specialist task.");
    }catch(error){statusText(error.message,true);}
  }

  async function monitorTask(taskId, taskText){
    let latest=null;
    for(let attempt=0;attempt<360;attempt++){
      const response=await fetch("/api/subagents/tasks/"+encodeURIComponent(taskId),{cache:"no-store"});
      const task=await response.json();
      if(!response.ok)throw new Error(task.error||"Could not read specialist task status.");
      latest=task;
      await loadTaskBoard();
      if(["completed","partial","failed","interrupted"].includes(task.status)){
        lastReport={task:taskText,report:task};
        renderReport(task);
        return task;
      }
      statusText(task.message||"Specialist task is running · "+(task.progress?.finished||0)+"/"+(task.progress?.total||0)+" complete.");
      await new Promise(resolve=>setTimeout(resolve,900));
    }
    statusText("This task is still running. It remains on the task board; use Refresh tasks to check it later.");
    return latest;
  }

  async function retryTask(taskId, button){
    button.disabled=true;
    try{
      const response=await fetch("/api/subagents/tasks/"+encodeURIComponent(taskId)+"/retry",{method:"POST"});
      const task=await response.json();
      if(!response.ok)throw new Error(task.error||"Could not retry specialist task.");
      statusText("Retry queued.");
      await loadTaskBoard();
      const finished=await monitorTask(task.id,task.task);
      statusText(finished?.message||"Retry finished.",finished?.status==="failed");
    }catch(error){statusText(error.message,true);}
    finally{button.disabled=false;}
  }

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
      await loadTaskBoard();
    } catch(error) {
      statusText(error.message,true);
    }
  };

  byId("agents-refresh")?.addEventListener("click",loadTaskBoard);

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
    button.disabled=true;button.textContent="Queueing specialists…";byId("agents-send").hidden=true;
    statusText("Adding the specialist run to the task board…");
    byId("agents-results").innerHTML="";
    try{
      const response=await fetch("/api/subagents/tasks",{
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({task,roles:roles.join(","),model_ref:byId("agents-model")?.value||""})
      });
      const data=await response.json();
      if(!response.ok)throw new Error(data.error||"Could not queue specialist task.");
      await loadTaskBoard();
      const finished=await monitorTask(data.id,task);
      statusText(finished?.message||"Specialist task finished.",finished?.status==="failed");
    }catch(error){
      statusText(error.message,true);
      byId("agents-results").textContent=error.message;
    }finally{
      button.disabled=false;button.textContent="Run specialist review";
      await loadTaskBoard();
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
