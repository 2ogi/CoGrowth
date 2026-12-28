// This module is included only by the loopback server, never in exported HTML.
const desk=document.createElement('dialog');
desk.id='studioDialog';
desk.setAttribute('aria-labelledby','studioTitle');
document.body.append(desk);
desk.insertAdjacentHTML('afterend','<div id="studioToast" role="status"></div>');
document.querySelector('main').insertAdjacentHTML('beforeend',
 '<div class="studioFoot"><button data-desk="refresh">同步记录</button><button data-desk="snapshot">导出离线看板</button><button data-desk="stop">停止工作台</button></div>');
const stButton=(act,label,style='textlink')=>'<button type="button" class="'+style+'" data-desk="'+act+'">'+label+'</button>';
const topicList=()=>stButton('power','功率三角形')+stButton('lab','检索实验');
let toastTimer;
function notifyStudio(text,ref){
 const toast=$('studioToast');
 clearTimeout(toastTimer);
 toast.textContent=text;
 if(ref&&refMap.has(ref)){
   const btn=document.createElement('button');
   btn.textContent='查看记录 →';
   btn.onclick=()=>{toast.textContent='';openDetail({dataset:{ref}})};
   toast.append(btn);
 }
 toastTimer=setTimeout(()=>{toast.textContent=''},7000);
}
function powerFigure(){
 return '<svg class="figure" viewBox="0 0 170 142" aria-hidden="true"><defs><linearGradient id="stCurve" x1="0" x2="0.8" y1="0.1" y2="1"><stop stop-color="#f0f3ff"/><stop offset="1" stop-color="#c1cbff"/></linearGradient></defs>'+
 '<path d="M22 124V12A112 112 0 0 1 134 124Z" fill="url(#stCurve)"/><path d="M22 12A112 112 0 0 1 134 124" stroke="#828bfa" stroke-width="2" fill="none"/>'+
 '<path d="M22 3V124H151" stroke="#acb3db" fill="none"/><path d="M22 124L111.6 56.8V124Z" fill="#7478ed" fill-opacity=".29" stroke="#555ee6" stroke-width="2"/>'+
 '<circle cx="111.6" cy="56.8" r="5" fill="#4a51d1" stroke="#fff" stroke-width="2"/><path d="M101 124v-10h10" stroke="#5257bd" fill="none"/>'+
 '<g font-size="12" font-weight="600" fill="#4e56b3"><text x="54" y="82">S</text><text x="64" y="139">P</text><text x="117" y="94">Q</text></g></svg>';
}
function ragFigure(){
 return '<svg class="figure" viewBox="0 0 170 142" aria-hidden="true">'+
 [0,1,2,3,4,5].map((x)=>'<rect x="'+(10+x*26)+'" y="'+(114-[40,61,75,85,94,100][x])+'" width="15" height="'+[40,61,75,85,94,100][x]+'" fill="#e1e3ff" rx="3"/>').join('')+
 '<path d="M8 115H164" stroke="#bcc3de"/><polyline points="17,87 43,65 69,49 95,58 121,80 147,83" stroke="#6058d7" stroke-width="3" fill="none" stroke-linejoin="round"/>'+
 [87,65,49,58,80,83].map((y,i)=>'<circle cx="'+(17+i*26)+'" cy="'+y+'" r="4" fill="#6861df" stroke="#fff" stroke-width="2"/>').join('')+
 '<text x="112" y="133" font-size="12" fill="#6058be">Top-K</text></svg>';
}
function lessonChoices(){
 return '<div class="stLessons">'+
 stButton('power','<span><small>01　交流电路　/　功率三角形</small><b>80 kW 时，还能提供多少无功？</b><span class="textlink">预测并拖动功率曲线 '+icon('arrow')+'</span></span>'+powerFigure(),'stLesson')+
 stButton('lab','<span><small>02　AI 应用　/　检索评估</small><b>多找几篇资料，回答就更准吗？</b><span class="textlink">做一次 Top-K 对照实验 '+icon('arrow')+'</span></span>'+ragFigure(),'stLesson')+'</div>';
}
function paintStudio(){
 const main=$('mainContent');
 if(active){
   if(active.learning){
     main.querySelector('.banner').insertAdjacentHTML('beforeend','<div class="stQuick">'+
       stButton('askCard','带着这个问题追问')+stButton('checkCard','找一个容易忽略的条件')+'</div>');
   }
   return;
 }
 const bar='<div id="studioBar"><div class="studioActions">'+topicList()+stButton('new',icon('plus')+'学习卡')+stButton('strategy',icon('plus')+'策略')+'</div></div>';
 if(!rows.length&&tab==='home'){
   const hero=main.querySelector('.hero');
   hero.classList.add('stHero');
   hero.querySelector('.heroText').innerHTML='<div class="kicker flex">'+icon('sparkle')+'个人学习工作台</div>'+
    '<h2>今天，想弄懂哪个问题？</h2><p>从手头的问题开始，或者试一节互动课。<br>先做判断，再用一个新例子检验它。</p>'+
    '<div class="studioButtons">'+stButton('coach','问 Codex '+icon('arrow'),'action')+stButton('new','自己写一张学习卡')+'</div>';
   main.replaceChildren(hero);
   main.insertAdjacentHTML('beforeend',title('互动小课','<small>本地演示 · 无需调用模型</small>')+lessonChoices()+
     title('协作与改进')+resultList([
       '<button class="line" data-desk="strategy">'+mark('agent')+'<span class="grow"><h3>试一种新的协作方法</h3><small>写下改动和验证办法，下次任务再检验。</small></span>'+icon('next')+'</button>',
       '<button class="line" data-command="review">'+mark('review')+'<span class="grow"><h3>收工复盘</h3><small>复制指令到工作会话，按需整理新的经验。</small></span>'+icon('next')+'</button>']));
   return;
 }
 if(tab==='home')main.insertAdjacentHTML('afterbegin',bar);
 if(tab==='learn'&&learnView==='cards')main.querySelector('.studyTabs').insertAdjacentHTML('beforeend',bar);
 if(tab!=='home'||term||filter)return;
 const focus=nextExercise(recent);
 if(focus){
   const info=practicePlan(focus);
   main.querySelector('.hero')?.insertAdjacentHTML('afterend','<div class="stCallout"><div><small>'+esc(info.label)+'　·　'+esc(info.reason)+'</small><b>'+
    esc(focus.learning.topic)+'</b></div><button class="textlink" data-practice="'+focus.id+'">继续练习 '+icon('arrow')+'</button></div>');
 }
}
function stField(key,label,value='',hint='',lines=1,required=true){
 const attrs=' name="'+key+'" maxlength="400" placeholder="'+esc(hint)+'" '+(required?'required':'');
 return '<label class="stField">'+label+(lines===1?
   '<input'+attrs+' value="'+esc(value)+'">':'<textarea'+attrs+' rows="'+lines+'">'+esc(value)+'</textarea>')+'</label>';
}
const stTagField=tags=>stField('tags','标签 · 选填',(tags||[]).join('，'),'用逗号分隔，最多 6 个',1,false);
const splitTags=s=>s.split(/[,，、]/).map(x=>x.trim()).filter(Boolean);
function deskForm(titleText,html,buttonText,submit){
 desk.innerHTML='<div class="studioHead"><h2 id="studioTitle">'+esc(titleText)+'</h2><button class="close" type="button" data-dismiss aria-label="关闭">'+icon('close')+'</button></div>'+
   '<form class="stContent" autocomplete="off">'+html+
   '<p class="stError" role="alert"></p><div class="studioButtons"><button type="button" data-dismiss>取消</button><button class="action" type="submit">'+esc(buttonText)+'</button></div></form>';
 const form=desk.querySelector('form'),action=form.querySelector('[type=submit]');
 let saving=false;
 desk.oncancel=e=>{if(saving)e.preventDefault()};
 desk.onclose=()=>{if(!desk.open)desk.replaceChildren()};
 for(const b of desk.querySelectorAll('[data-dismiss]'))b.onclick=()=>{if(!saving)desk.close()};
 form.onsubmit=async e=>{
   e.preventDefault();
   if(saving)return;
   const values=Object.fromEntries(new FormData(form));
   const controls=[...desk.querySelectorAll('input,button,textarea,select')].filter(el=>!el.disabled);
   saving=true;controls.forEach(b=>b.disabled=true);
   action.textContent='请稍候…';
   const error=form.querySelector('.stError');
   error.textContent='';
   try{
     await submit(values);
     desk.close();
   }catch(e){error.textContent=e.message;error.scrollIntoView({block:'nearest'})}
   finally{saving=false;controls.forEach(b=>b.disabled=false);action.textContent=buttonText}
 };
 desk.showModal();desk.scrollTop=0;
 return form;
}
function persist(kind,makeDraft,originalRef){
 // A lost response must retry the same action, even after the tab has resynced.
 const request_id=crypto.randomUUID();
 return async values=>{
   const draft=makeDraft(values);
   const {ref}=await api('records',{request_id,kind,draft});
   try{
     if(draft.method==='correction'&&decisionId===originalRef)decisionId='';
     if(kind==='practice'&&draft.method!=='correction'&&document.querySelector('.challenge')?.dataset.card===originalRef){
       decisionId=originalRef;
     }
     await refreshRecords();
     if(draft.decision){
       move('learn');
       learnView='decisions';decisionId=ref;
       term=filter=$('query').value='';
       jumpToTop();
       notifyStudio('已保存决策练习。先作判断，再对照答案。',ref);
     }else{
       const msg=draft.proposal?'反馈已保存，新策略待判断':kind==='learn'?'学习卡已保存':kind==='strategy'?'策略已加入待验证':'反馈已保存';
       notifyStudio(msg,draft.proposal?ref:originalRef||ref);
     }
   }catch{notifyStudio('已保存。暂时无法刷新，请稍后同步记录。')}
 };
}
function openDraft(d={}){
 const decision=d.decision;
 const source=decision?.ref?'<div class="originNote">'+esc(decision.project)+'　·　'+time(refMap.get(decision.ref))+
   '<label class="stAck"><input type="checkbox" name="link" checked>关联这次复盘，只保存项目别名和记录编号</label></div>':'';
 const form=deskForm(decision?'整理决策练习':'整理学习卡','<p class="stHelp">仅保存下列内容，请先删去身份信息、内部数据和凭据。保存后仍需独立验证。</p>'+source+
   stField('topic','主题',d.topic,'给这张卡取一个好记的名字')+
   (decision?stField('choice','当时的选择',decision.choice,'选了什么做法？',2):'')+
   stField('insight',decision?'为什么这样选':'关键判断',d.insight,'这个做法依赖什么前提？',decision?2:3)+
   (decision?stField('boundary','什么时候要改',decision.boundary,'什么条件变化会推翻这个选择？',2):'')+
   stField('question',decision?'反例题':'思考题',d.question,'只改变一个条件，先不揭晓答案',2)+
   stField('practice','换个场景试试',d.practice,'留一道能独立完成的练习',2)+
   stTagField(d.tags)+stField('steps','步骤图 · 选填',(d.steps||[]).join(' → '),'用 → 分隔 2 至 5 步，每步最多 32 字',2,false)+
   '<div class="stDiagram"></div>','确认保存',persist('learn',v=>({
     topic:v.topic.trim(),insight:v.insight.trim(),question:v.question.trim(),practice:v.practice.trim(),
     tags:splitTags(v.tags),steps:splitSteps(v.steps),
     ...(decision?{decision:{choice:v.choice.trim(),boundary:v.boundary.trim(),
       ...(v.link?{project:decision.project,ref:decision.ref}:{})}}:{})
   })));
 function splitSteps(s){return s.split(/→|->|\n/).map(x=>x.trim()).filter(Boolean)}
 function preview(){
   const steps=splitSteps(form.elements.steps.value);
   form.querySelector('.stDiagram').innerHTML=steps.length>=2&&steps.length<=5?graphic({learning:{diagram:{steps,caption:''}}}):'';
 }
 form.elements.steps.oninput=preview;preview();
}
function strategyFields(d={}){
 return stField('observation','哪里值得改进',d.observation,'写下观察到的事实或待验证的假设',2)+
   stField('action','只改一个做法',d.action,'例如，给出答案前先给一个反例',2)+
   stField('check','怎么检验',d.check,'换一批同等难度的任务，记录改善、退步与成本',2);
}
function openStrategy(){
 deskForm('提出一项策略','<p class="stHelp">记录一个可撤销的试验。采纳与验证分别跟进，不会修改 Agent 的全局设置。</p>'+
   strategyFields()+stTagField([]),'保存候选策略',persist('strategy',v=>({...v,tags:splitTags(v.tags)})));
}
function openFeedback(ref,kind){
 const item=refMap.get(ref);
 if(!item?.[kind])return;
 const original=item[kind],previous=checks.get(ref+'-'+kind)?.history.at(-1);
 const form=deskForm(kind==='agent'?'策略反馈':'项目改进反馈','<div class="advice"><b>'+esc(original.action)+'</b>'+esc(original.check)+'</div>'+
  (previous?'<p class="stHelp">上次依据　'+esc(previous.evidence)+'</p>':'')+
  '<label class="stField">当前状态 · '+esc(item.state[kind])+'<select name="status" required><option value="">选择本次判断</option>'+
  ['已采纳','观察中','有效','无效','已拒绝'].map(s=>'<option>'+s+'</option>').join('')+'</select></label>'+
  stField('evidence','判断依据','','在什么条件下试过？结果和原来有什么不同？',3)+
  '<p class="stHelp">'+(kind==='agent'?'无效、拒绝或退回观察都会停止工作推荐。':'只更新这项建议的验证记录，不计为一次工作复盘。')+'历史依据会保留。</p>'+
  (kind==='agent'?'<div id="revision" hidden><label class="stAck"><input name="revise" type="checkbox">根据这次复测，提出下一版策略</label>'+
   '<div class="proposal" id="revisionFields"></div></div>':''),
  '保存反馈',persist(kind,v=>{
    const feedback={ref,status:v.status,evidence:v.evidence.trim()};
    if(v.revise)feedback.proposal={action:v.action.trim(),check:v.check.trim(),observation:v.observation.trim()};
    return feedback;
  },ref));
 const hints={
   '已采纳':'决定试用什么？准备怎样复测？采纳只代表同意试用。',
   '观察中':'已观察到什么？还缺哪些可比较的样本或验证条件？',
   '有效':'用同一批样本对比前后结果。哪些改善了，哪些仍有退步？',
   '无效':'写下没达到预期的例子、实际结果，以及下一次要检查的条件。',
   '已拒绝':'为什么不采用这项建议？哪些条件下需要重新考虑？'
 };
 const originalHint=form.elements.evidence.placeholder;
 form.elements.status.onchange=e=>{
   const status=e.target.value;
   form.elements.evidence.placeholder=hints[status]||originalHint;
   if(kind==='agent'){
     const hidden=!['观察中','无效','有效'].includes(status);
     $('revision').hidden=hidden;
     for(const field of $('revision').querySelectorAll('input,textarea'))field.disabled=hidden;
   }
 };
 if(kind==='agent')form.elements.revise.onchange=e=>{
   const fields=$('revisionFields');
   fields.innerHTML=e.target.checked?'<p class="stHelp">保留旧结论和主题标签。新策略从“待判断”开始，用未参与本次修订的样本复测。</p>'+
     strategyFields({observation:form.elements.evidence.value.trim()}):'';
 };
}
function openPractice(ref){
 const item=refMap.get(ref);
 if(!item?.learning)return;
 const lesson=item.learning,plan=practicePlan(item);
 const opts=[['','选择这次的实际情况'],['again','还不确定，换个例子再练'],['hint','借助提示完成'],['independent','独立完成并核对过'],['transfer','独立应用到新场景并核对过'],['correction','题目前提或导师判断有误，记录更正']];
 const decision=lesson.decision;
 const context=decision?'<p>当时的选择　'+esc(decision.choice)+'</p>':'';
 const task=decision||item.state.practice!=='待练习'?plan.prompt:lesson.question+'\n'+lesson.practice;
 const form=deskForm(plan.label,'<p class="stHelp">'+esc(plan.reason)+'</p><div class="advice"><b>'+esc(lesson.topic)+'</b>'+
   context+esc(task).replaceAll('\n','<br>')+'</div>'+
   '<details id="stHint"><summary>给我一点提示</summary><p>'+esc(lesson.diagram?.steps?.[0]||'先列出题目里明确给出的条件。')+'</p>'+
   '<p class="small">想想什么条件改变时，原来的判断就会失效。</p></details>'+
   stField('evidence','我的判断与验证依据','','写下自己的理由、验证方式或具体卡点，只保存这段摘要。',3)+
   '<div class="between wrap"><details id="stKey"><summary>对照学习卡</summary><p>'+esc(lesson.insight)+'</p>'+
   (decision?'<p>'+esc(decision.boundary)+'</p>':'')+'</details>'+
   '<button class="textlink" type="button" id="stConsult">请导师点评 '+icon('arrow')+'</button></div>'+
   '<label class="stField">自我核对<select name="result" required>'+opts.map(([key,name])=>'<option value="'+key+'">'+name+'</option>').join('')+'</select></label>'+
   '<div id="stNext" class="stHelp" role="status">跳过可直接关闭，不会影响学习状态。</div>'+
   '<label class="stAck"><input name="suggest" type="checkbox">同时提出一项教学策略，待我决定是否采纳</label>'+
   '<div id="stPropose" class="proposal" hidden></div>',
   '保存练习反馈',persist('practice',v=>{
     const independent=['independent','transfer'].includes(v.result);
     const draft={ref,method:v.result,status:independent?'已验证':v.result==='correction'?'已澄清':'再练习',evidence:v.evidence.trim()};
     if(!v.evidence.trim())throw Error('请简要写下判断依据。');
     if(v.suggest)draft.proposal={action:v.action,observation:v.observation,check:v.check};
     return draft;
   },ref));
 const outcome=form.elements.result;
 $('stConsult').onclick=()=>{
   const attempt=form.elements.evidence.value.trim();
   if(!attempt){form.elements.evidence.focus();return}
   const help=$('coachDialog');
   if($('question').value.trim()||$('question').readOnly){
     $('stNext').textContent='问答窗口还有草稿或请求。请先处理，再请导师点评。';
     return;
   }
   openCoach('请评价这次尝试。先指出判断成立的条件，区分题目信息不足和我的误解，再给一个提示，不替我认定掌握。\n'+
     (decision?'当时的选择 · '+decision.choice+'\n':'')+task+'\n我的尝试 · '+attempt);
   help.addEventListener('close',()=>{if(desk.open)form.elements.evidence.focus()},{once:true});
 };
 outcome.onchange=()=>{
   $('stNext').textContent=({
     hint:'下次先回忆关键条件，再决定是否需要提示。此次保留为再练习。',
     again:'可以检查是题目缺少条件、提示方式不合适，还是需要补充前置知识。暂不判定为知识盲区。',
     independent:'下次少给提示，换一个应用场景。验证仅代表你的自评。',
     transfer:'下次尝试给出一个反例。请在上方补充新场景与检验依据。',
     correction:'请写下要更正的前提和依据。这一项会停止推荐，也不算作掌握。'
   })[outcome.value]||'跳过不会影响状态。';
 };
 let aided=false;
 const usedHelp=()=>{
   if(aided)return;
   aided=true;
   for(const x of outcome.options)if(['independent','transfer'].includes(x.value))x.disabled=true;
   if(outcome.selectedOptions[0]?.disabled)outcome.value='';
   $('stNext').textContent='已看过提示或理由。这一轮先练习，下次不看提示再验证。';
 };
 if(previewedDecisions.delete(ref))usedHelp();
 $('stHint').ontoggle=e=>{if(e.target.open)usedHelp()};
 $('stKey').ontoggle=e=>{if(e.target.open&&!form.elements.evidence.value.trim())usedHelp()};
 form.elements.suggest.onchange=()=>{
   const area=$('stPropose');
   area.hidden=!form.elements.suggest.checked;
   if(area.hidden){area.replaceChildren();return}
   const repeat=outcome.value==='again'||outcome.value==='hint';
   area.innerHTML=strategyFields({
     observation:'待检验的教学方式 · '+brief(lesson.topic,100),
     action:repeat?'先对照两个只差一个条件的例子，让我解释判断差异。':'面对一个新场景，先让我预测结果，按需给提示。',
     check:'用同等难度的新题比较两种教法，核对独立完成情况、提示次数和新增错误。'
   });
 };
}
function stopStudio(){
 deskForm('停止本机工作台','<p>已保存的学习卡和反馈会保留。临时对话会随服务关闭而结束。下次可以重新启动工作台。</p>',
   '停止服务',async()=>{
     await api('stop',{confirm:true});
     clearInterval(syncTimer);
     document.removeEventListener('visibilitychange',checkRecords);
     window.removeEventListener('focus',checkRecords);
     $('coachDialog').remove();
     document.querySelector('.shell').innerHTML='<main><h1>工作台已停止</h1><p class="lead">可以关闭本页了。重新启动本机服务即可继续学习。</p></main>';
   });
}
function exportSnapshot(){
 deskForm('导出离线看板','<p>下载包含全部成长记录和证据的私人 HTML。它可以离线查看，不含模型连接、个人目标或原始问答。</p><small>请存到仓库外的私人目录。此文件仅供浏览，不能代替日志备份。</small>',
   '下载看板',async()=>{
     const response=await fetch('/api/export',{headers:{'X-CoGrowth-Session':session},mode:'same-origin',cache:'no-store',redirect:'error'});
     if(!response.ok)throw Error('导出失败，请刷新页面并核对档案。');
     const link=document.createElement('a');
     link.href=URL.createObjectURL(await response.blob());
     link.download='CoGrowth-dashboard.html';
     link.click();
     setTimeout(()=>URL.revokeObjectURL(link.href),30000);
   });
}
document.addEventListener('click',async e=>{
 const target=e.target.closest('button');
 if(!target)return;
 const d=target.dataset;
 if(d.practice)return openPractice(d.practice);
 if(d.strategy)return openFeedback(d.strategy,'agent');
 if(d.change)return openFeedback(d.change,'change');
 if(d.projectTrain){
   const group=shownProjects[d.projectTrain],source=group.items[0].r;
   const evidence=group.items.filter(item=>item.r===source).slice(0,3).map(item=>item.text);
   const prompt='请从下面的工作结果里选一个技术判断，改变一个关键条件，出一道能检验我是否理解的反例题。请先让我回答，别直接给答案。\n'+
     '项目 · '+group.label+'　'+time(source)+'\n'+evidence.join('\n');
   openCoach(prompt,{project:group.label,ref:source.id});
   return;
 }
 if(!d.desk)return;
 switch(d.desk){
   case 'lab':openLab();break;
   case 'power':openPower();break;
   case 'new':openDraft();break;
   case 'decision':openDraft({decision:{}});break;
   case 'saveCase':openDraft(decisionCase);break;
   case 'strategy':openStrategy();break;
   case 'coach':openCoach();break;
   case 'stop':stopStudio();break;
   case 'snapshot':exportSnapshot();break;
   case 'refresh':
     try{await refreshRecords();notifyStudio('已同步本地记录')}
     catch(err){notifyStudio(err.message)}
     break;
   case 'askCard':
   case 'checkCard':{
     if(!active?.learning)return;
     const l=active.learning;
     const prompt=d.desk==='checkCard'?'请找出我可能忽略的一个前提，先问我一个能区分两种情况的反例题，不要直接给答案。':'请根据下面这张学习卡，给我一道不同场景的练习。先让我回答，按需给提示。';
     const level=practicePlan(active);
     const accepted=recent.filter(r=>teaching.get(r.id)===active.id&&['已采纳','有效'].includes(r.state.agent));
     const lastDecision=r=>checks.get(r.id+'-agent').history.at(-1).r.id;
     const strategy=accepted.sort((a,b)=>lastDecision(b).localeCompare(lastDecision(a)))[0];
     const core=active.state.practice==='已澄清'?'更正 · '+practiceHistory(active).at(-1).evidence:'卡片 · '+l.insight;
     openCoach(prompt+'\n主题 · '+l.topic+'\n'+core+'\n练习安排 · '+level.reason+(strategy?'\n我已选择的教法 · '+strategy.agent.action:''));
     break;
   }
 }
});
