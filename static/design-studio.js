(() => {
  const $ = (id) => document.getElementById(id);
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (ch) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[ch]));
  const uid = () => (globalThis.crypto && crypto.randomUUID ? crypto.randomUUID().replace(/-/g, "") : "node" + Date.now() + Math.random().toString(16).slice(2));
  const allowedStyles = ["color","backgroundColor","fontSize","fontWeight","textAlign","padding","paddingTop","paddingBottom","margin","marginTop","marginBottom","borderRadius","width","height","maxWidth","maxHeight","minWidth","minHeight","objectFit","objectPosition","aspectRatio","display","gap","gridTemplateColumns","letterSpacing","lineHeight"];
  let doc = { id: uid(), title: "Untitled design", theme: "light", nodes: [] };
  let selectedId = null;
  let startInitialized = false;
  let startVisible = false;
  let startBrowsing = false;
  let startGalleryItems = null;
  let startProjectItems = null;
  let startGalleryLoading = false;
  let startGalleryError = "";
  let startCategory = "All";
  let startQuery = "";
  let startThumbObserver = null;
  let startSearchTimer = null;
  let activeInlineEdit = null;
  let activeMode = "design";
  let lastAssets = [];
  let viewportWidth = 1280;
  let zoomPercent = 100;
  let showCanvasGrid = true;
  let availableComponents = [];
  const templateCache = new Map();
  const libraryComponentCache = new Map();
  const undoStack = [];
  const redoStack = [];
  let lastDocSnapshot = null;
  let restoringHistory = false;
  let responsiveMode = "desktop";
  function ensureDocumentPages() {
    if (!Array.isArray(doc.pages) || !doc.pages.length) {
      const pageId=uid();doc.pages=[{id:pageId,title:"Home",slug:"index",nodes:JSON.parse(JSON.stringify(doc.nodes||[]))}];doc.active_page_id=pageId;return;
    }
    doc.pages=doc.pages.filter(page=>page&&typeof page==="object"&&Array.isArray(page.nodes)).slice(0,20);
    if(!doc.pages.length){const pageId=uid();doc.pages=[{id:pageId,title:"Home",slug:"index",nodes:[]}];doc.active_page_id=pageId;}
    let active=doc.pages.find(page=>page.id===doc.active_page_id);
    if(!active){active=doc.pages[0];doc.active_page_id=active.id;doc.nodes=JSON.parse(JSON.stringify(active.nodes||[]));}
    else if(!Array.isArray(doc.nodes))doc.nodes=JSON.parse(JSON.stringify(active.nodes||[]));
  }
  function syncActivePage(){ensureDocumentPages();const active=doc.pages.find(page=>page.id===doc.active_page_id);if(active)active.nodes=JSON.parse(JSON.stringify(doc.nodes||[]));}
  function currentPage(){ensureDocumentPages();return doc.pages.find(page=>page.id===doc.active_page_id)||doc.pages[0];}
  function uniquePageSlug(value,exceptId=""){
    const base=String(value||"page").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,42)||"page";
    let candidate=base,number=2;while(doc.pages.some(page=>page.id!==exceptId&&page.slug===candidate))candidate=base+"-"+number++;return candidate;
  }
  function renderPageTabs(){
    const box=$("studio-page-tabs");if(!box)return;ensureDocumentPages();box.innerHTML="";
    doc.pages.forEach(page=>{
      const button=document.createElement("button");button.type="button";button.className="studio-page-tab";
      button.id="studio-page-tab-"+page.id;button.setAttribute("role","tab");
      button.setAttribute("aria-selected",String(page.id===doc.active_page_id));button.setAttribute("aria-controls","studio-frame");
      button.tabIndex=page.id===doc.active_page_id?0:-1;
      button.textContent=page.title;button.title=page.title;button.onclick=()=>activatePage(page.id);
      button.onkeydown=event=>{
        if(!["ArrowLeft","ArrowRight","Home","End"].includes(event.key))return;
        event.preventDefault();
        const index=doc.pages.findIndex(item=>item.id===page.id);
        const next=event.key==="Home"?0:event.key==="End"?doc.pages.length-1:
          (index+(event.key==="ArrowRight"?1:doc.pages.length-1))%doc.pages.length;
        activatePage(doc.pages[next].id);renderPageTabs();
        box.querySelectorAll(".studio-page-tab")[next]?.focus();
      };
      box.append(button);
    });
    $("studio-page-duplicate")?.toggleAttribute("disabled",doc.pages.length>=20);
    $("studio-page-delete")?.toggleAttribute("disabled",doc.pages.length<=1);
  }
  function activatePage(pageId){
    ensureDocumentPages();if(pageId===doc.active_page_id)return;
    if(sourceEdited&&!applySource())return;
    persistSourceDraft();syncActivePage();
    const page=doc.pages.find(item=>item.id===pageId);if(!page)return;
    doc.active_page_id=page.id;doc.nodes=JSON.parse(JSON.stringify(page.nodes||[]));selectedId=doc.nodes[0]?.id||null;responsiveMode="desktop";sourceEdited=false;
    render();if(!restoreSourceDraft())updateCode(true);renderSourcePreview();note("Opened page: "+page.title+".");
  }
  function addPage(){
    ensureDocumentPages();if(doc.pages.length>=20){note("A website can contain at most 20 pages.",true);return;}syncActivePage();
    const pageId=uid(),title="Page "+(doc.pages.length+1);doc.pages.push({id:pageId,title,slug:uniquePageSlug(title),nodes:[]});activatePage(pageId);note("New blank page created.");
  }
  function duplicatePage(){
    ensureDocumentPages();if(doc.pages.length>=20){note("A website can contain at most 20 pages.",true);return;}
    if(sourceEdited&&!applySource())return;
    persistSourceDraft();syncActivePage();
    const source=currentPage(),copies=JSON.parse(JSON.stringify(source.nodes||[])),remap=new Map(copies.map(node=>[node.id,uid()]));
    copies.forEach(node=>{node.id=remap.get(node.id);node.parent_id=remap.get(node.parent_id)||null;});
    const title=source.title+" copy",pageId=uid();
    const copiedSource=source.source&&typeof source.source==="object"?JSON.parse(JSON.stringify(source.source)):{};
    doc.pages.push({id:pageId,title,slug:uniquePageSlug(source.slug+"-copy"),nodes:copies,source:copiedSource});
    activatePage(pageId);note("Page duplicated with its layers and saved source files.");
  }
  function renamePage(){
    const page=currentPage();if(!page)return;
    if(sourceEdited&&!applySource())return;
    persistSourceDraft();
    const next=window.prompt("Page name",page.title);if(next===null)return;
    const title=next.trim().slice(0,80);if(!title){note("Enter a page name.",true);return;}
    page.title=title;page.slug=doc.pages[0]?.id===page.id?"index":uniquePageSlug(title,page.id);
    renderPageTabs();renderCanvas();recordDocumentChange();note("Page renamed to "+title+".");
  }
  function deletePage(){
    ensureDocumentPages();if(doc.pages.length<=1){note("Keep at least one page in your website.",true);return;}
    const page=currentPage();if(!page||!window.confirm("Delete the page \""+page.title+"\" and all its layers?"))return;
    if(sourceEdited&&!applySource())return;
    persistSourceDraft();
    syncActivePage();doc.pages=doc.pages.filter(item=>item.id!==page.id);
    if(doc.pages.length){
      doc.pages[0].slug="index";
      for(let i=1;i<doc.pages.length;i++)doc.pages[i].slug=uniquePageSlug(doc.pages[i].slug||doc.pages[i].title,doc.pages[i].id);
    }
    if(doc.active_page_id===page.id){
      const next=doc.pages[0];doc.active_page_id=next.id;doc.nodes=JSON.parse(JSON.stringify(next.nodes||[]));
      selectedId=doc.nodes[0]?.id||null;sourceEdited=false;render();
      if(!restoreSourceDraft())updateCode(true);renderSourcePreview();
    }else{renderPageTabs();recordDocumentChange();}
    note("Page deleted.");
  }
  function styleSet(node,mode=responsiveMode){if(mode==="desktop")return node.styles||(node.styles={});node.responsive ||= {};return node.responsive[mode]||(node.responsive[mode]={});}
  function styleValue(node,key,fallback=""){return styleSet(node)[key]??node.styles?.[key]??fallback;}
  function setNodeStyle(node,key,value){const target=styleSet(node);if(value===null||value==="")delete target[key];else target[key]=value;renderCanvas();}
  function responsivePreviewCSS(){
    const rules=[];for(const node of doc.nodes){for(const [mode,query] of [["tablet","(min-width:641px) and (max-width:1023px)"],["mobile","(max-width:640px)"]]){
      const overrides=styleText(node.responsive?.[mode]||{});if(!overrides)continue;
      const css=overrides.split(';').map(rule=>rule+' !important').join(';');
      const selector=node.type==="image"||node.type==="product"?'[data-goks-style-id="'+node.id+'"]':'[data-goks-node-id="'+node.id+'"]';rules.push("@media "+query+"{"+selector+"{"+css+"}}");
    }}return rules.join("\n");
  }
  ensureDocumentPages();
  function updateHistoryButtons() {
    const undo=$("studio-undo"),redo=$("studio-redo");
    if(undo)undo.disabled=undoStack.length===0;
    if(redo)redo.disabled=redoStack.length===0;
  }
  function recordDocumentChange() {
    syncActivePage();
    const snapshot=JSON.stringify(doc);
    if(lastDocSnapshot===null){lastDocSnapshot=snapshot;return;}
    if(snapshot===lastDocSnapshot)return;
    if(!restoringHistory){
      undoStack.push(lastDocSnapshot);
      if(undoStack.length>60)undoStack.shift();
      redoStack.length=0;
    }
    lastDocSnapshot=snapshot;
    updateHistoryButtons();
    try{localStorage.setItem("workspacegoks:studio-draft",snapshot);}catch(_){}
  }
  function undoDocument() {
    if(!undoStack.length)return;
    redoStack.push(JSON.stringify(doc));
    restoringHistory=true;
    doc=JSON.parse(undoStack.pop());ensureDocumentPages();
    lastDocSnapshot=JSON.stringify(doc);
    selectedId=doc.nodes.find(node=>node.id===selectedId)?.id||doc.nodes[0]?.id||null;
    render();restoringHistory=false;updateHistoryButtons();note("Last design change undone.");
  }
  function redoDocument() {
    if(!redoStack.length)return;
    undoStack.push(JSON.stringify(doc));
    restoringHistory=true;
    doc=JSON.parse(redoStack.pop());ensureDocumentPages();
    lastDocSnapshot=JSON.stringify(doc);
    selectedId=doc.nodes.find(node=>node.id===selectedId)?.id||doc.nodes[0]?.id||null;
    render();restoringHistory=false;updateHistoryButtons();note("Design change restored.");
  }
  function restoreLocalDraft() {
    try{
      const saved=localStorage.getItem("workspacegoks:studio-draft");
      if(!saved)return;
      const draft=JSON.parse(saved);
      if(draft&&typeof draft.title==="string"&&Array.isArray(draft.nodes)&&draft.nodes.length<=5000){
        doc=draft;ensureDocumentPages();selectedId=doc.nodes[0]?.id||null;lastDocSnapshot=JSON.stringify(doc);
        note("Recovered your latest local design draft. Save it to keep a named copy.");
      }
    }catch(_){}
  }

  async function request(url, options={}) {
    const response = await fetch(url, {headers:{"Content-Type":"application/json",...(options.headers||{})}, ...options});
    const type = response.headers.get("content-type") || "";
    const body = type.includes("application/json") ? await response.json() : await response.text();
    if (!response.ok) throw new Error((body && body.error) || (body && body.message) || "The request could not be completed.");
    return body;
  }
  function note(message, isError=false) {
    const node = $("studio-notice");
    if (!node) return;
    node.textContent = message || "";
    node.style.color = isError ? "#a33a2c" : "";
  }
  function currentNode() { return doc.nodes.find((n) => n.id === selectedId) || null; }
  function childrenOf(parentId=null) { return doc.nodes.filter((node) => (node.parent_id || null) === parentId); }
  function descendantsOf(rootId) {
    const result=[], queue=[rootId];
    while(queue.length) { const parent=queue.shift(); childrenOf(parent).forEach(child=>{result.push(child);queue.push(child.id);}); }
    return result;
  }
  function subtreeNodes(rootId) {
    const root=doc.nodes.find(node=>node.id===rootId);if(!root)return [];
    const result=[];
    const visit=node=>{result.push(node);childrenOf(node.id).forEach(visit);};
    visit(root);return result;
  }
  function flattenTree() {
    const buckets=new Map();
    doc.nodes.forEach(node=>{
      const parent=node.parent_id||null;
      if(!buckets.has(parent))buckets.set(parent,[]);
      buckets.get(parent).push(node);
    });
    const flat=[];
    const visit=node=>{flat.push(node);(buckets.get(node.id)||[]).forEach(visit);};
    (buckets.get(null)||[]).forEach(visit);
    if(flat.length!==doc.nodes.length)throw new Error("The layer tree contains an orphan or a cycle.");
    doc.nodes=flat;
  }
  function isDescendant(candidateId, ancestorId) {
    let item=doc.nodes.find(n=>n.id===candidateId), depth=0;
    while(item && item.parent_id && depth++<250) { if(item.parent_id===ancestorId)return true; item=doc.nodes.find(n=>n.id===item.parent_id); }
    return false;
  }
  function selectNode(id) { selectedId=id; renderProperties();renderLayers();renderCanvas(); }
  function moveNode(nodeId,targetId=null,asChild=false) {
    const node=doc.nodes.find(n=>n.id===nodeId),target=targetId?doc.nodes.find(n=>n.id===targetId):null;
    if(!node||(targetId&&!target)||nodeId===targetId)return false;
    if(asChild&&(!target||target.type!=="section"||isDescendant(target.id,node.id)))return false;
    if(target&&!asChild&&isDescendant(target.id,node.id))return false;
    const parentId=asChild?target.id:(target?(target.parent_id||null):null);
    if(parentId===node.id||(parentId&&isDescendant(parentId,node.id)))return false;
    const moving=subtreeNodes(nodeId),movingIds=new Set(moving.map(item=>item.id));
    doc.nodes=doc.nodes.filter(item=>!movingIds.has(item.id));
    node.parent_id=parentId;
    let insertAt=doc.nodes.length;
    if(target){
      if(asChild){
        const targetTree=subtreeNodes(target.id);
        const indexes=targetTree.map(item=>doc.nodes.findIndex(item2=>item2.id===item.id)).filter(i=>i>=0);
        insertAt=indexes.length?Math.max(...indexes)+1:doc.nodes.findIndex(item=>item.id===target.id)+1;
      }else insertAt=Math.max(0,doc.nodes.findIndex(item=>item.id===target.id));
    }
    doc.nodes.splice(insertAt,0,...moving);
    flattenTree();selectedId=node.id;render();note(asChild?"Element nested inside section.":"Layer order updated.");return true;
  }
  function moveLayer(id,direction) {
    const node=doc.nodes.find(n=>n.id===id);if(!node)return;
    const parentId=node.parent_id||null,siblings=childrenOf(parentId),at=siblings.findIndex(n=>n.id===id);
    if(at<0||!siblings[at+direction]){note("The layer is already at that edge.");return;}
    const reordered=[...siblings];
    [reordered[at],reordered[at+direction]]=[reordered[at+direction],reordered[at]];
    const buckets=new Map();
    doc.nodes.forEach(item=>{const parent=item.parent_id||null;if(!buckets.has(parent))buckets.set(parent,[]);buckets.get(parent).push(item);});
    buckets.set(parentId,reordered);
    const flat=[];
    const visit=item=>{flat.push(item);(buckets.get(item.id)||[]).forEach(visit);};
    (buckets.get(null)||[]).forEach(visit);
    doc.nodes=flat;selectedId=id;render();note("Layer and its nested children moved together.");
  }
  function nestSelected() {
    const node=currentNode();if(!node)return;
    const siblings=childrenOf(node.parent_id||null),at=siblings.findIndex(n=>n.id===node.id);
    const section=siblings.slice(0,at).reverse().find(n=>n.type==="section");
    if(!section){note("Add a section before nesting this element.",true);return;}moveNode(node.id,section.id,true);
  }
  function unnestSelected() {
    const node=currentNode();if(!node||!node.parent_id){note("This layer is already at the top level.");return;}
    const parent=doc.nodes.find(n=>n.id===node.parent_id);node.parent_id=parent?(parent.parent_id||null):null;render();note("Element moved out of its parent section.");
  }
  function deleteNodeTree(id) {
    const remove=new Set([id,...descendantsOf(id).map(n=>n.id)]);
    doc.nodes=doc.nodes.filter(n=>!remove.has(n.id));
    if(remove.has(selectedId))selectedId=doc.nodes.find(n=>!n.parent_id)?.id||doc.nodes[0]?.id||null;
    render();
  }
  function duplicateNodeTree(id) {
    const source=doc.nodes.find(n=>n.id===id);if(!source)return;
    const originals=[source,...descendantsOf(id)],remap=new Map(originals.map(n=>[n.id,uid()]));
    const copies=originals.map(n=>({...JSON.parse(JSON.stringify(n)),id:remap.get(n.id),parent_id:remap.has(n.parent_id)?remap.get(n.parent_id):(n.parent_id||null)}));
    const last=Math.max(...originals.map(n=>doc.nodes.indexOf(n)));doc.nodes.splice(last+1,0,...copies);selectedId=copies[0].id;render();note("Element and nested children duplicated.");
  }
  const logoMarks={circle:'<circle cx="32" cy="32" r="30" fill="BG"/>',rounded:'<rect x="2" y="2" width="60" height="60" rx="16" fill="BG"/>',hexagon:'<path d="M32 2 58 17v30L32 62 6 47V17Z" fill="BG"/>'};
  function logoSVG(node){
    const mark=node.logo_mark||"circle";
    const bg=/^#[0-9a-fA-F]{6}$/.test(node.logo_bg||"")?node.logo_bg:"#123c42";
    const fg=/^#[0-9a-fA-F]{6}$/.test(node.logo_fg||"")?node.logo_fg:"#a8edce";
    const text=String(node.text||"").trim().slice(0,12);
    const size=text.length<=3?26:text.length<=6?18:13;
    const font=mark==="none"?"system-ui,-apple-system,'Segoe UI',sans-serif":"Georgia,'Times New Roman',serif";
    const label=(node.alt||text||"Logo").trim()||"Logo";
    const body=logoMarks[mark]?logoMarks[mark].replace("BG",bg):"";
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="'+esc(label)+'" style="display:block;width:100%;height:auto">'+body+
      '<text x="32" y="34" text-anchor="middle" dominant-baseline="middle" font-family="'+font+'" font-weight="700" font-size="'+size+'" fill="'+fg+'">'+esc(text)+'</text></svg>';
  }
  function styleText(styles={}) {
    return Object.entries(styles).filter(([key,value]) => allowedStyles.includes(key) && !/[;{}]|url\s*\(|expression|javascript/i.test(String(value))).map(([key,value]) => key.replace(/[A-Z]/g, (m) => "-" + m.toLowerCase()) + ":" + String(value)).join(";");
  }
  function creditMarkup(node) {
    if (node.provider === "unsplash" && node.creator_url && node.source_url) {
      return '<figcaption>Photo by <a href="' + esc(node.creator_url) + '" target="_blank" rel="noopener noreferrer">' + esc(node.creator || "the photographer") + '</a> on <a href="' + esc(node.source_url) + '" target="_blank" rel="noopener noreferrer">Unsplash</a></figcaption>';
    }
    if (node.attribution) {
      const source = node.source_url ? ' <a href="' + esc(node.source_url) + '" target="_blank" rel="noopener noreferrer">View source</a>' : "";
      const licence = node.license_url ? ' · <a href="' + esc(node.license_url) + '" target="_blank" rel="noopener noreferrer">' + esc(node.license || "Licence") + '</a>' : "";
      return '<figcaption>' + esc(node.attribution) + source + licence + '</figcaption>';
    }
    return "";
  }
  const templateTextSelector = "h1,h2,h3,h4,h5,h6,p,a,button,li,blockquote,figcaption,small,dt,dd,label";
  const inlineTextTags = new Set(["em","strong","b","i","u","span","br","small","sup","sub","mark"]);
  const blockedInlineTags = new Set(["script","style","iframe","object","embed","template","svg","math","noscript"]);
  function escapeInlineText(value) {
    return String(value ?? "").replace(/[&<>]/g, ch => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;" }[ch]));
  }
  function sanitizeInlineHTML(value) {
    const parsed = new DOMParser().parseFromString("<!doctype html><html><body></body></html>", "text/html");
    const holder = parsed.createElement("div");
    holder.innerHTML = String(value ?? "").slice(0, 1200);
    let out = "";
    const walk = (element) => {
      if (element.nodeType === 3) { out += escapeInlineText(element.nodeValue); return; }
      if (element.nodeType !== 1) return;
      const tag = element.tagName.toLowerCase();
      if (blockedInlineTags.has(tag)) return;
      if (tag === "br") { out += "<br>"; return; }
      const allowed = inlineTextTags.has(tag);
      if (allowed) out += "<" + tag + ">";
      element.childNodes.forEach(walk);
      if (allowed) out += "</" + tag + ">";
    };
    holder.childNodes.forEach(walk);
    return out;
  }
  function templateEditElements(root) {
    const candidates = [...root.querySelectorAll(templateTextSelector)];
    return candidates
      .filter(element => ![...element.querySelectorAll("*")].some(child => !inlineTextTags.has(child.tagName.toLowerCase())))
      .filter(element => !candidates.some(other => other !== element && element.contains(other)))
      .filter(element => String(element.textContent || "").trim().length > 0);
  }
  function renderTemplateMarkup(html, edits, markers = false) {
    const hasEdits = edits && typeof edits === "object" && Object.keys(edits).length > 0;
    if (!markers && !hasEdits) return html;
    const parsed = new DOMParser().parseFromString("<!doctype html><html><body></body></html>", "text/html");
    const holder = parsed.createElement("div");
    holder.innerHTML = String(html || "");
    const targets = templateEditElements(holder);
    targets.forEach((element, index) => {
      const key = String(index);
      if (hasEdits && Object.prototype.hasOwnProperty.call(edits, key) && typeof edits[key] === "string") {
        element.innerHTML = sanitizeInlineHTML(edits[key]);
      }
      if (markers) element.setAttribute("data-goks-edit", key);
    });
    return holder.innerHTML;
  }
  function makeNodeHTML(node, preview=false) {
    const style=styleText(node.styles||{}),styleAttr=style?' style="'+esc(style)+'"':"";
    const idAttr=' data-goks-node-id="'+esc(node.id)+'" data-goks-node-type="'+esc(node.type)+'"'+(preview?' data-studio-id="'+esc(node.id)+'" data-studio-type="'+esc(node.type)+'" draggable="true"':"");
    const selected=preview&&node.id===selectedId?" studio-selected":"";
    const nested=childrenOf(node.id).map(child=>makeNodeHTML(child,preview)).join("\n");
    if(node.type==="template"){
      const template=templateCache.get(node.template_id);
      const raw=template?.html||'<p class="studio-template-loading">Loading approved page template…</p>';
      const body=template?renderTemplateMarkup(raw,node.template_edits,preview):raw;
      return '<div class="studio-library-template studio-node'+selected+'"'+idAttr+styleAttr+'>'+body+'</div>';
    }
    if(node.type==="library_component"){
      const component=libraryComponentCache.get(node.library_component_id);
      const body=component?.html||'<p class="studio-template-loading">Loading approved component…</p>';
      return '<div class="studio-library-component studio-node'+selected+'"'+idAttr+styleAttr+'>'+body+'</div>';
    }
    if(node.type==="heading")return '<h1 class="studio-heading studio-node'+selected+'"'+idAttr+styleAttr+'>'+esc(node.text)+'</h1>';
    if(node.type==="paragraph")return '<p class="studio-copy studio-node'+selected+'"'+idAttr+styleAttr+'>'+esc(node.text)+'</p>';
    if(node.type==="button")return '<a href="'+esc(node.href||"#")+'" role="button" class="studio-button studio-node'+selected+'"'+idAttr+styleAttr+'>'+esc(node.text||"Learn more")+'</a>';
    if(node.type==="image"||node.type==="product"){
      const image=node.src?'<img src="'+esc(node.src)+'" alt="'+esc(node.alt||"")+'" data-goks-style-id="'+esc(node.id)+'"'+styleAttr+'>':'<div class="studio-image-empty">Choose a real product or lifestyle photo from the image library</div>';
      const credit=creditMarkup(node);
      if(node.type==="product")return '<article class="studio-product studio-node'+selected+'"'+idAttr+'><figure>'+image+credit+'</figure><h2>'+esc(node.alt||"Product name")+'</h2><p>Product details and price</p></article>';
      return '<figure class="studio-image studio-node'+selected+'"'+idAttr+'>'+image+credit+'</figure>';
    }
    if(node.type==="shape")return '<div class="studio-shape studio-shape-'+(node.shape_kind||"rectangle")+' studio-node'+selected+'"'+idAttr+styleAttr+'></div>';
    if(node.type==="logo")return '<div class="studio-logo studio-node'+selected+'"'+idAttr+styleAttr+'>'+logoSVG(node)+'</div>';
    if(node.type==="divider")return '<hr class="studio-divider studio-node'+selected+'"'+idAttr+styleAttr+'>';
    if(node.type==="section")return '<section class="studio-section studio-node'+selected+'"'+idAttr+styleAttr+'>'+(node.text?'<h2 class="studio-section-label">'+esc(node.text)+'</h2>':"")+nested+'</section>';
    return "";
  }
  function pageNavigationHTML(preview=false){
    ensureDocumentPages();if(doc.pages.length<=1)return "";
    const active=currentPage();
    return '<nav class="studio-site-nav" aria-label="Main navigation">'+doc.pages.map(page=>{
      let href="#";
      if(!preview){
        if(active.slug==="index")href=page.slug==="index"?"index.html":"pages/"+page.slug+".html";
        else href=page.slug==="index"?"../index.html":page.slug+".html";
      }
      return '<a href="'+esc(href)+'"'+(page.id===active.id?' aria-current="page"':'')+
        (preview?' data-studio-page-target="'+esc(page.id)+'"':'')+'>'+esc(page.title)+'</a>';
    }).join("")+'</nav>';
  }
  function makeDocumentHTML(preview=false){
    const nav=pageNavigationHTML(preview);
    return (nav?nav+"\n":"")+childrenOf(null).map(node=>makeNodeHTML(node,preview)).join("\n");
  }
  const studioCSS = `*{box-sizing:border-box}body{margin:0;background:#f7f8fa;color:#17232b;font:16px/1.55 Inter,system-ui,sans-serif}.studio-page{width:min(1120px,100% - 40px);margin:0 auto;padding:48px 0}.studio-page-library{width:100%;max-width:100%;margin:0;padding:0}.studio-heading{font-size:clamp(2rem,5vw,4.25rem);line-height:1.04;letter-spacing:-.04em;margin:22px 0 18px}.studio-copy{max-width:65ch;color:#56636b;margin:0 0 24px}.studio-button{display:inline-flex;align-items:center;min-height:46px;padding:0 20px;border-radius:999px;background:#17232b;color:#fff;text-decoration:none;font-weight:650;margin:4px 0 25px}.studio-image{margin:24px 0}.studio-image img{display:block;width:100%;max-height:680px;object-fit:cover;border-radius:16px}.studio-image figcaption{margin-top:7px;color:#68757d;font-size:12px}.studio-image-empty{display:grid;place-items:center;min-height:250px;padding:22px;text-align:center;background:#edf1f2;color:#65737b;border:1px dashed #b9c5cb;border-radius:14px}.studio-product{display:inline-block;vertical-align:top;width:min(260px,100%);margin:8px;padding:12px;border:1px solid #dce2e5;border-radius:14px;background:#fff}.studio-product figure{margin:0}.studio-product img{display:block;width:100%;height:190px;object-fit:cover;border-radius:10px}.studio-product h2{font-size:17px;margin:12px 0 4px}.studio-product p{font-size:13px;color:#68757d;margin:0}.studio-section{padding:32px;border-radius:18px;background:#edf1f2;margin:12px 0}.studio-node{cursor:grab}.studio-dragging{opacity:.42}.studio-drop-target{outline:2px dashed #1d6f96!important;outline-offset:4px}.studio-selected{outline:2px solid #1d6f96!important;outline-offset:4px;cursor:pointer}@media(max-width:640px){.studio-page{padding:24px 0}.studio-product{width:calc(50% - 20px);margin:5px}.studio-section{padding:22px}}`;
  function embeddedLibraryCSS() {
    const styles=[];
    doc.nodes.forEach(node=>{
      if(node.type==="template")styles.push(templateCache.get(node.template_id)?.preview_css||"");
      if(node.type==="library_component")styles.push(libraryComponentCache.get(node.library_component_id)?.preview_css||"");
    });
    styles.push(".studio-site-nav{display:flex;align-items:center;justify-content:flex-end;gap:clamp(12px,3vw,28px);flex-wrap:wrap;padding:12px 0 22px;margin:0 0 18px;border-bottom:1px solid #e5e9eb}.studio-site-nav a{color:#42525a;text-decoration:none;padding:5px 0}.studio-site-nav a[aria-current=page]{color:#1d6f96;border-bottom:2px solid #1d6f96}.studio-shape{width:160px;height:100px;min-width:20px;min-height:20px;background:#b6c7ce;border-radius:8px}.studio-logo{display:block;min-width:0}.studio-shape-ellipse{border-radius:50%}.studio-divider{width:100%;height:1px;border:0;border-top:1px solid #cbd5d9;margin:18px 0}.studio-node.studio-selected{position:relative}.studio-node.studio-selected::after{content:'';position:absolute;right:-7px;bottom:-7px;width:12px;height:12px;border:2px solid #fff;border-radius:3px;background:#1d6f96;box-shadow:0 0 0 1px #1d6f96;cursor:nwse-resize;z-index:9999}");
    return [...new Set(styles.filter(Boolean))].join("\n");
  }
  function htmlCode() {
    const nodes = makeDocumentHTML(false);
    const wrapperTag = doc.nodes.some(node=>node.type==="template") ? "div" : "main";
    const wrapperClass = wrapperTag==="div" ? "studio-page studio-page-library" : "studio-page";
    return '<!doctype html>\n<html lang="en">\n<head>\n  <meta charset="utf-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <title>' + esc(doc.title) + '</title>\n  <link rel="stylesheet" href="styles.css">\n</head>\n<body>\n  <' + wrapperTag + ' class="' + wrapperClass + '">\n' + nodes + '\n  </' + wrapperTag + '>\n  <script src="script.js" defer></script>\n</body>\n</html>';
  }
  function formatCSS(source) {
    let output="", line="", depth=0, quote="", escaped=false, comment=false, parens=0;
    const flush=()=>{if(line.trim())output+="  ".repeat(Math.max(0,depth))+line.trim()+"\n";line="";};
    for(let i=0;i<source.length;i++){
      const ch=source[i],next=source[i+1];
      if(comment){line+=ch;if(ch==="*"&&next==="/"){line+="/";i++;comment=false;}continue;}
      if(quote){line+=ch;if(escaped)escaped=false;else if(ch==="\\")escaped=true;else if(ch===quote)quote="";continue;}
      if(ch==="/"&&next==="*"){line+="/*";i++;comment=true;continue;}
      if(ch==="'"||ch==='"'){quote=ch;line+=ch;continue;}
      if(ch==="(")parens++;
      if(ch===")")parens=Math.max(0,parens-1);
      if(ch==="{"&&parens===0){line=line.trimEnd()+" {";flush();depth++;continue;}
      if(ch==="}"&&parens===0){flush();depth=Math.max(0,depth-1);output+="  ".repeat(depth)+"}\n";continue;}
      if(ch===";"&&parens===0){line+=";";flush();continue;}
      line+=ch;
    }
    flush();
    return output.trim()+"\n";
  }
  let sourceEdited = false;
  let sourcePreviewTimer = null;
  let sourcePreviewWidth = 1280;
  const sourceStyleKeys = ["color","backgroundColor","fontSize","fontWeight","textAlign","padding","paddingTop","paddingBottom","margin","marginTop","marginBottom","borderRadius","width","height","maxWidth","maxHeight","minWidth","minHeight","objectFit","objectPosition","aspectRatio","display","gap","gridTemplateColumns","letterSpacing","lineHeight"];
  function syntaxTokenClass(token, language) {
    if (language === "html") {
      if (/^<!--/.test(token)) return "goks-syntax-comment";
      if (/^<!doctype/i.test(token)) return "goks-syntax-keyword";
      if (/^</.test(token) || /^\/?>$/.test(token)) return "goks-syntax-tag";
      if (/^(["']).*\1$/s.test(token)) return "goks-syntax-string";
      if (/^&/.test(token)) return "goks-syntax-number";
      return "goks-syntax-attribute";
    }
    if (/^(?:\/\*|\/\/)/.test(token)) return "goks-syntax-comment";
    if (/^["']/.test(token)) return "goks-syntax-string";
    if (language === "css" && /^(?:--)?[A-Za-z_-][\w-]*$/.test(token)) return "goks-syntax-property";
    if (/^#/.test(token)) return "goks-syntax-number";
    if (/^\d/.test(token)) return "goks-syntax-number";
    if (/^(?:const|let|var|function|return|if|else|for|while|async|await|new|class|extends|import|from|export|default|true|false|null|undefined|this|try|catch|throw|switch|case|break|continue|typeof|instanceof|of|in|void|delete|yield|static)$/i.test(token)) return "goks-syntax-keyword";
    if (/^[A-Za-z_$][\w$]*$/.test(token)) return "goks-syntax-function";
    return "goks-syntax-punctuation";
  }
  function highlightSource(source, language) {
    const patterns = {
      html: /(<!--[\s\S]*?-->|<!doctype\b[^>]*>|<\/?[A-Za-z][\w:-]*|\/?>|[A-Za-z_:][\w:.-]*(?=\s*=)|"(?:\\.|[^"])*"|'(?:\\.|[^'])*'|&(?:#\d+|#x[\da-f]+|\w+);)/gi,
      css: /(\/\*[\s\S]*?\*\/|\/\/[^\n]*|"(?:\\.|[^"])*"|'(?:\\.|[^'])*'|#[0-9a-f]{3,8}\b|--[\w-]+|[A-Za-z_-][\w-]*(?=\s*:)|\b\d+(?:\.\d+)?(?:px|rem|em|vh|vw|vmin|vmax|%)?\b|[{};:(),])/gi,
      javascript: /(\/\*[\s\S]*?\*\/|\/\/[^\n]*|"(?:\\.|[^"])*"|'(?:\\.|[^'])*'|\b(?:const|let|var|function|return|if|else|for|while|async|await|new|class|extends|import|from|export|default|true|false|null|undefined|this|try|catch|throw|switch|case|break|continue|typeof|instanceof|of|in|void|delete|yield|static)\b|\b\d+(?:\.\d+)?\b|[A-Za-z_$][\w$]*)/g
    };
    const pattern = patterns[language] || patterns.javascript;
    let result = "", offset = 0, match;
    while ((match = pattern.exec(source)) !== null) {
      result += esc(source.slice(offset, match.index));
      const token = match[0];
      result += '<span class="' + syntaxTokenClass(token, language) + '">' + esc(token) + '</span>';
      offset = match.index + token.length;
      if (!token.length) pattern.lastIndex++;
    }
    result += esc(source.slice(offset));
    return result || " ";
  }
  function refreshCodeEditor(textarea) {
    const shell = textarea.closest(".studio-editor-shell");
    if (!shell) return;
    const highlight = shell.querySelector(".studio-code-highlight");
    const gutter = shell.querySelector(".studio-line-numbers");
    const source = textarea.value || "";
    highlight.innerHTML = highlightSource(source, textarea.dataset.language || "javascript") + (source.endsWith("\n") ? " " : "\n");
    const count = Math.max(1, source.split("\n").length);
    gutter.textContent = Array.from({length:count}, (_,index) => String(index + 1)).join("\n");
    highlight.scrollTop = textarea.scrollTop;
    highlight.scrollLeft = textarea.scrollLeft;
    gutter.scrollTop = textarea.scrollTop;
  }
  function enhanceSourceEditors() {
    [["studio-html-code","html"],["studio-css-code","css"],["studio-js-code","javascript"]].forEach(([id,language]) => {
      const textarea = $(id);
      if (!textarea || textarea.closest(".studio-editor-shell")) return;
      textarea.dataset.language = language;
      textarea.setAttribute("wrap","off");
      textarea.setAttribute("autocomplete","off");
      textarea.setAttribute("autocapitalize","off");
      textarea.setAttribute("autocorrect","off");
      textarea.spellcheck = false;
      const shell = document.createElement("div");
      shell.className = "studio-editor-shell";
      const highlight = document.createElement("pre");
      highlight.className = "studio-code-highlight";
      highlight.setAttribute("aria-hidden","true");
      const gutter = document.createElement("pre");
      gutter.className = "studio-line-numbers";
      gutter.setAttribute("aria-hidden","true");
      textarea.parentNode.insertBefore(shell,textarea);
      shell.append(highlight,gutter,textarea);
      textarea.classList.add("studio-code-input");
      textarea.addEventListener("input",()=>refreshCodeEditor(textarea));
      textarea.addEventListener("scroll",()=>refreshCodeEditor(textarea),{passive:true});
      textarea.addEventListener("keydown",event=>{
        if(event.key==="Tab"){
          event.preventDefault();
          const start=textarea.selectionStart,end=textarea.selectionEnd;
          const value=textarea.value;
          if(event.shiftKey){
            const lineStart=value.lastIndexOf("\n",Math.max(0,start-1))+1;
            const selected=value.slice(lineStart,end);
            const adjusted=selected.replace(/^ {1,2}/gm,"");
            textarea.setRangeText(adjusted,lineStart,end,"select");
          }else if(start!==end&&value.slice(start,end).includes("\n")){
            const lineStart=value.lastIndexOf("\n",Math.max(0,start-1))+1;
            const selection=value.slice(lineStart,end);
            const indented=selection.split("\n").map(line=>"  "+line).join("\n");
            textarea.setRangeText(indented,lineStart,end,"select");
          }else textarea.setRangeText("  ",start,end,"end");
          textarea.dispatchEvent(new Event("input",{bubbles:true}));
        }else if(event.key==="Enter"&&!event.shiftKey&&!event.ctrlKey&&!event.metaKey){
          const before=textarea.value.slice(0,textarea.selectionStart);
          const line=before.split("\n").pop()||"";
          const indent=(line.match(/^\s*/)||[""])[0]+(/[{\[(]\s*$/.test(line)?"  ":"");
          if(indent){
            event.preventDefault();
            textarea.setRangeText("\n"+indent,textarea.selectionStart,textarea.selectionEnd,"end");
            textarea.dispatchEvent(new Event("input",{bubbles:true}));
          }
        }
      });
      refreshCodeEditor(textarea);
    });
  }

  function sourceDraftKey() { return "workspacegoks:studio-source:" + String(doc.id || "draft") + ":" + String(doc.active_page_id || "home"); }
  function persistSourceDraft() {
    const draft={html:$("studio-html-code").value,css:$("studio-css-code").value,js:$("studio-js-code").value};
    const page=currentPage();if(page)page.source=draft;
    try { localStorage.setItem(sourceDraftKey(),JSON.stringify(draft)); } catch (_) {}
  }
  function restoreSourceDraft() {
    try {
      const saved=localStorage.getItem(sourceDraftKey());
      const pageSource=currentPage()?.source;
      const draft=saved?JSON.parse(saved):(pageSource&&typeof pageSource==="object"?pageSource:null);
      if(!draft)return false;
      if(!draft||typeof draft.html!=="string"||typeof draft.css!=="string"||typeof draft.js!=="string")return false;
      if(draft.html.length>2000000||draft.css.length>2000000||draft.js.length>2000000)return false;
      $("studio-html-code").value=draft.html;
      $("studio-css-code").value=draft.css;
      $("studio-js-code").value=draft.js;
      ["studio-html-code","studio-css-code","studio-js-code"].forEach(id=>{const editor=$(id);if(editor)refreshCodeEditor(editor);});
      sourceEdited=true;
      renderSourcePreview();
      return true;
    } catch (_) { return false; }
  }
  function clearSourceDraft() {
    try { localStorage.removeItem(sourceDraftKey()); } catch (_) {}
    const page=currentPage();if(page)page.source={};
  }
  function updateCode(force = false) {
    if (sourceEdited && !force) return;
    $("studio-html-code").value = htmlCode();
    $("studio-css-code").value = formatCSS(studioCSS + "\n" + embeddedLibraryCSS() + "\n" + responsivePreviewCSS());
    ["studio-html-code","studio-css-code","studio-js-code"].forEach(id=>{const editor=$(id);if(editor)refreshCodeEditor(editor);});
    const page=currentPage();
    if(page)page.source={html:$("studio-html-code").value,css:$("studio-css-code").value,js:$("studio-js-code").value};
    if ($("studio-source-preview-status")) $("studio-source-preview-status").textContent = "Visual changes are reflected in the source.";
    renderSourcePreview();
  }
  function fitSourcePreview() {
    const frame = $("studio-source-frame");
    if (!frame) return;
    const stage = frame.parentElement;
    if (!stage.clientWidth) return;
    // Scale the rendered page, keeping the iframe's media queries at the chosen width.
    const scale = Math.min(1, stage.clientWidth / sourcePreviewWidth);
    frame.style.transform = `scale(${scale})`;
    stage.style.height = Math.ceil(frame.offsetHeight * scale) + "px";
  }
  function setSourcePreviewWidth(width) {
    sourcePreviewWidth = Number(width) || 1280;
    const frame = $("studio-source-frame");
    if (frame) {
      frame.style.width = sourcePreviewWidth + "px";
      fitSourcePreview();
    }
    document.querySelectorAll("[data-source-preview-width]").forEach(button =>
      button.setAttribute("aria-pressed", String(Number(button.dataset.sourcePreviewWidth) === sourcePreviewWidth))
    );
  }
  function buildSourcePreview() {
    const html = $("studio-html-code").value;
    const css = $("studio-css-code").value;
    const js = $("studio-js-code").value;
    if (!/<html[\s>]/i.test(html) || !/<body[\s>]/i.test(html)) throw new Error("The HTML source must contain a complete html and body document.");
    const parsed = new DOMParser().parseFromString(html, "text/html");
    parsed.querySelectorAll("script,iframe,object,embed,base").forEach(node => node.remove());
    parsed.querySelectorAll("link[rel~='stylesheet'][href='styles.css']").forEach(node => node.remove());
    parsed.querySelectorAll("meta[http-equiv]").forEach(node => {
      if ((node.getAttribute("http-equiv") || "").toLowerCase() === "refresh") node.remove();
    });
    parsed.querySelectorAll("*").forEach(node => [...node.attributes].forEach(attr => {
      const value = String(attr.value || "").trim();
      if (/^on/i.test(attr.name) || ["srcdoc","formaction"].includes(attr.name.toLowerCase()) ||
          /^(?:javascript|vbscript):/i.test(value) || /^data:text\/html/i.test(value)) node.removeAttribute(attr.name);
    }));
    const csp = parsed.createElement("meta");
    csp.httpEquiv = "Content-Security-Policy";
    csp.content = "default-src 'self' https: data: blob:; script-src 'unsafe-inline' https:; style-src 'unsafe-inline' https:; img-src https: data: blob:; font-src https: data:; connect-src 'none'; frame-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'";
    parsed.head.prepend(csp);
    const style = parsed.createElement("style");
    style.textContent = css;
    parsed.head.append(style);
    if (js.trim()) {
      const script = parsed.createElement("script");
      // Sandboxed previews have an opaque origin. Use an in-memory storage shim.
      const previewStorage = "(() => { const make = () => { const data = new Map(); return { get length(){return data.size;}, key(i){return [...data.keys()][i] ?? null;}, getItem(k){return data.has(String(k)) ? data.get(String(k)) : null;}, setItem(k,v){data.set(String(k),String(v));}, removeItem(k){data.delete(String(k));}, clear(){data.clear();} }; }; try { Object.defineProperty(window,'localStorage',{value:make(),configurable:true}); Object.defineProperty(window,'sessionStorage',{value:make(),configurable:true}); } catch (_) {} })();\n";
      script.textContent = previewStorage + js.replace(/<\/script/gi, "<\\/script");
      parsed.body.append(script);
    }
    return "<!doctype html>\n" + parsed.documentElement.outerHTML;
  }
  function renderSourcePreview() {
    try {
      const frame = $("studio-source-frame");
      if (!frame) return;
      frame.srcdoc = buildSourcePreview();
      setSourcePreviewWidth(sourcePreviewWidth);
      const status = $("studio-source-preview-status");
      if (status) status.textContent = "Live preview updated · scripts isolated from Goks.";
    } catch (error) {
      const status = $("studio-source-preview-status");
      if (status) status.textContent = error.message;
      note(error.message, true);
    }
  }
  function scheduleSourcePreview() {
    sourceEdited = true;
    persistSourceDraft();
    const status = $("studio-source-preview-status");
    if (status) status.textContent = "Updating preview…";
    clearTimeout(sourcePreviewTimer);
    sourcePreviewTimer = setTimeout(renderSourcePreview, 280);
  }
  function syncSourceNodesToVisual(parsed) {
    let updated = 0;
    parsed.querySelectorAll("[data-goks-node-id]").forEach(element => {
      const id = element.getAttribute("data-goks-node-id");
      const type = element.getAttribute("data-goks-node-type");
      const node = doc.nodes.find(item => item.id === id && item.type === type);
      if (!node || !["heading","paragraph","button","section","image","product"].includes(type)) return;
      if (type === "heading" || type === "paragraph" || type === "button") node.text = element.textContent.trim();
      if (type === "section") node.text = element.querySelector(":scope > .studio-section-label")?.textContent.trim() || "";
      if (type === "image" || type === "product") {
        const image = element.matches("img") ? element : element.querySelector("img");
        if (image) {
          const src = image.getAttribute("src") || "";
          if (!src || src.startsWith("/files/design-assets/") || /^https:\/\//i.test(src)) node.src = src;
          node.alt = image.getAttribute("alt") || node.alt || "";
        }
        if (type === "product") node.alt = element.querySelector("h2")?.textContent.trim() || node.alt;
      }
      const styleTarget = (type === "image" || type === "product") ? (element.querySelector("img") || element) : element;
      const styles = {...(node.styles || {})};
      sourceStyleKeys.forEach(key => {
        const property = key.replace(/[A-Z]/g, ch => "-" + ch.toLowerCase());
        const value = styleTarget.style?.getPropertyValue(property)?.trim();
        if (value) styles[key] = value;
      });
      node.styles = styles;
      updated++;
    });
    return updated;
  }
  function syncVisualNodesToSource() {
    try {
      const parsed = new DOMParser().parseFromString($("studio-html-code").value, "text/html");
      if (!/<html[\s>]/i.test($("studio-html-code").value) || !parsed.body) {
        throw new Error("The HTML source must contain a complete html and body document.");
      }
      let synced = 0;
      doc.nodes.forEach(node => {
        const element = [...parsed.querySelectorAll("[data-goks-node-id]")]
          .find(item => item.getAttribute("data-goks-node-id") === node.id);
        if (!element || !["heading","paragraph","button","section","image","product"].includes(node.type)) return;
        if (["heading","paragraph","button"].includes(node.type)) element.textContent = node.text || "";
        if (node.type === "section") {
          let label = element.querySelector(":scope > .studio-section-label");
          if (node.text) {
            if (!label) {
              label = parsed.createElement("h2");
              label.className = "studio-section-label";
              element.prepend(label);
            }
            label.textContent = node.text;
          } else if (label) label.remove();
        }
        if (node.type === "image" || node.type === "product") {
          const target = element.matches("img") ? element : (element.querySelector("img") || null);
          if (target) {
            if (node.src && (/^https:\/\//i.test(node.src) || node.src.startsWith("/files/design-assets/"))) {
              target.setAttribute("src", node.src);
            }
            target.setAttribute("alt", node.alt || "");
          }
          if (node.type === "product") {
            const heading = element.querySelector("h2");
            if (heading) heading.textContent = node.alt || "Product name";
          }
        }
        const styleTarget = (node.type === "image" || node.type === "product")
          ? (element.querySelector("img") || element)
          : element;
        styleTarget.setAttribute("style", styleText(node.styles || {}));
        synced++;
      });
      $("studio-html-code").value = "<!doctype html>\n" + parsed.documentElement.outerHTML;
      refreshCodeEditor($("studio-html-code"));
      sourceEdited = true;
      persistSourceDraft();
      renderSourcePreview();
      note("Visual edits synced into " + synced + " source elements. Custom markup and JavaScript were preserved.");
    } catch (error) { note(error.message, true); }
  }

  function syncVisualInsertionToSource(node) {
    if (!node) return;
    if (!sourceEdited) {
      updateCode(true);
      return;
    }
    try {
      const editor = $("studio-html-code");
      const source = editor.value;
      const parsed = new DOMParser().parseFromString(source, "text/html");
      if (!/<html[\s>]/i.test(source) || !parsed.body) {
        note("The visual element was added. Your custom source is unchanged because it is not a complete HTML document.", true);
        return;
      }
      const existing = [...parsed.querySelectorAll("[data-goks-node-id]")]
        .find(element => element.getAttribute("data-goks-node-id") === node.id &&
                         element.getAttribute("data-goks-node-type") === node.type);
      if (!existing) {
        const parent = node.parent_id
          ? [...parsed.querySelectorAll("[data-goks-node-id]")]
              .find(element => element.getAttribute("data-goks-node-id") === node.parent_id &&
                               element.getAttribute("data-goks-node-type") === "section")
          : null;
        const target = parent || parsed.querySelector(".studio-page") || parsed.body;
        const holder = parsed.createElement("template");
        holder.innerHTML = makeNodeHTML(node, false);
        target.append(holder.content);
        editor.value = "<!doctype html>\n" + parsed.documentElement.outerHTML;
        refreshCodeEditor(editor);
      }
      syncVisualNodesToSource();
    } catch (error) {
      note("Visual element added to the design; source synchronisation needs attention: " + error.message, true);
    }
  }

  function applySource() {
    try {
      const html = $("studio-html-code").value;
      const parsed = new DOMParser().parseFromString(html, "text/html");
      if (!/<html[\s>]/i.test(html) || !parsed.body) throw new Error("The HTML source must contain a complete html and body document.");
      const synced = syncSourceNodesToVisual(parsed);
      renderSourcePreview();
      renderProperties();
      renderLayers();
      renderCanvas();
      persistSourceDraft();
      note(synced ? "Source applied to the visual layer tree (" + synced + " supported elements synced). Custom markup remains in the code project." : "Source preview refreshed. Custom markup stays in the code project until you rebuild it from the visual layer tree.");
      return true;
    } catch (error) { note(error.message, true); return false; }
  }
  function downloadSourceFile(name, content, type) {
    const blob=new Blob([content],{type}),url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function setActiveCodeTab(fileId){
    document.querySelectorAll("[data-code-file]").forEach(button=>{
      const active=button.dataset.codeFile===fileId;
      button.setAttribute("aria-selected",String(active));
      button.setAttribute("aria-pressed",String(active));
      button.tabIndex=active?0:-1;
    });
    document.querySelectorAll("[data-code-panel]").forEach(panel=>{
      panel.hidden=panel.dataset.codePanel!==fileId;
    });
  }
  const canvasEditingCSS = "[data-goks-edit]{cursor:text}[data-goks-edit]:hover{outline:1px dashed rgba(29,111,150,.55);outline-offset:2px}[data-goks-edit].studio-inline-editing{outline:2px solid #1d6f96!important;outline-offset:2px;background:rgba(29,111,150,.06)}";
  function editableNodeForElement(element){
    const holder=element.closest("[data-studio-id]");
    if(!holder)return null;
    return doc.nodes.find(node=>node.id===holder.dataset.studioId&&node.type==="template")||null;
  }
  function startInlineTextEdit(element,node){
    if(!element||!node)return;
    if(activeInlineEdit)stopInlineTextEdit(true);
    const index=element.getAttribute("data-goks-edit");
    if(index===null||index===undefined)return;
    const dragRoot=element.closest('[draggable="true"]');
    let dragWas=null;
    if(dragRoot){dragWas=dragRoot.draggable;dragRoot.draggable=false;}
    const original=element.innerHTML;
    element.setAttribute("contenteditable","true");
    element.spellcheck=false;
    element.classList.add("studio-inline-editing");
    activeInlineEdit={node,index:String(index),element,original,dragRoot,dragWas};
    element.onblur=()=>{if(activeInlineEdit&&activeInlineEdit.element===element)stopInlineTextEdit(true);};
    element.onkeydown=event=>{
      if(!activeInlineEdit||activeInlineEdit.element!==element)return;
      if(event.key==="Escape"){event.preventDefault();event.stopPropagation();stopInlineTextEdit(false);}
      else if(event.key==="Enter"&&!event.shiftKey){event.preventDefault();event.stopPropagation();stopInlineTextEdit(true);}
      else if(event.key==="Enter"&&event.shiftKey){
        event.preventDefault();
        try{element.ownerDocument.execCommand("insertLineBreak");}catch(_){}
      }
    };
    try{
      element.focus({preventScroll:false});
      const selection=element.ownerDocument.defaultView?.getSelection();
      const range=element.ownerDocument.createRange();
      range.selectNodeContents(element);
      selection?.removeAllRanges();
      selection?.addRange(range);
    }catch(_){}
    note("Editing text. Press Enter to save, Shift+Enter for a line break, or Escape to cancel.");
  }
  function stopInlineTextEdit(commit=true){
    const edit=activeInlineEdit;
    if(!edit)return;
    activeInlineEdit=null;
    const {node,index,element,original,dragRoot}=edit;
    element.onblur=null;element.onkeydown=null;
    element.removeAttribute("contenteditable");
    element.classList.remove("studio-inline-editing");
    if(dragRoot)dragRoot.draggable=true;
    if(!commit){element.innerHTML=original;return;}
    if(!String(element.textContent||"").replace(/\u00a0/g," ").trim()){
      element.innerHTML=original;
      note("Text was left unchanged because it cannot be empty.",true);
      return;
    }
    const baseline=sanitizeInlineHTML(original);
    const clean=sanitizeInlineHTML(element.innerHTML);
    if(!clean.trim()){
      element.innerHTML=original;
      note("Text was left unchanged because it has no readable content.",true);
      return;
    }
    if(clean===baseline){element.innerHTML=original;return;}
    node.template_edits=node.template_edits&&typeof node.template_edits==="object"?node.template_edits:{};
    node.template_edits[index]=clean;
    element.innerHTML=clean;
    recordDocumentChange();
    updateCode();
    renderProperties();
    renderLayers();
    note("Text updated. Your edit is included in saved designs, code and exports.");
  }
  function docIsEmpty(){
    ensureDocumentPages();
    return doc.nodes.length===0&&doc.pages.length===1&&doc.pages.every(page=>!(page.nodes||[]).length);
  }
  function documentHasContent(){
    ensureDocumentPages();
    return doc.nodes.length>0||doc.pages.length>1||doc.pages.some(page=>Array.isArray(page.nodes)&&page.nodes.length>0);
  }
  function shouldShowStart(){
    return startBrowsing||(startVisible&&docIsEmpty()&&!sourceEdited);
  }
  function syncStartScreen(){
    const panel=$("studio-start");
    const stage=$("studio-frame-stage");
    if(!panel||!stage)return;
    if(!startBrowsing&&startVisible&&(!docIsEmpty()||sourceEdited))startVisible=false;
    const show=shouldShowStart();
    panel.hidden=!show;
    stage.hidden=show;
    $("studio-frame-wrap")?.classList.toggle("studio-start-open",show);
    $("studio")?.classList.toggle("studio-starting",show);
    $("studio")?.classList.toggle("studio-empty-start",show&&docIsEmpty()&&!sourceEdited);
    $("studio-templates-btn")?.setAttribute("aria-expanded",String(show));
    if(show){
      ensureStartGallery();
      requestAnimationFrame(fitStartThumbnails);
    }
  }
  const startCategories=["All","Business","Commerce","Technology","Finance","Events","Lifestyle"];
  const featuredTemplateNames=["birthday-invitation","wedding-invitation","agency-marketing-website","commerce-storefront","restaurant-menu","event-conference","portfolio-photographer","real-estate-listing","saas-pricing-page","support-center"];
  function templateGroup(item){
    const name=String(item.name||"");
    const industry=String(item.industry||"").toLowerCase();
    if(["birthday-invitation","wedding-invitation","event-conference"].includes(name)||/invitation|event/.test(name)||industry==="events")return "Events";
    if(/wallet|trading|bank|finance|payment/.test(name)||/wallet|trading|finance/.test(industry))return "Finance";
    if(/commerce|storefront|checkout|product|restaurant|menu/.test(name)||/e-commerce|commerce|food/.test(industry))return "Commerce";
    if(/portfolio|photographer|coastal-rail|real-estate|property|travel/.test(name)||/creative|property|travel/.test(industry))return "Lifestyle";
    if(/agency|support|help/.test(name)||/marketing|customer experience/.test(industry))return "Business";
    return "Technology";
  }
  function projectGroup(project){
    const text=String((project.category||"")+" "+(project.name||"")).toLowerCase();
    if(/event|birthday|wedding|invitation/.test(text))return "Events";
    if(/beauty|shop|store|commerce|e-commerce/.test(text))return "Commerce";
    return "Business";
  }
  function fitStartThumbnails(){
    document.querySelectorAll("#studio-start .studio-start-thumb iframe").forEach(frame=>{
      const width=frame.parentElement?.clientWidth||0;
      if(width>0)frame.style.transform="scale("+(width/1280)+")";
    });
  }
  function observeStartThumbs(){
    const frames=[...document.querySelectorAll("#studio-start iframe[data-src]")];
    if(!frames.length)return;
    const load=frame=>{if(!frame.getAttribute("src"))frame.src=frame.dataset.src;};
    if(typeof IntersectionObserver==="undefined"){frames.forEach(load);return;}
    if(startThumbObserver)startThumbObserver.disconnect();
    startThumbObserver=new IntersectionObserver(entries=>{
      entries.forEach(entry=>{
        if(!entry.isIntersecting)return;
        load(entry.target);
        startThumbObserver?.unobserve(entry.target);
      });
    },{root:null,rootMargin:"260px 0px"});
    frames.forEach(frame=>startThumbObserver.observe(frame));
    const idle=window.requestIdleCallback||(callback=>setTimeout(callback,120));
    idle(()=>{
      if(!$("studio-start")||$("studio-start").hidden)return;
      frames.slice(0,3).forEach(load);
    },{timeout:600});
  }
  function renderStartCategories(){
    const box=$("studio-start-cats");if(!box)return;box.innerHTML="";
    startCategories.forEach(category=>{
      const button=document.createElement("button");
      button.type="button";button.className="studio-start-cat";button.textContent=category;
      button.setAttribute("aria-pressed",String(category===startCategory));
      button.addEventListener("click",()=>{
        startCategory=category;
        renderStartCategories();renderStartGallery();renderStartProjects();
        requestAnimationFrame(fitStartThumbnails);
      });
      box.append(button);
    });
  }
  function renderStartGallery(){
    const grid=$("studio-start-grid");if(!grid)return;
    if(startGalleryLoading&&!startGalleryItems){
      grid.innerHTML='<div class="studio-start-skeleton" aria-hidden="true"></div>'.repeat(6);
      return;
    }
    if(startGalleryError&&!startGalleryItems){
      grid.innerHTML='<p class="studio-start-empty">Templates could not be loaded: '+esc(startGalleryError)+'</p>';
      return;
    }
    const items=(startGalleryItems||[]).slice().sort((a,b)=>{
      const ai=featuredTemplateNames.indexOf(a.name),bi=featuredTemplateNames.indexOf(b.name);
      if(ai!==-1||bi!==-1){if(ai===-1)return 1;if(bi===-1)return -1;return ai-bi;}
      return String(a.title||a.name||"").localeCompare(String(b.title||b.name||""));
    });
    const query=startQuery.trim().toLowerCase();
    const filtered=items.filter(item=>{
      if(startCategory!=="All"&&templateGroup(item)!==startCategory)return false;
      if(!query)return true;
      const hay=[item.name,item.title,item.industry,item.category,item.purpose,(item.tags||[]).join(" "),templateGroup(item)].join(" ").toLowerCase();
      return query.split(/\s+/).every(word=>hay.includes(word));
    });
    grid.innerHTML="";
    if(!filtered.length){
      const empty=document.createElement("p");empty.className="studio-start-empty";
      empty.textContent="No templates match your search. Try another word or choose All.";
      grid.append(empty);
      requestAnimationFrame(fitStartThumbnails);
      return;
    }
    const theme=document.documentElement.dataset.theme==="dark"?"dark":"light";
    filtered.forEach(item=>{
      const card=document.createElement("button");
      card.type="button";card.className="studio-start-template";card.dataset.templateName=item.name;
      card.setAttribute("aria-label","Use "+String(item.title||item.name)+" template");
      const thumb=document.createElement("span");thumb.className="studio-start-thumb";thumb.setAttribute("aria-hidden","true");
      const frame=document.createElement("iframe");
      frame.title=String(item.title||item.name)+" preview";
      frame.tabIndex=-1;frame.setAttribute("sandbox","");frame.setAttribute("inert","");
      frame.dataset.src="/api/design/templates/"+encodeURIComponent(item.name)+"/preview?theme="+theme;
      thumb.append(frame);
      const meta=document.createElement("span");meta.className="studio-start-meta";
      const strong=document.createElement("strong");strong.textContent=item.title||item.name;
      const small=document.createElement("small");
      small.textContent=(item.industry||"Template")+(item.category?" · "+item.category:"");
      meta.append(strong,small);
      const badge=document.createElement("span");badge.className="studio-start-badge";badge.textContent="Use template";
      card.append(thumb,meta,badge);
      card.addEventListener("click",()=>useTemplateFromGallery(item));
      grid.append(card);
    });
    observeStartThumbs();
    requestAnimationFrame(fitStartThumbnails);
  }
  function renderStartProjects(){
    const wrap=$("studio-start-projects-wrap");
    const grid=$("studio-start-projects");
    if(!wrap||!grid)return;
    if(startGalleryLoading&&!startProjectItems){wrap.hidden=true;return;}
    const query=startQuery.trim().toLowerCase();
    const items=(startProjectItems||[]).filter(project=>{
      if(startCategory!=="All"&&projectGroup(project)!==startCategory)return false;
      if(!query)return true;
      const hay=[project.name,project.title,project.category,project.purpose].join(" ").toLowerCase();
      return query.split(/\s+/).every(word=>hay.includes(word));
    });
    if(!items.length){wrap.hidden=true;grid.innerHTML="";return;}
    wrap.hidden=false;grid.innerHTML="";
    items.forEach(project=>{
      const card=document.createElement("button");
      card.type="button";card.className="studio-start-project";card.dataset.projectName=project.name;
      const cover=document.createElement("span");cover.className="studio-start-project-cover";
      cover.textContent=String(project.title||project.name||"P").trim().charAt(0).toUpperCase()||"P";
      cover.setAttribute("aria-hidden","true");
      const meta=document.createElement("span");meta.className="studio-start-meta";
      const strong=document.createElement("strong");strong.textContent=project.title||project.name;
      const small=document.createElement("small");small.textContent=project.purpose||project.category||"Starter project";
      meta.append(strong,small);
      const badge=document.createElement("span");badge.className="studio-start-badge";badge.textContent="Open editable project";
      card.append(cover,meta,badge);
      card.addEventListener("click",()=>useStarterProjectFromGallery(project));
      grid.append(card);
    });
  }
  async function ensureStartGallery(){
    if(startGalleryLoading||startGalleryItems)return;
    startGalleryLoading=true;startGalleryError="";
    renderStartGallery();renderStartProjects();
    try{
      const [templates,projects]=await Promise.all([
        request("/api/design/templates").catch(()=>[]),
        request("/api/design/projects").catch(()=>[])
      ]);
      startGalleryItems=Array.isArray(templates)?templates.filter(item=>item&&item.status==="approved"&&item.name):[];
      startProjectItems=Array.isArray(projects)?projects.filter(project=>project&&project.name&&(project.files||[]).some(file=>/\.html?$/i.test(file))):[];
    }catch(error){
      startGalleryError=error.message||"Please try again.";
      startGalleryItems=null;startProjectItems=null;
    }
    startGalleryLoading=false;
    renderStartCategories();renderStartGallery();renderStartProjects();
  }
  function resetForNewDesign(title="Untitled design"){
    clearSourceDraft();
    doc={id:uid(),title,theme:doc.theme||"light",nodes:[]};
    selectedId=null;sourceEdited=false;responsiveMode="desktop";activeInlineEdit=null;
    $("studio-js-code").value="";
    setActiveCodeTab("studio-html-code");
  }
  function closeStartPanel(){
    startVisible=false;startBrowsing=false;
    renderCanvas();
  }
  function openStartPanel(browse=false){
    startBrowsing=Boolean(browse);startVisible=true;
    ensureStartGallery();
    renderCanvas();
    $("studio-frame-wrap")?.scrollTo?.(0,0);
  }
  async function useTemplateFromGallery(item){
    const name=item?.name;
    if(!name)return;
    if(documentHasContent()&&!window.confirm("Replace the current design with \""+(item.title||name)+"\"? Save your current design first if you want to keep it."))return;
    try{
      const template=await loadLibraryTemplate(name);
      const theme=doc.theme||"light";
      clearSourceDraft();
      sourceEdited=false;
      $("studio-js-code").value="";
      setActiveCodeTab("studio-html-code");
      const node={id:uid(),type:"template",template_id:name,template_title:template.title||item.title||name,parent_id:null,styles:{},template_edits:{}};
      doc={id:uid(),title:String(template.title||item.title||"Untitled design").slice(0,100),theme,nodes:[node]};
      selectedId=node.id;responsiveMode="desktop";startVisible=false;startBrowsing=false;
      render();
      note("Started from "+node.template_title+". Double-click any text on the page to edit it directly.");
    }catch(error){note(error.message,true);}
  }
  async function useStarterProjectFromGallery(project){
    if(!project?.name)return;
    if(documentHasContent()&&!window.confirm("Replace the current design with \""+(project.title||project.name)+"\"? Save your current design first if you want to keep it."))return;
    try{
      const payload=await request("/api/design/projects/"+encodeURIComponent(project.name));
      const files=payload.files||{};
      const keys=Object.keys(files);
      const htmlName=files["index.html"]?"index.html":(files["Birthday.html"]?"Birthday.html":keys.find(file=>/\.html?$/i.test(file)));
      if(!htmlName)throw new Error("This starter has no HTML page to preview.");
      const cssName=keys.find(file=>/\.css$/i.test(file));
      const jsName=keys.find(file=>/\.js$/i.test(file));
      startVisible=false;startBrowsing=false;
      document.dispatchEvent(new CustomEvent("goks-load-starter-project",{detail:{
        title:payload.title||project.title,
        html:files[htmlName]||"",
        css:cssName?files[cssName]:"",
        js:jsName?files[jsName]:""
      }}));
    }catch(error){note(error.message,true);}
  }
  function startBlankDesign(){
    if(documentHasContent()&&!window.confirm("Replace the current design with a blank page? Save your current design first if you want to keep it."))return;
    if(documentHasContent())resetForNewDesign();
    startVisible=false;startBrowsing=false;
    render();renderSourcePreview();
    note("Blank canvas ready. Add blocks from the left panel, or open Templates any time.");
  }
  function startBusinessSiteFlow(){
    if(documentHasContent()&&!window.confirm("Replace the current design and set up a new business website?"))return;
    if(documentHasContent())resetForNewDesign();
    startVisible=false;startBrowsing=false;
    render();renderSourcePreview();
    const form=$("studio-site-form");
    if(form){form.hidden=false;form.scrollIntoView?.({block:"nearest"});}
    $("studio-brand")?.focus();
    note("Enter your business name, what you do and a contact email. Then choose Create 3 pages.");
  }
  function templatePropertiesPanel(node){
    const frag=document.createDocumentFragment();
    const title=document.createElement("h3");title.textContent="Page template";frag.append(title);
    const info=document.createElement("div");info.className="studio-template-info";
    const name=document.createElement("strong");name.textContent=node.template_title||node.template_id||"Page template";
    info.append(name);
    const template=templateCache.get(node.template_id);
    if(template?.purpose){const purpose=document.createElement("p");purpose.textContent=template.purpose;info.append(purpose);}
    frag.append(info);
    const hint=document.createElement("p");hint.className="studio-template-hint";
    hint.innerHTML="<strong>Double-click any text</strong> on the page to edit it directly. Press Enter to save or Escape to cancel.";
    frag.append(hint);
    const edits=node.template_edits&&typeof node.template_edits==="object"?Object.keys(node.template_edits).filter(key=>typeof node.template_edits[key]==="string"):[];
    const status=document.createElement("p");status.className="studio-template-edits";
    status.textContent=edits.length?edits.length+" text "+(edits.length===1?"edit":"edits")+" applied":"No text edits yet. Try double-clicking a heading or paragraph.";
    frag.append(status);
    const actions=document.createElement("div");actions.className="studio-template-actions";
    const reset=document.createElement("button");reset.type="button";reset.className="studio-action";
    reset.textContent="Reset text to template";reset.disabled=!edits.length;
    reset.onclick=()=>{
      if(!edits.length)return;
      if(!window.confirm("Reset all edited text back to the original template?"))return;
      const target=doc.nodes.find(item=>item.id===node.id);
      if(target)delete target.template_edits;
      render();
      note("Template text reset to the original copy.");
    };
    const choose=document.createElement("button");choose.type="button";choose.className="studio-action";
    choose.textContent="Choose another template";choose.onclick=()=>openStartPanel(true);
    const duplicate=document.createElement("button");duplicate.type="button";duplicate.className="studio-action";
    duplicate.textContent="Duplicate template";duplicate.onclick=()=>duplicateNodeTree(node.id);
    const remove=document.createElement("button");remove.type="button";remove.className="studio-action";
    remove.textContent="Delete template";remove.onclick=()=>deleteNodeTree(node.id);
    actions.append(reset,choose,duplicate,remove);frag.append(actions);
    return frag;
  }
  function layoutPreview() {
    const wrap = $("studio-frame-wrap");
    const stage = $("studio-frame-stage");
    const frame = $("studio-frame");
    if (!wrap || !stage || !frame) return;
    const wrapStyle = getComputedStyle(wrap);
    const padding = (parseFloat(wrapStyle.paddingLeft) || 0) + (parseFloat(wrapStyle.paddingRight) || 0);
    const available = Math.max(1, wrap.clientWidth - padding - 8);
    const fitScale = Math.min(1, available / viewportWidth);
    const scale = fitScale * (zoomPercent / 100);
    const frameHeight = 900;
    stage.style.position = "relative";
    stage.style.flex = "0 1 auto";
    stage.style.minWidth = "0";
    stage.style.maxWidth = available + "px";
    stage.style.boxSizing = "border-box";
    stage.style.width = Math.min(available, Math.round(viewportWidth * scale)) + "px";
    wrap.style.justifyContent = scale * viewportWidth > available ? "flex-start" : "center";
    stage.style.height = Math.round(frameHeight * scale) + "px";
    frame.style.position = "absolute";
    frame.style.top = "0";
    frame.style.left = "0";
    frame.style.width = viewportWidth + "px";
    frame.style.height = frameHeight + "px";
    frame.style.maxWidth = "none";
    frame.style.transformOrigin = "top left";
    frame.style.transform = "scale(" + scale + ")";
    stage.dataset.scale = String(scale);
    fitStartThumbnails();
  }
  function renderCanvas() {
    if(activeInlineEdit)stopInlineTextEdit(true);
    recordDocumentChange();
    const frame = $("studio-frame");
    const markup = makeDocumentHTML(true);
    frame.style.width = viewportWidth + "px";
    frame.style.maxWidth = "none";
    const wrapperTag = doc.nodes.some(node=>node.type==="template") ? "div" : "main";
    const wrapperClass = wrapperTag==="div" ? "studio-page studio-page-library" : "studio-page";
    frame.srcdoc = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>' + studioCSS + "\n" + embeddedLibraryCSS() + "\n" + responsivePreviewCSS() + "\n" + canvasEditingCSS + '</style></head><body><' + wrapperTag + ' class="' + wrapperClass + '">' + markup + '</' + wrapperTag + '></body></html>';
    syncStartScreen();
    layoutPreview();
    frame.onload = () => {
      layoutPreview();
      try {
        const frameDoc=frame.contentDocument;
        frameDoc.addEventListener("click",(event)=>{
          if(event.target.closest("[contenteditable='true']"))return;
          const pageLink=event.target.closest("[data-studio-page-target]");
          if(pageLink){event.preventDefault();activatePage(pageLink.dataset.studioPageTarget);return;}
          const node=event.target.closest("[data-studio-id]");
          if(node){
            event.preventDefault();
            if(node.dataset.studioId!==selectedId){
              selectedId=node.dataset.studioId;
              frameDoc.querySelectorAll(".studio-selected").forEach(element=>element.classList.remove("studio-selected"));
              node.classList.add("studio-selected");
              renderProperties();renderLayers();
            }
          }
        });
        frameDoc.addEventListener("dblclick",(event)=>{
          const target=event.target.closest("[data-goks-edit]");
          if(!target)return;
          if(activeInlineEdit&&activeInlineEdit.element===target)return;
          event.preventDefault();
          const node=editableNodeForElement(target);
          if(!node)return;
          if(selectedId!==node.id){
            selectedId=node.id;
            frameDoc.querySelectorAll(".studio-selected").forEach(element=>element.classList.remove("studio-selected"));
            target.closest("[data-studio-id]")?.classList.add("studio-selected");
            renderProperties();renderLayers();
          }
          startInlineTextEdit(target,node);
        });
        frameDoc.addEventListener("pointerdown",(event)=>{
          if(event.target.closest("[contenteditable='true']"))return;
          const selected=event.target.closest("[data-studio-id]");
          if(!selected||selected.dataset.studioId!==selectedId)return;
          const bounds=selected.getBoundingClientRect();
          if(event.clientX<bounds.right-18||event.clientY<bounds.bottom-18)return;
          const target=selected.querySelector("img[data-goks-style-id]")||selected;
          const targetBounds=target.getBoundingClientRect();
          const startX=event.clientX,startY=event.clientY,startW=targetBounds.width,startH=targetBounds.height;
          if(startW<8||startH<8)return;
          event.preventDefault();
          const move=moveEvent=>{
            target.style.width=Math.max(32,Math.round(startW+moveEvent.clientX-startX))+"px";
            target.style.height=Math.max(32,Math.round(startH+moveEvent.clientY-startY))+"px";
            if(target.tagName==="IMG")target.style.maxWidth="none";
          };
          const finish=finishEvent=>{
            frameDoc.removeEventListener("pointermove",move);
            frameDoc.removeEventListener("pointerup",finish);
            frameDoc.removeEventListener("pointercancel",finish);
            const node=doc.nodes.find(item=>item.id===selectedId);if(!node)return;
            setNodeStyle(node,"width",Math.max(32,Math.round(startW+finishEvent.clientX-startX))+"px");
            setNodeStyle(node,"height",Math.max(32,Math.round(startH+finishEvent.clientY-startY))+"px");
            renderProperties();note("Element resized. Check the phone and tablet previews as well.");
          };
          frameDoc.addEventListener("pointermove",move);
          frameDoc.addEventListener("pointerup",finish);
          frameDoc.addEventListener("pointercancel",finish);
        });
        let draggedId=null;
        frameDoc.addEventListener("dragstart",(event)=>{
          if(event.target.closest("[contenteditable='true']")||activeInlineEdit){event.preventDefault();return;}
          const node=event.target.closest("[data-studio-id]");if(!node)return;
          draggedId=node.dataset.studioId;event.dataTransfer.effectAllowed="move";event.dataTransfer.setData("text/plain",draggedId);
          node.classList.add("studio-dragging");
        });
        frameDoc.addEventListener("dragend",()=>{
          draggedId=null;frameDoc.querySelectorAll(".studio-drop-target,.studio-dragging").forEach(node=>node.classList.remove("studio-drop-target","studio-dragging"));
        });
        frameDoc.addEventListener("dragover",(event)=>{
          const target=event.target.closest("[data-studio-id]");
          if(target&&draggedId&&target.dataset.studioId!==draggedId){event.preventDefault();target.classList.add("studio-drop-target");}
        });
        frameDoc.addEventListener("dragleave",(event)=>{
          const target=event.target.closest("[data-studio-id]");
          if(target&&!target.contains(event.relatedTarget))target.classList.remove("studio-drop-target");
        });
        frameDoc.addEventListener("drop",(event)=>{
          const target=event.target.closest("[data-studio-id]");
          const moving=event.dataTransfer.getData("text/plain")||draggedId;
          if(!target||!moving||moving===target.dataset.studioId)return;
          event.preventDefault();moveNode(moving,target.dataset.studioId,target.dataset.studioType==="section");
        });
      } catch (_) {}
    };
    updateCode();
  }
  function label(text, input) {
    const wrap = document.createElement("label");
    wrap.className = "studio-field";
    const span = document.createElement("span");
    span.textContent = text;
    wrap.append(span, input);
    return wrap;
  }
  function input(type, value) {
    const node = document.createElement("input");
    node.type = type;
    node.value = value ?? "";
    return node;
  }
  function renderLayerBranch(node) {
    const li=document.createElement("li");li.className="studio-layer-item";
    const row=document.createElement("div");row.className="studio-layer-row"+(node.id===selectedId?" selected":"");row.draggable=true;row.dataset.id=node.id;
    const grip=document.createElement("span");grip.className="studio-layer-grip";grip.textContent="⠿";grip.setAttribute("aria-hidden","true");
    const choose=document.createElement("button");choose.type="button";choose.className="studio-layer-name";
    choose.textContent=node.type==="heading"||node.type==="paragraph"||node.type==="button"?node.text||node.type:node.type==="product"?(node.alt||"Product card"):node.type==="image"?(node.alt||"Image"):node.type==="template"?(node.template_title||"Page template"):node.type==="library_component"?(node.library_component_title||"Design-system component"):node.type==="shape"?"Shape":node.type==="divider"?"Divider":node.type==="logo"?"Logo":node.text||"Section";
    choose.title=node.type+" · "+(node.text||node.alt||node.type);choose.setAttribute("aria-pressed",String(node.id===selectedId));choose.onclick=()=>selectNode(node.id);
    const count=descendantsOf(node.id).length;const meta=document.createElement("small");meta.className="studio-layer-count";meta.textContent=count?String(count):"";
    row.append(grip,choose,meta);
    row.addEventListener("dragstart",event=>{event.dataTransfer.setData("text/plain",node.id);event.dataTransfer.effectAllowed="move";li.classList.add("dragging");});
    row.addEventListener("dragend",()=>li.classList.remove("dragging"));
    row.addEventListener("dragover",event=>{if(event.dataTransfer.types.includes("text/plain")){event.preventDefault();li.classList.add("drop-target");}});
    row.addEventListener("dragleave",()=>li.classList.remove("drop-target"));
    row.addEventListener("drop",event=>{event.preventDefault();li.classList.remove("drop-target");const moving=event.dataTransfer.getData("text/plain");if(moving&&moving!==node.id)moveNode(moving,node.id,node.type==="section");});
    li.append(row);
    const childNodes=childrenOf(node.id);
    if(childNodes.length){const list=document.createElement("ul");list.className="studio-layer-children";childNodes.forEach(child=>list.append(renderLayerBranch(child)));li.append(list);}
    return li;
  }
  function renderLayers() {
    const box=$("studio-layers");if(!box)return;
    box.innerHTML="";const roots=childrenOf(null);
    if(!roots.length){const empty=document.createElement("p");empty.className="studio-props-empty";empty.textContent="Your design is empty. Add an element above.";box.append(empty);return;}
    const list=document.createElement("ul");list.className="studio-layer-tree";
    roots.forEach(node=>list.append(renderLayerBranch(node)));
    list.addEventListener("dragover",event=>{if(event.target===list&&event.dataTransfer.types.includes("text/plain"))event.preventDefault();});
    list.addEventListener("drop",event=>{if(event.target===list){event.preventDefault();const id=event.dataTransfer.getData("text/plain");if(id)moveNode(id,null,false);}});
    box.append(list);
  }
  function renderProperties() {
    const box=$("studio-properties");box.innerHTML="";
    const node=currentNode();
    if(!node){
      const empty=document.createElement("div");empty.className="studio-props-empty";
      empty.textContent=doc.nodes.length
        ?"Select an element on the canvas to edit its content and appearance."
        :"Nothing selected yet. Double-click text inside a template, or add blocks from the left panel.";
      box.append(empty);return;
    }
    if(node.type==="template"){box.append(templatePropertiesPanel(node));return;}
    const title=document.createElement("h3");title.textContent="Selected "+node.type;box.append(title);

    const mode=document.createElement("select");mode.className="studio-breakpoint-select";
    [["desktop","Desktop styles"],["tablet","Tablet styles"],["mobile","Phone styles"]].forEach(([value,labelText])=>{
      const option=document.createElement("option");option.value=value;option.textContent=labelText;mode.append(option);
    });
    mode.value=responsiveMode;
    mode.addEventListener("change",()=>{responsiveMode=mode.value;renderProperties();});
    box.append(label("Edit for screen size",mode));
    const hint=document.createElement("small");hint.className="studio-field-hint";
    hint.textContent=responsiveMode==="desktop"?"These are the main layout settings.": "These settings override desktop only at this screen size.";
    box.append(hint);
    const styles=()=>styleSet(node);

    const textInput=document.createElement(node.type==="paragraph"?"textarea":"input");
    if(textInput.tagName==="INPUT")textInput.type="text";
    textInput.value=node.text||"";
    textInput.addEventListener("input",()=>{node.text=textInput.value;renderCanvas();});
    if(["heading","paragraph","button","section","shape"].includes(node.type))box.append(label(node.type==="shape"?"Accessible shape label (optional)":"Text / content",textInput));

    if(node.type==="button"){
      const href=input("text",node.href||"");
      href.placeholder="https://example.com or #section";
      href.addEventListener("change",()=>{
        const value=href.value.trim();
        if(value&&!/^(https:\/\/|mailto:|tel:|#|(?:pages\/)?[a-z0-9]+(?:-[a-z0-9]+)*\.html$)/i.test(value)){
          note("Use an HTTPS link, an email/phone link, a page file, or a section anchor.",true);href.value=node.href||"";return;
        }
        node.href=value;renderCanvas();
      });
      box.append(label("Button link / destination",href));
    }

    if(node.type==="shape"){
      const kind=document.createElement("select");
      [["rectangle","Rectangle"],["ellipse","Circle / oval"]].forEach(([value,name])=>{const option=document.createElement("option");option.value=value;option.textContent=name;kind.append(option);});
      kind.value=node.shape_kind||"rectangle";kind.addEventListener("change",()=>{node.shape_kind=kind.value;renderCanvas();});
      box.append(label("Shape",kind));
    }

    if(node.type==="logo"){
      const mark=document.createElement("select");
      [["circle","Circle badge"],["rounded","Rounded square"],["hexagon","Hexagon"],["none","Wordmark only"]].forEach(([value,name])=>{const option=document.createElement("option");option.value=value;option.textContent=name;mark.append(option);});
      mark.value=node.logo_mark||"circle";mark.addEventListener("change",()=>{node.logo_mark=mark.value;renderCanvas();});
      box.append(label("Mark shape",mark));
      const letters=input("text",node.text||"");letters.placeholder="e.g. AB or your brand";letters.maxLength=12;
      letters.addEventListener("input",()=>{node.text=letters.value;renderCanvas();});
      box.append(label("Letters or wordmark",letters));
      const alt=input("text",node.alt||"");alt.placeholder="Describe the logo for screen readers";
      alt.addEventListener("input",()=>{node.alt=alt.value;renderCanvas();});
      box.append(label("Accessible name",alt));
      const bg=input("text",node.logo_bg||"#123c42");bg.placeholder="#123c42";
      bg.addEventListener("change",()=>{if(/^#[0-9a-fA-F]{6}$/.test(bg.value.trim())){node.logo_bg=bg.value.trim();renderCanvas();}else{note("Use a 6-digit hex colour such as #123c42.",true);bg.value=node.logo_bg;}});
      box.append(label("Badge colour",bg));
      const fg=input("text",node.logo_fg||"#a8edce");fg.placeholder="#a8edce";
      fg.addEventListener("change",()=>{if(/^#[0-9a-fA-F]{6}$/.test(fg.value.trim())){node.logo_fg=fg.value.trim();renderCanvas();}else{note("Use a 6-digit hex colour such as #a8edce.",true);fg.value=node.logo_fg;}});
      box.append(label("Letter colour",fg));
      const download=document.createElement("button");download.type="button";download.className="studio-action";
      download.textContent="Download SVG file";
      download.onclick=()=>{
        const svg=logoSVG(node).replace(' style="display:block;width:100%;height:auto"',' width="512" height="512"');
        const blob=new Blob([svg],{type:"image/svg+xml"});
        const url=URL.createObjectURL(blob);
        const link=document.createElement("a");
        link.href=url;link.download=((doc.title||"logo").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"")||"logo")+".svg";
        document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
        note("Logo SVG downloaded. Use it anywhere: favicon, docs, social profiles.");
      };
      box.append(download);
    }

    if(node.type==="image"||node.type==="product"){
      const alt=input("text",node.alt||"");alt.placeholder="Describe the image";
      alt.addEventListener("input",()=>{node.alt=alt.value;renderCanvas();});
      box.append(label("Image description (alt text)",alt));
      const source=input("url",node.src||"");source.placeholder="https://…";
      source.addEventListener("change",()=>{node.src=source.value;renderCanvas();});
      box.append(label("Image URL",source));
      if(node.attribution){const attribution=document.createElement("p");attribution.className="studio-muted-link";attribution.textContent=node.attribution;box.append(attribution);}
      const mediaButton=document.createElement("button");mediaButton.type="button";mediaButton.className="studio-action";
      mediaButton.textContent="Browse image library";mediaButton.onclick=()=>$("studio-media-search").focus();box.append(mediaButton);
      const fit=document.createElement("select");
      [["contain","Fit entire image"],["cover","Fill frame (crop)"],["fill","Stretch to frame"],["scale-down","Fit without enlarging"]].forEach(([value,name])=>{
        const option=document.createElement("option");option.value=value;option.textContent=name;fit.append(option);
      });
      fit.value=styleValue(node,"objectFit","contain");
      fit.addEventListener("change",()=>setNodeStyle(node,"objectFit",fit.value));
      box.append(label("Image fit",fit));
      const frameHeight=input("text",styleValue(node,"height","320px"));
      frameHeight.placeholder="e.g. 320px or auto";
      frameHeight.addEventListener("change",()=>{
        const value=frameHeight.value.trim();
        if(!/^(auto|\\d+(?:\\.\\d+)?(?:px|rem|vh|vw|%))$/.test(value)){
          note("Use auto, px, rem, vh, vw or % for image height.",true);
          frameHeight.value=styleValue(node,"height","320px");
          return;
        }
        setNodeStyle(node,"height",value);
      });
      box.append(label("Image frame height",frameHeight));
    }

    if(["heading","paragraph","button","product"].includes(node.type)){
      const size=input("text",styleValue(node,"fontSize",node.type==="heading"?"48px":"16px"));size.placeholder="e.g. 24px";
      size.addEventListener("change",()=>{const value=size.value.trim();if(!/^\d+(?:\.\d+)?(?:px|rem|em|%)$/.test(value)){note("Use a font size such as 24px or 2rem.",true);size.value=styleValue(node,"fontSize","");return;}setNodeStyle(node,"fontSize",value);});
      box.append(label("Font size",size));
    }

    if(!["image","divider"].includes(node.type)){
      const color=input("color",normalColor(styleValue(node,"color"),"#17232b"));
      color.addEventListener("input",()=>setNodeStyle(node,"color",color.value));
      box.append(label("Text / line colour",color));
    }
    if(!["image","divider"].includes(node.type)){
      const background=input("color",normalColor(styleValue(node,"backgroundColor"),node.type==="shape"?"#b6c7ce":"#ffffff"));
      background.addEventListener("input",()=>setNodeStyle(node,"backgroundColor",background.value));
      box.append(label("Background",background));
    }
    if(["heading","paragraph","button","section","product","shape"].includes(node.type)){
      const align=document.createElement("select");
      [["left","Left"],["center","Centre"],["right","Right"]].forEach(([value,name])=>{const option=document.createElement("option");option.value=value;option.textContent=name;align.append(option);});
      align.value=styleValue(node,"textAlign","left");
      align.addEventListener("change",()=>setNodeStyle(node,"textAlign",align.value));
      box.append(label("Text alignment",align));
    }

    const spacingControls=[
      ["Padding","padding"],["Corner radius","borderRadius"],["Width","width"],["Height","height"],
      ["Minimum width","minWidth"],["Minimum height","minHeight"],["Maximum width","maxWidth"],["Spacing","gap"]
    ];
    spacingControls.forEach(([caption,key])=>{
      const field=input("text",styleValue(node,key,""));
      field.placeholder=key==="width"||key==="maxWidth"?"100%":key==="gap"?"16px":"e.g. 160px";
      field.addEventListener("change",()=>{
        const value=field.value.trim();
        if(value&&!/^(?:-?\d+(?:\.\d+)?(?:px|rem|em|%|vh|vw)?|auto|min-content|max-content|fit-content)$/i.test(value)){
          note("Use a CSS size such as 160px, 1rem or 100%.",true);field.value=styleValue(node,key,"");return;
        }
        setNodeStyle(node,key,value);
      });
      box.append(label(caption,field));
    });

    if(responsiveMode!=="desktop"){
      const reset=document.createElement("button");reset.type="button";reset.className="studio-action";reset.textContent="Reset "+(responsiveMode==="mobile"?"phone":"tablet")+" overrides";
      reset.onclick=()=>{if(node.responsive)delete node.responsive[responsiveMode];renderProperties();renderCanvas();note("Responsive overrides reset. Desktop styles are active again.");};
      box.append(reset);
    }
    const duplicate=document.createElement("button");duplicate.type="button";duplicate.className="studio-action";duplicate.textContent="Duplicate with children";
    duplicate.onclick=()=>duplicateNodeTree(node.id);box.append(duplicate);
    const remove=document.createElement("button");remove.type="button";remove.className="studio-action";remove.textContent="Delete selected element";
    remove.onclick=()=>deleteNodeTree(node.id);box.append(remove);
  }
  function normalColor(value, fallback) {
    const v = String(value || fallback);
    return /^#[0-9a-f]{6}$/i.test(v) ? v : fallback;
  }
  function render() {
    ensureDocumentPages();renderPageTabs();
    $('studio-site-form').hidden = doc.pages.length !== 1 || doc.nodes.length !== 0 || sourceEdited;
    $("studio-doc-title").value = doc.title;
    $("studio-frame").title = doc.title + " preview";
    renderProperties();
    renderLayers();
    // Keep the source snapshot in step with structural visual edits unless
    // the user is actively editing source code.
    updateCode();
    renderCanvas();
  }

  async function loadLibraryTemplate(name) {
    if(templateCache.has(name))return templateCache.get(name);
    const item=await request("/api/design/templates/"+encodeURIComponent(name));
    if(item.status!=="approved"||!item.html||!item.preview_css)throw new Error("This page template is not approved for insertion.");
    templateCache.set(name,item);return item;
  }
  async function loadLibraryComponent(name) {
    if(libraryComponentCache.has(name))return libraryComponentCache.get(name);
    const item=await request("/api/design/components/"+encodeURIComponent(name));
    if(item.status!=="approved"||!item.html||typeof item.preview_css!=="string")throw new Error("This component is not approved for insertion.");
    libraryComponentCache.set(name,item);return item;
  }
  async function hydrateLibraryNodesFor(nodes) {
    const templates=[...new Set(nodes.filter(node=>node.type==="template").map(node=>node.template_id).filter(Boolean))];
    const components=[...new Set(nodes.filter(node=>node.type==="library_component").map(node=>node.library_component_id).filter(Boolean))];
    await Promise.all([...templates.map(loadLibraryTemplate),...components.map(loadLibraryComponent)]);
  }
  async function hydrateLibraryNodes() {
    try { await hydrateLibraryNodesFor(doc.nodes);render(); }
    catch(error){note("Some saved design-library blocks could not be loaded: "+error.message,true);}
  }
  async function loadTemplates() {
    const select=$("studio-template-select");if(!select)return;
    const thumb = $('studio-template-thumb');
    const frame = thumb.querySelector('iframe');
    thumb.hidden = true;
    select.onchange = () => {
      thumb.hidden = !select.value;
      if (!select.value) return;
      const theme = document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light';
      frame.src = `/api/design/templates/${encodeURIComponent(select.value)}/preview?theme=${theme}`;
      frame.style.transform = `scale(${thumb.clientWidth / 1024})`;
    };
    try {
      const items=await request("/api/design/templates");
      select.innerHTML="";
      const first=document.createElement("option");first.value="";first.textContent="Choose a page template…";select.append(first);
      items.filter(item=>item.status==="approved").forEach(item=>{const option=document.createElement("option");option.value=item.name;option.textContent=item.title+" · "+item.industry;select.append(option);});
    }catch(error){note("Page templates could not be loaded: "+error.message,true);}
  }
  async function insertSelectedTemplate() {
    const name=$("studio-template-select")?.value;
    if(!name){note("Choose a page template first.",true);return;}
    try {
      const template=await loadLibraryTemplate(name);
      const node={id:uid(),type:"template",template_id:name,template_title:template.title,parent_id:null,styles:{}};
      doc.nodes.push(node);selectedId=node.id;render();
      note("Added "+template.title+" from the approved page-template library.");
    }catch(error){note(error.message,true);}
  }
  async function loadLibraryComponents() {
    const select=$("studio-library-component-select");if(!select)return;
    try {
      const items=await request("/api/design/components");
      select.innerHTML="";
      const first=document.createElement("option");first.value="";first.textContent="Choose a design-system component…";select.append(first);
      items.filter(item=>item.status==="approved").forEach(item=>{
        const option=document.createElement("option");option.value=item.name;
        option.textContent=item.title+" · "+item.category;select.append(option);
      });
    }catch(error){note("Design-system components could not be loaded: "+error.message,true);}
  }
  async function insertSelectedLibraryComponent() {
    const name=$("studio-library-component-select")?.value;
    if(!name){note("Choose a design-system component first.",true);return;}
    try {
      const component=await loadLibraryComponent(name);
      const node={id:uid(),type:"library_component",library_component_id:name,
        library_component_title:component.title,parent_id:null,styles:{}};
      doc.nodes.push(node);selectedId=node.id;render();
      note("Added "+component.title+" from the approved component library.");
    }catch(error){note(error.message,true);}
  }
  function alignSelected(alignment) {
    const node=currentNode();
    if(!node){note("Select a layer before using alignment controls.",true);return;}
    node.styles={...(node.styles||{})};
    if(node.type==="section"||node.type==="template"||node.type==="library_component"){
      node.styles.textAlign=alignment;
    }else{
      node.styles.display="table";node.styles.width="fit-content";node.styles.maxWidth="100%";
      node.styles.margin=alignment==="left"?"0 auto 0 0":alignment==="right"?"0 0 0 auto":"0 auto";
      node.styles.textAlign=alignment;
    }
    render();note("Selected layer aligned "+alignment+".");
  }
  function updateZoomUI() {
    const slider=$("studio-zoom"),output=$("studio-zoom-value");
    if(slider)slider.value=String(zoomPercent);
    if(output)output.textContent=zoomPercent+"%";
    if($("studio-zoom-out"))$("studio-zoom-out").disabled=zoomPercent<=50;
    if($("studio-zoom-in"))$("studio-zoom-in").disabled=zoomPercent>=150;
  }
  function setZoom(value) {
    zoomPercent=Math.max(50,Math.min(150,Math.round(Number(value)/10)*10));
    updateZoomUI();layoutPreview();
  }
  function renderReusableComponents() {
    const box=$("studio-component-list");if(!box)return;
    const query=($("studio-component-search")?.value||"").trim().toLowerCase();
    const items=availableComponents.filter(item=>!query||(item.title+" "+item.name).toLowerCase().includes(query));
    box.innerHTML="";
    if(!items.length){box.textContent=availableComponents.length?"No reusable components match this search.":"No reusable components saved yet.";return;}
    items.forEach(item=>{
      const row=document.createElement("div");row.className="studio-component-row";
      const name=document.createElement("span");name.textContent=item.title+" · v"+item.version+" · "+item.elements+" layers";
      const button=document.createElement("button");button.type="button";button.className="mini";button.textContent="Insert";
      button.onclick=()=>insertReusableComponent(item.name);
      row.append(name,button);box.append(row);
    });
  }

  function addNode(type) {
    const samples = {
      section:{text:"Add a section headline or supporting copy",styles:{backgroundColor:"#f0ede6",padding:"30px",borderRadius:"16px"}},
      heading:{text:"Your next headline",styles:{fontSize:"42px",fontWeight:"700",color:"#17232b"}},
      paragraph:{text:"Add a short, useful description to help people understand this section.",styles:{fontSize:"16px",color:"#64727a"}},
      button:{text:"Shop now",styles:{backgroundColor:"#17232b",color:"#ffffff",padding:"13px 20px",borderRadius:"999px"}},
      image:{text:"",alt:"Describe this image",src:"",styles:{width:"100%",height:"320px",borderRadius:"14px",objectFit:"contain"}},
      product:{text:"",alt:"Product name",src:"",styles:{width:"100%",height:"300px",borderRadius:"14px",objectFit:"contain"}},
      shape:{text:"",shape_kind:"rectangle",styles:{width:"160px",height:"100px",backgroundColor:"#b6c7ce",borderRadius:"8px"}},
      logo:{text:"AB",logo_mark:"circle",logo_bg:"#123c42",logo_fg:"#a8edce",alt:"Brand logo",styles:{width:"96px"}},
      divider:{text:"",styles:{width:"100%",height:"1px",borderColor:"#cbd5d9"}}
    };
    const selected=currentNode();
    const parent_id=selected?.type==="section"?selected.id:(selected?.parent_id||null);
    const node = {id:uid(),type,parent_id,...samples[type]};
    const at=selected?doc.nodes.indexOf(selected)+1:doc.nodes.length;
    doc.nodes.splice(Math.max(0,at),0,node);selectedId=node.id;render();
    syncVisualInsertionToSource(node);
  }
  function insertAsset(asset) {
    const add = async () => {
      if (asset.provider === "unsplash") {
        await request("/api/design/assets/unsplash-use", {method:"POST",body:JSON.stringify({download_location:asset.download_location})});
      }
      const current=currentNode();
      const imageData={src:asset.src,alt:asset.title||asset.alt||"Product or lifestyle image",
        provider:asset.provider||"",attribution:asset.attribution||"",creator:asset.creator||"",
        source_url:asset.source_url||"",creator_url:asset.creator_url||"",
        license:asset.license||"",license_url:asset.license_url||""};
      if(current && (current.type==="image" || current.type==="product")) {
        Object.assign(current,imageData);
        current.styles={...(current.styles||{}),width:"100%",height:current.styles?.height||"320px",
          maxWidth:"100%",objectFit:current.styles?.objectFit||"contain"};
      } else {
        const node={id:uid(),type:"image",text:"",...imageData,
          styles:{width:"100%",height:"320px",maxWidth:"100%",borderRadius:"14px",objectFit:"contain"}};
        node.parent_id=currentNode()?.type==="section"?currentNode().id:(currentNode()?.parent_id||null);
        doc.nodes.push(node); selectedId=node.id;
      }
      render();
      syncVisualInsertionToSource(doc.nodes.find(node => node.id === selectedId));
      note("Image added to the selected element. Its source, creator credit and editable HTML are retained.");
    };
    add().catch((error)=>note(error.message,true));
  }
  const providerLabels={openverse:"Openverse",wikimedia:"Wikimedia Commons",met:"The Met",nasa:"NASA",unsplash:"Unsplash"};
  let previewReturnFocus=null;
  function assetLinks(asset){
    const links=[];
    if(asset.creator_url)links.push(["Creator",asset.creator_url]);
    if(asset.source_url)links.push(["Source",asset.source_url]);
    if(asset.license_url)links.push([asset.license||"Licence",asset.license_url]);
    return links;
  }
  function appendAssetLinks(container,asset){
    assetLinks(asset).forEach(([label,href])=>{
      const a=document.createElement("a");a.href=href;a.target="_blank";a.rel="noopener noreferrer";
      a.textContent=label;a.title=label+" (opens in a new tab)";container.append(a);
    });
    return container;
  }
  function closeAssetPreview(){
    const existing=document.getElementById("studio-asset-preview");
    if(!existing)return;
    if(existing._keyHandler)document.removeEventListener("keydown",existing._keyHandler);
    existing.remove();
    if(previewReturnFocus&&previewReturnFocus.isConnected)previewReturnFocus.focus();
    previewReturnFocus=null;
  }
  function openAssetPreview(asset,trigger){
    closeAssetPreview();
    previewReturnFocus=trigger||document.activeElement;
    const overlay=document.createElement("div");overlay.className="studio-preview-backdrop";overlay.id="studio-asset-preview";
    overlay.setAttribute("role","dialog");overlay.setAttribute("aria-modal","true");
    overlay.setAttribute("aria-label",asset.title||"Image preview");
    const panel=document.createElement("div");panel.className="studio-preview-panel";
    const head=document.createElement("div");head.className="studio-preview-head";
    const title=document.createElement("strong");title.textContent=asset.title||asset.alt||"Image preview";
    const close=document.createElement("button");close.type="button";close.className="studio-preview-close";close.textContent="Close preview";close.setAttribute("aria-label","Close image preview");
    close.onclick=closeAssetPreview;head.append(title,close);
    const stage=document.createElement("div");stage.className="studio-preview-stage";
    const img=document.createElement("img");img.src=asset.src||asset.thumbnail||"";img.alt=asset.title||asset.alt||"Full-size image preview";img.decoding="async";
    const status=document.createElement("p");status.className="studio-preview-status";status.setAttribute("role","status");
    if(!img.src){status.textContent="This result has no preview image.";stage.append(status);}
    else{
      status.textContent="Loading full-size image…";
      img.onload=()=>{status.textContent="";};
      img.onerror=()=>{status.textContent="The full-size image could not load. Open the source link below to view it on the provider's site.";img.replaceWith(status);};
      stage.append(img,status);
    }
    const info=document.createElement("div");info.className="studio-preview-info";
    const byline=document.createElement("span");byline.textContent=(asset.creator||providerLabels[asset.provider]||"Unknown creator")+(asset.provider?" · "+(providerLabels[asset.provider]||asset.provider):"");
    const licence=document.createElement("span");licence.textContent=(asset.provider==="unsplash"?"Unsplash License":asset.license||"Check licence")+(asset.hotlink_required?" · hotlinked":"");
    const links=document.createElement("div");links.className="studio-media-links";appendAssetLinks(links,asset);
    const actions=document.createElement("div");actions.className="studio-preview-actions";
    const use=document.createElement("button");use.type="button";use.className="mini";use.textContent="Use in design";
    use.onclick=()=>{insertAsset(asset);closeAssetPreview();};
    actions.append(use);
    info.append(byline,licence);if(links.childElementCount)info.append(links);info.append(actions);
    panel.append(head,stage,info);overlay.append(panel);document.body.append(overlay);
    const keyHandler=(event)=>{if(event.key==="Escape"){event.preventDefault();closeAssetPreview();}};
    overlay._keyHandler=keyHandler;document.addEventListener("keydown",keyHandler);
    overlay.addEventListener("click",(event)=>{if(event.target===overlay)closeAssetPreview();});
    close.focus();
  }
  function renderAssets(results) {
    closeAssetPreview();
    const box=$("studio-media-results");box.innerHTML="";
    if(!results.length){box.textContent="No images matched. Try another search or use a local upload.";return;}
    results.forEach((asset)=>{
      const card=document.createElement("article");card.className="studio-media-card";
      const thumb=document.createElement("button");thumb.type="button";thumb.className="studio-media-thumb";
      thumb.setAttribute("aria-label","Open larger preview of "+(asset.title||"image"));
      const img=document.createElement("img");img.loading="lazy";img.src=asset.thumbnail||asset.src;img.alt=asset.title||"Search result";
      const zoom=document.createElement("span");zoom.className="studio-media-zoom";zoom.setAttribute("aria-hidden","true");zoom.textContent="Preview";
      thumb.append(img,zoom);thumb.onclick=()=>openAssetPreview(asset,thumb);
      const meta=document.createElement("div");meta.className="meta";
      const title=document.createElement("strong");title.className="studio-media-title";title.textContent=asset.title||"Untitled image";title.title=asset.title||"";
      const providerLabel=providerLabels[asset.provider]||asset.provider||"";
      const creator=document.createElement("span");creator.className="studio-media-creator";creator.textContent=(asset.creator||providerLabel||"Unknown creator")+(asset.creator&&providerLabel?" · "+providerLabel:"");
      const licence=document.createElement("span");licence.className="studio-media-license";licence.textContent=(asset.provider==="unsplash"?"Unsplash":asset.license||"Check licence")+(asset.hotlink_required?" · hotlinked":"");
      meta.append(title,creator,licence);
      const links=document.createElement("div");links.className="studio-media-links";appendAssetLinks(links,asset);
      if(links.childElementCount)meta.append(links);
      const button=document.createElement("button");button.type="button";button.className="studio-use-asset";button.textContent="Use in design";button.onclick=()=>insertAsset(asset);
      card.append(thumb,meta,button);box.append(card);
    });
  }
  async function searchImages() {
    const q=$("studio-media-search").value.trim();
    if(!q){note("Enter a search phrase, e.g. minimal skincare product photography.",true);return;}
    const source=$("studio-media-provider").value;
    $("studio-media-results").textContent="Searching licensed image sources…";
    try {
      const data=await request("/api/design/assets/search?q="+encodeURIComponent(q)+"&provider="+encodeURIComponent(source));
      lastAssets=data.results||[];
      renderAssets(lastAssets);
      note(data.message||((data.total??lastAssets.length)+" image results from "+source+". Check licence and attribution before publication."),!!data.message);
    } catch(error) { $("studio-media-results").textContent=error.message;note(error.message,true); }
  }
  async function loadLocalAssets() {
    try {
      const assets=await request("/api/design/assets/local");
      const box=$("studio-local-assets");box.innerHTML="";
      if(!assets.length){box.textContent="No local images uploaded yet.";return;}
      assets.slice(0,20).forEach((asset)=>{
        const b=document.createElement("button");b.type="button";b.textContent=asset.name||asset.filename;b.title=asset.filename;
        b.onclick=()=>insertAsset(asset);box.append(b);
      });
    } catch(error) { note(error.message,true); }
  }
  async function uploadImage(file) {
    if(!file)return;
    if(file.size>15*1024*1024){note("Choose an image smaller than 15 MB.",true);return;}
    if(!file.type.startsWith("image/")){note("Choose an image file.",true);return;}
    const encoded=await new Promise((resolve,reject)=>{
      const reader=new FileReader();reader.onerror=()=>reject(new Error("Image could not be read."));
      reader.onload=()=>resolve(String(reader.result).split(",",2)[1]||"");reader.readAsDataURL(file);
    });
    const saved=await request("/api/design/assets/upload",{method:"POST",body:JSON.stringify({filename:file.name,mime_type:file.type,data_base64:encoded,alt:file.name.replace(/\.[^.]+$/,"")})});
    const node={id:uid(),type:"image",text:"",src:saved.src,alt:saved.alt||file.name,provider:"local upload",attribution:"",source_url:"",creator_url:"",styles:{width:"100%",height:"320px",borderRadius:"14px",objectFit:"contain"}};
    const selected=currentNode();node.parent_id=selected?.type==="section"?selected.id:(selected?.parent_id||null);
    doc.nodes.push(node);selectedId=node.id;render();await loadLocalAssets();
    note("Image copied into your active workspace: design-assets/"+saved.filename);
  }
  async function saveDoc() {
    if(sourceEdited&&!applySource())return;
    syncActivePage();
    doc.title=$("studio-doc-title").value.trim()||"Untitled design";
    try {
      const saved=await request("/api/design/studio/documents",{method:"POST",body:JSON.stringify(doc)});
      doc=saved;ensureDocumentPages();const totalElements=doc.pages.reduce((total,page)=>total+(page.nodes||[]).length,0);note("Design saved on this device. "+doc.pages.length+" pages · "+totalElements+" elements stored.");
      await loadDocuments();
    } catch(error){note(error.message,true);}
  }
  async function loadDocuments() {
    try {
      const docs=await request("/api/design/studio/documents");
      const select=$("studio-documents");select.innerHTML="";
      const first=document.createElement("option");first.value="";first.textContent="Open saved design…";select.append(first);
      docs.forEach((item)=>{const option=document.createElement("option");option.value=item.id;option.textContent=item.title+" · "+(item.pages||1)+" pages · "+item.elements+" elements";select.append(option);});
    } catch(error){note(error.message,true);}
  }
  async function openDocument(id) {
    if(!id)return;
    try { doc=await request("/api/design/studio/documents/"+encodeURIComponent(id));ensureDocumentPages();sourceEdited=false;selectedId=doc.nodes[0]?.id||null;startVisible=false;startBrowsing=false;await hydrateLibraryNodes();render();if(!restoreSourceDraft())updateCode(true);note("Opened "+doc.title+" · "+doc.pages.length+" pages."); }
    catch(error){note(error.message,true);}
  }
  async function exportReactZip() {
    if(sourceEdited&&!applySource())return;
    syncActivePage();
    doc.title=$("studio-doc-title").value.trim()||"Untitled design";
    try {
      const response=await fetch("/api/design/studio/export/react",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(doc)});
      if(!response.ok){const body=await response.json();throw new Error(body.error||"React/Vite export failed.");}
      const blob=await response.blob(),url=URL.createObjectURL(blob),a=document.createElement("a");
      a.href=url;a.download=(doc.title.toLowerCase().replace(/[^a-z0-9_-]+/g,"-").replace(/^-|-$/g,"")||"goks-design")+"-react-vite.zip";
      document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);
      note(sourceEdited?"React/Vite project downloaded. The visual site uses the layer tree; saved custom HTML/CSS/JS is also in source/.":"React/Vite project downloaded. Extract it, run npm install, then npm run dev.");
    }catch(error){note(error.message,true);}
  }
  async function exportVueZip() {
    if(sourceEdited&&!applySource())return;
    syncActivePage();
    doc.title = $("studio-doc-title").value.trim() || "Untitled design";
    try {
      const response = await fetch("/api/design/studio/export/vue", {
        method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(doc)
      });
      if (!response.ok) {
        const body = await response.json();
        throw new Error(body.error || "Vue/Vite export failed.");
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = (doc.title.toLowerCase().replace(/[^a-z0-9_-]+/g,"-").replace(/^-|-$/g,"") || "goks-design") + "-vue-vite.zip";
      document.body.append(link); link.click(); link.remove(); URL.revokeObjectURL(url);
      note(sourceEdited?"Vue/Vite project downloaded. The visual site uses the layer tree; saved custom HTML/CSS/JS is also in source/.":"Vue/Vite project downloaded. Extract it, run npm install, then npm run dev. Hosting presets are included.");
    } catch (error) { note(error.message, true); }
  }

  async function loadReusableComponents() {
    try { availableComponents=await request("/api/design/studio/components");renderReusableComponents(); }
    catch(error){note(error.message,true);}
  }
  async function saveSelectedComponent() {
    const node=currentNode();if(!node){note("Select a layer to save as a reusable component.",true);return;}
    const name=$("studio-component-name").value.trim();
    if(!name){note("Give this reusable component a name first.",true);$("studio-component-name").focus();return;}
    const selected=[node,...descendantsOf(node.id)].map(item=>({...item,styles:{...(item.styles||{})}}));
    try {
      const saved=await request("/api/design/studio/components",{method:"POST",body:JSON.stringify({name,title:name,nodes:selected})});
      note("Reusable component saved: "+saved.title+" v"+saved.version+".");
      $("studio-component-name").value="";
      await loadReusableComponents();
    }catch(error){note(error.message,true);}
  }
  async function insertReusableComponent(name) {
    try {
      const component=await request("/api/design/studio/components/"+encodeURIComponent(name));
      const originals=component.nodes||[],remap=new Map(originals.map(node=>[node.id,uid()]));
      await hydrateLibraryNodesFor(originals);
      const selected=currentNode(),rootParent=selected?.type==="section"?selected.id:(selected?.parent_id||null);
      const copies=originals.map(node=>({...JSON.parse(JSON.stringify(node)),id:remap.get(node.id),
        parent_id:remap.has(node.parent_id)?remap.get(node.parent_id):rootParent,
        component_id:node.parent_id?node.component_id||"":component.id,
        component_name:component.title}));
      doc.nodes.push(...copies);selectedId=copies[0]?.id||selectedId;render();
      note("Inserted reusable component: "+component.title+".");
    }catch(error){note(error.message,true);}
  }
  async function exportZip() {
    if(sourceEdited&&!applySource())return;
    syncActivePage();
    doc.title=$("studio-doc-title").value.trim()||"Untitled design";
    try {
      const sourceOnly=sourceEdited&&doc.pages.length===1;
      const endpoint=sourceOnly?"/api/design/studio/export/source":"/api/design/studio/export";
      const payload=sourceOnly?{title:doc.title,html:$("studio-html-code").value,css:$("studio-css-code").value,js:$("studio-js-code").value}:doc;
      const response=await fetch(endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
      if(!response.ok){const body=await response.json();throw new Error(body.error||"Export failed.");}
      const blob=await response.blob(),url=URL.createObjectURL(blob),a=document.createElement("a");
      a.href=url;a.download=(doc.title.toLowerCase().replace(/[^a-z0-9_-]+/g,"-").replace(/^-|-$/g,"")||"goks-design")+".zip";
      document.body.append(a);a.click();a.remove();URL.revokeObjectURL(url);
      note(sourceEdited?"Edited source project ZIP downloaded. Open the extracted folder in VS Code.":"Code ZIP downloaded. Open the extracted folder in VS Code.");
    } catch(error){note(error.message,true);}
  }
  function createSite(event) {
    event.preventDefault();
    if(doc.nodes.length || doc.pages.length!==1 || sourceEdited) return;
    const brand=$('studio-brand').value.trim();
    if(!brand){$('studio-brand').focus();return;}
    const email=$('studio-email').value.trim();
    const offer=$('studio-offer').value.trim() || brand;
    function page(title,slug,headline,description,action,href){
      const hero=uid();
      const nodes=[
        {id:hero,type:'section',text:brand,styles:{backgroundColor:'#123c42',color:'#a8edce',padding:'48px',borderRadius:'16px',fontWeight:'700'},responsive:{mobile:{padding:'22px'}}},
        {id:uid(),parent_id:hero,type:'heading',text:headline,styles:{color:'#ffffff',fontSize:'64px',lineHeight:'1.08',maxWidth:'800px',marginTop:'32px'},responsive:{mobile:{fontSize:'34px'},tablet:{fontSize:'48px'}}},
        {id:uid(),parent_id:hero,type:'paragraph',text:description,styles:{fontSize:'19px',fontWeight:'400',color:'#e0eeeb',maxWidth:'590px'}},
        {id:uid(),parent_id:hero,type:'button',text:action,href,styles:{backgroundColor:'#a8edce',color:'#123c42',padding:'14px 22px',borderRadius:'8px',marginTop:'16px'}}
      ];
      return {id:uid(),title,slug,nodes};
    }
    const home=page('Home','index',offer,'From a first conversation to the final details, we work with you to plan and deliver your project.','Explore services','pages/services.html');
    const services=page('Services','services','How we work','Tell us about your goals. We’ll agree on a scope, share a proposal and set a timeline before work begins.','Discuss a project','contact.html');
    const contact=page('Contact','contact','Let’s talk','Email us at '+email+' with your project idea, preferred timeline and budget.','Send an email','mailto:'+email);
    doc.title=brand;doc.pages=[home,services,contact];doc.active_page_id=home.id;doc.nodes=home.nodes;
    selectedId=home.nodes[1].id;responsiveMode='desktop';
    event.target.reset();render();
    note('Select a section or text to edit it. Save your site, then choose Export → Static site ZIP.');
  }
  function sendToAI() {
    syncActivePage();
    const summary={title:doc.title,theme:doc.theme,active_page_id:doc.active_page_id,pages:doc.pages.map(page=>({id:page.id,title:page.title,slug:page.slug,elements:page.nodes.map(n=>({id:n.id,parent_id:n.parent_id,type:n.type,text:n.text,alt:n.alt,src:n.src,href:n.href,provider:n.provider,creator:n.creator,creator_url:n.creator_url,source_url:n.source_url,license:n.license,license_url:n.license_url,attribution:n.attribution,styles:n.styles,responsive:n.responsive,component_id:n.component_id,component_name:n.component_name,template_id:n.template_id,template_title:n.template_title,template_edits:n.template_edits}))}))};
    const isEmpty=!doc.nodes.length&&(doc.pages||[]).every(page=>!(page.nodes||[]).length);
    const inputBox=$("input");
    const draft=inputBox.value;
    const brief=isEmpty
      ? "Create a new website from this brief. Plan the pages and sections, choose an appropriate visual direction, and write polished responsive HTML, CSS and JavaScript into my active workspace. Use design_search for approved UI patterns and design_asset_search for real imagery when useful. Do not invent backend behaviour."
      : "Continue this Visual Design Studio project. Treat this design brief as the current source of truth, improve the UX and responsive implementation, and write maintainable code into my active workspace. Use design_search for approved UI patterns and design_asset_search for additional real imagery when useful. Preserve photo URLs, licences and attribution. Do not invent backend behaviour.";
    inputBox.value=brief+"\n\n"+JSON.stringify(summary,null,2);
    if(draft.trim()) inputBox.value=draft+"\n\n"+inputBox.value;
    $("studio-ai").closest('details').open=false;
    $("studio").hidden=true;$("main").hidden=false;$("lib").hidden=true;$("gov").hidden=true;
    $("studioBtn").setAttribute("aria-pressed","false");
    inputBox.focus();inputBox.dispatchEvent(new Event("input",{bubbles:true}));
    note("Design brief placed in the chat composer. Review it and press Send when ready.");
  }
  function switchStudio() {
    const studio=$("studio");studio.hidden=!studio.hidden;
    if(!studio.hidden){
      $("main").hidden=true;$("lib").hidden=true;$("gov").hidden=true;if($("academy"))$("academy").hidden=true;if($("learningBtn"))$("learningBtn").setAttribute("aria-pressed","false");
      $("studioBtn").setAttribute("aria-pressed","true");
      if(!startInitialized){
        startInitialized=true;
        if(docIsEmpty()&&!sourceEdited){startVisible=true;startBrowsing=false;}
      }
      render();loadLocalAssets();loadDocuments();loadReusableComponents();loadTemplates();loadLibraryComponents();hydrateLibraryNodes();
      if(!lastAssets.length)searchImages();
    } else {
      $("main").hidden=false;$("studioBtn").setAttribute("aria-pressed","false");
    }
  }
  document.addEventListener("goks-insert-image",(event)=>{
    const asset=event.detail||{};
    if(!asset.src)return;
    if($("studio").hidden){
      $("main").hidden=true;$("lib").hidden=true;$("gov").hidden=true;if($("academy"))$("academy").hidden=true;if($("learningBtn"))$("learningBtn").setAttribute("aria-pressed","false");$("studio").hidden=false;
      $("studioBtn").setAttribute("aria-pressed","true");
      render();loadLocalAssets();loadDocuments();loadReusableComponents();loadTemplates();loadLibraryComponents();
    }
    insertAsset(asset);
  });
  window.GoksMediaPreview={open:(asset,trigger)=>openAssetPreview(asset||{},trigger)};
  document.addEventListener("DOMContentLoaded",()=>{
    restoreLocalDraft();
    $("studio-undo")?.addEventListener("click",undoDocument);
    $("studio-redo")?.addEventListener("click",redoDocument);
    document.addEventListener("keydown",(event)=>{
      if($("studio")?.hidden||!(event.ctrlKey||event.metaKey)||event.altKey)return;
      const key=event.key.toLowerCase();
      if(key==="z"){event.preventDefault();event.shiftKey?redoDocument():undoDocument();}
      else if(key==="y"){event.preventDefault();redoDocument();}
    });
    document.addEventListener("goks-load-starter-project",event=>{
      const project=event.detail||{};
      if(typeof project.html!=="string"||!project.html.trim()){note("The starter project has no HTML page to preview.",true);return;}
      // Loading a starter begins a fresh source-based project. Reset the visual
      // document so the canvas does not keep showing an earlier design, and set the
      // title on the document itself so a later render() cannot overwrite it.
      clearSourceDraft();
      doc={id:uid(),title:String(project.title||"Starter project").slice(0,100),theme:"light",nodes:[]};
      selectedId=null;startVisible=false;startBrowsing=false;activeInlineEdit=null;
      $("studio-doc-title").value=doc.title;
      $("studio-html-code").value=project.html;
      $("studio-css-code").value=String(project.css||"");
      $("studio-js-code").value=String(project.js||"");
      ["studio-html-code","studio-css-code","studio-js-code"].forEach(id=>refreshCodeEditor($(id)));
      sourceEdited=true;
      const codeDetails=document.querySelector("#studio .studio-code > details");
      if(codeDetails)codeDetails.open=true;
      setActiveCodeTab("studio-html-code");
      render();
      renderSourcePreview();
      persistSourceDraft();
      if(codeDetails)requestAnimationFrame(()=>codeDetails.scrollIntoView?.({block:"start"}));
      note(doc.title+" loaded. Edit the HTML, CSS and JavaScript and watch the Live preview, then export. Use 'Sync source to visual design' to bring supported blocks into the visual layer tree.");
    });
    document.querySelectorAll("[data-code-file]").forEach(button=>button.addEventListener("click",()=>setActiveCodeTab(button.dataset.codeFile)));
    document.querySelectorAll("[data-code-file]").forEach(button=>button.addEventListener("keydown",event=>{
      if(!["ArrowLeft","ArrowRight","Home","End"].includes(event.key))return;
      event.preventDefault();
      const tabs=[...document.querySelectorAll("[data-code-file]")];
      const current=tabs.indexOf(button);
      const next=event.key==="Home"?0:event.key==="End"?tabs.length-1:
        (current+(event.key==="ArrowRight"?1:tabs.length-1))%tabs.length;
      setActiveCodeTab(tabs[next].dataset.codeFile);
      tabs[next].focus();
    }));
    $("studioBtn")?.addEventListener("click",switchStudio);
    $("libBtn")?.addEventListener("click",()=>{ $("studio").hidden=true; $("studioBtn").setAttribute("aria-pressed","false"); });
    $("govBtn")?.addEventListener("click",()=>{ $("studio").hidden=true; $("studioBtn").setAttribute("aria-pressed","false"); });
    $("studio-exit")?.addEventListener("click",switchStudio);
    $('studio-site-form').addEventListener('submit',createSite);
    $("studio-new")?.addEventListener("click",()=>{
      resetForNewDesign();
      startVisible=true;startBrowsing=false;
      render();renderSourcePreview();
      note("New design started. Choose a template, set up a business site, or start from a blank canvas.");
    });
    $("studio-templates-btn")?.addEventListener("click",()=>{
      if(shouldShowStart()&&startBrowsing){startVisible=false;startBrowsing=false;renderCanvas();}
      else openStartPanel(true);
    });
    $("studio-start-close")?.addEventListener("click",closeStartPanel);
    $("studio-start-blank")?.addEventListener("click",startBlankDesign);
    $("studio-start-business")?.addEventListener("click",startBusinessSiteFlow);
    $("studio-start-ai")?.addEventListener("click",()=>{
      startVisible=false;startBrowsing=false;
      sendToAI();
    });
    const startSearch=$("studio-start-search");
    if(startSearch){
      startSearch.addEventListener("input",()=>{
        clearTimeout(startSearchTimer);
        startSearchTimer=setTimeout(()=>{
          startQuery=startSearch.value||"";
          renderStartGallery();renderStartProjects();
          requestAnimationFrame(fitStartThumbnails);
        },140);
      });
      startSearch.addEventListener("keydown",event=>{
        if(event.key!=="Escape")return;
        startSearch.value="";startQuery="";
        renderStartGallery();renderStartProjects();
        requestAnimationFrame(fitStartThumbnails);
      });
    }
    $("studio-add-section")?.addEventListener("click",()=>addNode("section"));
    $("studio-add-heading")?.addEventListener("click",()=>addNode("heading"));
    $("studio-add-copy")?.addEventListener("click",()=>addNode("paragraph"));
    $("studio-add-button")?.addEventListener("click",()=>addNode("button"));
    $("studio-add-image")?.addEventListener("click",()=>addNode("image"));
    $("studio-add-product")?.addEventListener("click",()=>addNode("product"));
    $("studio-add-logo")?.addEventListener("click",()=>addNode("logo"));
    $("studio-add-shape")?.addEventListener("click",()=>addNode("shape"));
    $("studio-add-divider")?.addEventListener("click",()=>addNode("divider"));
    $("studio-page-add")?.addEventListener("click",addPage);
    $("studio-page-duplicate")?.addEventListener("click",duplicatePage);
    $("studio-page-rename")?.addEventListener("click",renamePage);
    $("studio-page-delete")?.addEventListener("click",deletePage);
    $("studio-search-images")?.addEventListener("click",searchImages);
    $("studio-media-search")?.addEventListener("keydown",(event)=>{if(event.key==="Enter")searchImages();});
    $("studio-upload")?.addEventListener("change",(event)=>uploadImage(event.target.files[0]).catch((error)=>note(error.message,true)));
    $("studio-save")?.addEventListener("click",saveDoc);
    $("studio-export")?.addEventListener("click",exportZip);
    $("studio-export-react")?.addEventListener("click",exportReactZip);
    $("studio-export-vue")?.addEventListener("click",exportVueZip);
    $("studio-save-component")?.addEventListener("click",saveSelectedComponent);
    $("studio-layer-up")?.addEventListener("click",()=>{if(selectedId)moveLayer(selectedId,-1);});
    $("studio-layer-down")?.addEventListener("click",()=>{if(selectedId)moveLayer(selectedId,1);});
    $("studio-layer-nest")?.addEventListener("click",nestSelected);
    $("studio-layer-unnest")?.addEventListener("click",unnestSelected);
    $("studio-refresh-components")?.addEventListener("click",loadReusableComponents);
    $("studio-component-search")?.addEventListener("input",renderReusableComponents);
    $("studio-insert-template")?.addEventListener("click",insertSelectedTemplate);
    $("studio-insert-library-component")?.addEventListener("click",insertSelectedLibraryComponent);
    $("studio-zoom")?.addEventListener("input",event=>setZoom(event.target.value));
    $("studio-zoom-out")?.addEventListener("click",()=>setZoom(zoomPercent-10));
    $("studio-zoom-in")?.addEventListener("click",()=>setZoom(zoomPercent+10));
    $("studio-zoom-fit")?.addEventListener("click",()=>setZoom(100));
    $("studio-toggle-grid")?.addEventListener("click",()=>{
      showCanvasGrid=!showCanvasGrid;
      $("studio .studio-workspace")?.classList.toggle("grid-off",!showCanvasGrid);
      $("studio-toggle-grid").setAttribute("aria-pressed",String(showCanvasGrid));
      $("studio-toggle-grid").textContent=showCanvasGrid?"Grid on":"Grid off";
    });
    document.querySelectorAll("[data-studio-align]").forEach(button=>button.addEventListener("click",()=>alignSelected(button.dataset.studioAlign)));
    $("studio-ai")?.addEventListener("click",sendToAI);
    $("studio-documents")?.addEventListener("change",(event)=>openDocument(event.target.value));
    $("studio-doc-title")?.addEventListener("change",()=>{doc.title=$("studio-doc-title").value;updateCode();});
    document.querySelectorAll("[data-studio-width]").forEach((button)=>button.addEventListener("click",()=>{
      viewportWidth=Number(button.dataset.studioWidth);
      responsiveMode=viewportWidth<=375?"mobile":viewportWidth<=768?"tablet":"desktop";
      document.querySelectorAll("[data-studio-width]").forEach((b)=>b.setAttribute("aria-pressed",String(b===button)));
      renderProperties();renderCanvas();
    }));
    $("studio-search-reset")?.addEventListener("click",()=>{$("studio-media-search").value="e-commerce product photography";searchImages();});
    $("studio-focus")?.addEventListener("click",()=>{
      const layout=document.querySelector("#studio .studio-layout");
      if(!layout)return;
      const focused=layout.classList.toggle("studio-focus");
      $("studio-focus").setAttribute("aria-pressed",String(focused));
      $("studio-focus").textContent=focused?"Show panels":"Focus canvas";
      requestAnimationFrame(layoutPreview);
    });
    const previewWrap=$("studio-frame-wrap");
    if(previewWrap) {
      previewWrap.addEventListener("dragover",event=>{
        if(Array.from(event.dataTransfer?.types||[]).includes("Files"))event.preventDefault();
      });
      previewWrap.addEventListener("drop",event=>{
        const files=Array.from(event.dataTransfer?.files||[]).filter(file=>file.type.startsWith("image/"));
        if(!files.length)return;
        event.preventDefault();
        uploadImage(files[0]).catch(error=>note(error.message,true));
      });
    }
    if(previewWrap && typeof ResizeObserver!=="undefined")new ResizeObserver(layoutPreview).observe(previewWrap);
    window.addEventListener("resize",layoutPreview);
    const sourceStage = $("studio-source-frame")?.parentElement;
    if (sourceStage && typeof ResizeObserver !== "undefined") {
      new ResizeObserver(fitSourcePreview).observe(sourceStage);
    } else {
      window.addEventListener("resize", fitSourcePreview);
      sourceStage?.closest("details")?.addEventListener("toggle", fitSourcePreview);
    }
    updateZoomUI();
    $("studio-copy-html")?.addEventListener("click",async()=>{const ok=await window.GoksClipboard?.copy($("studio-html-code").value);note(ok?"HTML copied.":"Clipboard copy failed. Select the HTML and press Ctrl+C.",!ok);});
    $("studio-copy-css")?.addEventListener("click",async()=>{const ok=await window.GoksClipboard?.copy($("studio-css-code").value);note(ok?"CSS copied.":"Clipboard copy failed. Select the CSS and press Ctrl+C.",!ok);});
    $("studio-copy-js")?.addEventListener("click",async()=>{const ok=await window.GoksClipboard?.copy($("studio-js-code").value);note(ok?"JavaScript copied.":"Clipboard copy failed. Select the JavaScript and press Ctrl+C.",!ok);});
    $("studio-apply-source")?.addEventListener("click",applySource);
    $("studio-sync-visual-source")?.addEventListener("click",syncVisualNodesToSource);
    $("studio-download-html")?.addEventListener("click",()=>downloadSourceFile("index.html",$("studio-html-code").value,"text/html;charset=utf-8"));
    $("studio-download-css")?.addEventListener("click",()=>downloadSourceFile("styles.css",$("studio-css-code").value,"text/css;charset=utf-8"));
    $("studio-download-js")?.addEventListener("click",()=>downloadSourceFile("script.js",$("studio-js-code").value,"text/javascript;charset=utf-8"));
    $("studio-reset-source")?.addEventListener("click",()=>{sourceEdited=false;clearSourceDraft();updateCode(true);renderCanvas();renderSourcePreview();note("Source rebuilt from the current visual design. JavaScript is preserved separately.");});
    ["studio-html-code","studio-css-code","studio-js-code"].forEach(id=>$(id)?.addEventListener("input",scheduleSourcePreview));
    $("studio-source-preview-reload")?.addEventListener("click",renderSourcePreview);
    $("studio-format-css")?.addEventListener("click",()=>{
      $("studio-css-code").value=formatCSS($("studio-css-code").value);
      refreshCodeEditor($("studio-css-code"));
      scheduleSourcePreview();
      note("CSS formatted and preview refreshed.");
    });
    document.querySelectorAll("[data-source-preview-width]").forEach(button=>button.addEventListener("click",()=>setSourcePreviewWidth(button.dataset.sourcePreviewWidth)));
    enhanceSourceEditors();
    if(!restoreSourceDraft())updateCode(true);
    renderSourcePreview();setSourcePreviewWidth(sourcePreviewWidth);
  });
})();
