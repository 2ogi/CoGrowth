// Inserted inside the dashboard's closure. All examples and controls stay local.
function openLab(){
  const previous = document.getElementById('cgLab');
  if(previous?.open) return;
  previous?.remove();

  // One fixed ranking per question. Each pair is [valid rank, misleading rank].
  // A rank of 7 means the passage never appears in the adjustable top six.
  const ranks = [
    [1,7],[3,7],[2,5],[1,7],[4,7],[2,6],[1,4],[1,7],[5,7],[1,5],
    [3,7],[7,7],[2,7],[1,3],[6,7],[3,7],[1,4],[2,5],[1,6],[4,5]
  ];
  function evaluate(k, filter){
    const cells = ranks.map(([valid,wrong]) =>
      valid > k ? 'miss' : !filter && wrong <= k ? 'misled' : 'right');
    const count = status => cells.filter(v=>v===status).length;
    return {cells, hit:ranks.length-count('miss'), right:count('right'), wrong:count('misled')};
  }
  const initial = evaluate(2,false);
  const final = evaluate(5,false);
  const rate = value => value*100/ranks.length+'%';
  const dialog = document.createElement('dialog');
  dialog.id='cgLab';
  dialog.setAttribute('aria-labelledby','cgLabTitle');
  dialog.innerHTML = `
    <style>
      #cgLab{width:min(720px,94vw);max-height:92vh;max-height:92dvh;padding:0;overflow:hidden;background:#fff;color:#161827;border:1px solid #e4e6f4;border-radius:20px;box-shadow:0 24px 70px #17193529;font-size:14px;line-height:1.65}
      #cgLab[open]{display:flex;flex-direction:column}
      #cgLab [hidden]{display:none}
      #cgLab .cl-head,#cgLab .cl-foot,#cgLab .cl-row,#cgLab .cl-key{display:flex;align-items:center;justify-content:space-between;gap:12px}
      #cgLab .cl-head,#cgLab .cl-foot{padding:14px 28px;flex-shrink:0}
      #cgLab .cl-head{color:#5158c5;font-size:12px;letter-spacing:.5px;font-weight:600;border-bottom:1px solid #eff0f6}
      #cgLab .cl-head button{width:32px;height:32px;display:grid;place-items:center;border-radius:50%;color:#5d6179}
      #cgLab .cl-head button:hover{background:#f1f2fa}
      #cgLab .cl-foot{border-top:1px solid #e5e6f1}
      #cgLab .cl-foot button{color:#444b72;font-size:13px;padding:8px 0}
      #cgLab .cl-foot button:hover{color:#5259db}
      #cgLab .cl-foot button.cl-primary{padding:9px 18px;font-size:14px;font-weight:600;background:#242742;color:#fff;border-radius:8px}
      #cgLab .cl-foot .cl-primary:hover{background:#5159d5}
      #cgLab .cl-body{overflow-y:auto;overscroll-behavior:contain;padding:22px 28px 25px;scrollbar-width:thin}
      #cgLab h2{font-size:clamp(20px,3vw,25px);line-height:1.38;color:#141629;margin:0 0 8px;letter-spacing:-.4px}
      #cgLab p{margin:0;color:#4e536c}
      #cgLab small{font-size:12px;color:#656a82}
      #cgLab strong{font-weight:600}
      #cgLab .cl-board{background:#f6f7fc;border-radius:14px;margin:17px 0 12px;padding:18px 22px}
      #cgLab .cl-board svg{display:block;width:100%;margin:12px 0 8px}
      #cgLab .cl-scores{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
      #cgLab .cl-scores>div+div{padding-left:17px;border-left:1px solid #dde0ef}
      #cgLab .cl-num{font-size:26px;font-weight:600;letter-spacing:-.8px;line-height:1.3}
      #cgLab .cl-scores>div:nth-child(2) .cl-num{color:#454dc8}
      #cgLab .cl-scores>div:last-child .cl-num{color:#975418}
      #cgLab .cl-key{justify-content:flex-start;flex-wrap:wrap;gap:6px 20px;font-size:12px;color:#515873}
      #cgLab .cl-key i{display:inline-block;width:10px;height:10px;border-radius:3px;vertical-align:0;margin-right:5px}
      #cgLab .cl-predict h3{margin:16px 0 10px;font-size:15px}
      #cgLab .cl-choice{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
      #cgLab .cl-choice button{padding:12px 0;border-radius:9px;border:1px solid #dfe0ef;color:#303756;text-align:center;font-size:14px;font-weight:550}
      #cgLab .cl-choice button:hover{background:#efefff;border-color:#989cec;color:#363dbc}
      #cgLab .cl-controls{margin-top:16px}
      #cgLab .cl-controls input{accent-color:#5259d5;cursor:pointer;margin:0}
      #cgLab .cl-controls label{display:flex;gap:7px;align-items:center;font-size:13px;cursor:pointer}
      #cgLab .cl-controls input[type=range]{width:100%;display:block;height:26px;margin:5px 0 0}
      #cgLab .cl-controls output{color:#424bc8;font-weight:650;font-size:16px}
      #cgLab .cl-scale{display:flex;justify-content:space-between;color:#6b6e82;font-size:12px;padding:0 4px}
      #cgLab .cl-note{padding:14px 16px;margin-top:14px;background:#eff0ff;border-radius:9px;color:#292d6c}
      #cgLab .cl-note p{color:#353a73;margin-top:4px}
      #cgLab .cl-example{margin:15px 0 10px}
      #cgLab .cl-example strong{color:#1f233e}
      #cgLab details{margin:14px 0 0;border-top:1px solid #e8eaf2;padding-top:13px}
      #cgLab summary{font-size:14px;color:#3c409d}
      #cgLab details p{margin-top:9px}
      @media(max-width:540px){
        #cgLab .cl-head,#cgLab .cl-foot{padding:10px 16px}
        #cgLab .cl-body{padding:17px 16px}
        #cgLab .cl-board{padding:15px 12px}
        #cgLab .cl-scores{gap:6px}
        #cgLab .cl-scores>div+div{padding-left:10px}
        #cgLab .cl-num{font-size:23px}
        #cgLab .cl-key{gap:4px 11px}
        #cgLab .cl-choice{gap:6px}
        #cgLab .cl-choice button{padding:10px 0}
        #cgLab .cl-controls .cl-row{flex-wrap:wrap;gap:4px 10px}
      }
    </style>
    <div class="cl-head">
      <span>互动实验　/　检索增强生成（RAG）</span>
      <button type="button" aria-label="关闭实验" id="clClose">
        <svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M5 5l10 10M5 15L15 5"/></svg>
      </button>
    </div>
    <div class="cl-body">
      <h2 id="cgLabTitle">多给模型几段资料，答案会更准吗？</h2>
      <p>固定 20 道题和每题的资料排序。Top-K 表示每题取前 K 段给模型。取到适用原文算命中，答对且有原文支持才得分。</p>
      <div class="cl-controls" hidden>
        <div class="cl-row">
          <label for="clK">每题取 <output id="clValue" for="clK"></output> 段</label>
          <label><input id="clFilter" type="checkbox"> 排除过期片段</label>
        </div>
        <input id="clK" type="range" min="1" max="6" step="1" value="5" aria-label="每题取前几段">
        <div class="cl-scale" aria-hidden="true"><span>1</span><span>2</span><span>3</span><span>4</span><span>5</span><span>6</span></div>
      </div>
      <div class="cl-board">
        <div class="cl-scores" aria-live="polite" aria-atomic="true"></div>
        <svg class="cl-grid" viewBox="0 0 490 96" role="img"></svg>
        <div class="cl-key">
          <span><i style="background:#555bd9"></i>有据答对</span>
          <span><i style="background:#ffd196"></i>命中却误答</span>
          <span><i style="background:#e2e5f1"></i>未命中</span>
        </div>
      </div>
      <div class="cl-predict">
        <small>当前 K = 2，每格代表一道题。题目和位置保持不变。</small>
        <h3>先猜一猜，改成 K = 5 后，答对的题数会怎样？</h3>
        <div class="cl-choice">
          <button type="button">增加</button><button type="button">不变</button><button type="button">减少</button>
        </div>
      </div>
      <div class="cl-results" hidden>
        <div class="cl-note">
          <strong id="clPrediction"></strong>
          <p id="clExplanation"></p>
        </div>
        <p class="cl-example"><strong>看黑框标出的第 7 题。</strong> 第 1 段写着新版支持离线导出，第 4 段是已废止的旧版限制。两段同时出现，模型可能误用旧版。把 K 从 3 调到 4，再试试排除过期片段。</p>
        <small>虚构教学数据。为隔离干扰，假设命中后只要混入旧版就会误答，过滤能准确移除旧版且不补位。真实系统需逐题复测，最佳 K 取决于任务。</small>
        <details>
          <summary>换个场景试试 · 客服机器人</summary>
          <p>同一批 50 道题，旧版命中 35 道、有据答对 32 道。新版命中 42 道、有据答对 31 道。下一步你会怎样区分资料排序和回答环节的问题？</p>
          <details>
            <summary>做完再看思路</summary>
            <p>命中却误答从 3 道增至 11 道。先逐题核对新增干扰和退步项。再固定问题和检索结果，只改变模型读取资料的方式，复测能否减少误答。汇总数本身无法证明是哪一步造成下降。</p>
          </details>
        </details>
      </div>
    </div>
    <div class="cl-foot">
      <button type="button" id="clReset">重置实验</button>
      <small id="clHint">虚构示例 · 仅在本页计算</small>
      <button type="button" id="clSave" class="cl-primary" hidden>存为学习卡</button>
    </div>`;

  const get = selector => dialog.querySelector(selector);
  const slider = get('#clK'), filter = get('#clFilter');
  const symbols = {
    right:'<rect width="43" height="43" rx="8" fill="#555bd9"/><path d="M13 21l6 6 11-12" stroke="white"/>',
    misled:'<rect width="43" height="43" rx="8" fill="#ffd196"/><path d="M15 15l13 13M28 15L15 28" stroke="#874219"/>',
    miss:'<rect width="43" height="43" rx="8" fill="#e2e5f1"/><path d="M15 22h13" stroke="#949ab8"/>'
  };
  const legend = {right:'有据答对',misled:'命中却误答',miss:'未命中'};
  function render(k,exclude){
    const {cells,hit,right,wrong}=evaluate(k,exclude);
    get('#clValue').textContent=k;
    const score=(label,value)=>'<div><small>'+label+'</small><div class="cl-num">'+value+'</div></div>';
    get('.cl-scores').innerHTML=score('命中率',rate(hit))+score('有据答对率',rate(right))+score('命中却误答',wrong+' 题');
    const grid=get('.cl-grid');
    grid.setAttribute('aria-label','共 20 题，命中 '+hit+' 题，有据答对 '+right+' 题，命中却误答 '+wrong+' 题。');
    grid.innerHTML=cells.map((value,i)=>
      '<g transform="translate('+(i%10*49+3)+' '+(Math.floor(i/10)*48+2)+')" fill="none" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'+
      '<title>第 '+(i+1)+' 题 · '+legend[value]+'</title>'+symbols[value]+
      (i===6&&!get('.cl-results').hidden?'<rect x="-1" y="-1" width="45" height="45" rx="9" stroke="#222844" stroke-width="2.5"/>':'')+'</g>').join('');
  }
  function adjust(){
    const k=Number(slider.value);
    render(k,filter.checked);
    const raw=evaluate(k,false);
    get('#clExplanation').textContent=filter.checked
      ? '当前命中 '+raw.hit+' 题。移除过期片段后，避免了 '+raw.wrong+' 道误答，命中数保持不变。'
      : '当前命中 '+raw.hit+' 题，其中 '+raw.wrong+' 道被旧版误导，有据答对 '+raw.right+' 题。';
  }
  function stage(revealed){
    get('.cl-predict').hidden=revealed;
    get('#clHint').hidden=revealed;
    get('.cl-controls').hidden=!revealed;
    get('.cl-results').hidden=!revealed;
    get('#clSave').hidden=!revealed;
    get('.cl-body').scrollTop=0;
  }
  const choices=get('.cl-choice');
  choices.addEventListener('click',event=>{
    const choice=event.target.closest('button');
    if(!choice)return;
    stage(true);
    get('#clPrediction').textContent='你的预测为“'+choice.textContent+'”。K 从 2 调到 5，命中 '+initial.hit+' → '+final.hit+' 题，答对 '+initial.right+' → '+final.right+' 题。';
    adjust();
    slider.focus({preventScroll:true});
  });
  slider.addEventListener('input',adjust);
  filter.addEventListener('change',adjust);
  get('#clReset').onclick=()=>{
    stage(false);
    slider.value=5;
    filter.checked=false;
    dialog.querySelectorAll('details').forEach(el=>el.open=false);
    render(2,false);
    choices.querySelector('button').focus({preventScroll:true});
  };
  get('#clSave').onclick=()=>{
    dialog.close();
    openDraft({
      topic:'Top-K 与证据干扰',
      insight:'检索命中和有据答对要分开测。固定 20 题的虚构实验中，K 从 2 调到 5，命中从 12 增至 18 题，却有 7 题误用旧版，答对从 12 降至 11 题。真实项目需逐题对照验证。',
      question:'同一批 50 题，命中 35 → 42 题，有据答对 32 → 31 题。怎样判断下一步该检查什么？',
      practice:'分别算出命中却误答的题数，再设计一个只改变一项条件的对照实验。',
      tags:['检索评估','AI 应用','证据干扰'],
      steps:['固定问题与资料排序','改变 Top-K','区分未命中与误答','固定检索结果复测']
    });
  };
  get('#clClose').onclick=()=>dialog.close();
  dialog.addEventListener('close',()=>dialog.remove(),{once:true});
  render(2,false);
  document.body.append(dialog);
  dialog.showModal();
}
