'use strict';
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let state,busy=false;
const label=(x,y,s,size=19)=>`<text x="${x}" y="${y}" font-size="${size}">${s}</text>`;
function diagram(type){
 const dot=(x,y,kind,ring=false)=>`<circle cx="${x}" cy="${y}" r="${ring?12:7}" fill="${ring?'none':kind?'#ae553a':'#137b70'}" stroke="${ring?'#172c2b':'none'}" stroke-width="2"/>`;
 const line=(x1,y1,x2,y2,dash=false)=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#172c2b" stroke-width="2" ${dash?'stroke-dasharray="7 6"':''}/>`;
 let v='';
 if(['intro','margin','support','C'].includes(type)){
  v=`<polygon points="230,225 370,30 490,30 350,225" fill="#dcebe0"/>`+line(290,225,430,30)+line(230,225,370,30,true)+line(350,225,490,30,true);
  [[140,75],[205,105],[291.025641,140],[290,60]].forEach(p=>v+=dot(...p,0));
  [[403.846154,150],[485,210],[560,130],[480,70]].forEach(p=>v+=dot(...p,1));
  if(type==='support'){v+=dot(291.025641,140,0,true)+dot(403.846154,150,1,true);v+=label(590,90,'경계 가까이',21)+label(590,125,'활성 제약을 확인',17);}
  else if(type==='C'){v+=dot(380,175,0)+label(580,95,'½‖w‖² + CΣξᵢ',26)+label(580,130,'위반 비용의 상대 무게',17);}
  else v+=label(620,95,'마진 = 2 / ‖w‖',26)+label(620,132,'넓은 띠를 선택한다',17);
  v+=label(34,244,'개념도 · 실제 학습 데이터 아님',12);
 }else if(type==='gamma'){
  [150,455].forEach((x,i)=>{v+=`<circle cx="${x}" cy="130" r="${i?34:95}" fill="#dcebe0" stroke="#137b70" stroke-dasharray="5 5"/>`+dot(x,130,0)+label(x-65,25,i?'큰 gamma':'작은 gamma',20)});
  v+=label(615,103,'exp(−γ‖x−x′‖²)',25)+label(615,141,'거리에 따른 유사도',17)+label(615,176,'개념적 영향 반경',13);
 }else if(type==='scale'){
  v+=line(50,205,390,205)+line(50,205,50,35)+label(90,239,'범위가 큰 특성이 거리 지배',16);
  [[100,130],[190,135],[320,128],[355,140]].forEach(p=>v+=dot(...p,0));
  v+=label(425,135,'→',40)+line(545,205,850,205)+line(545,205,545,35)+label(585,239,'훈련 폴드에서 표준화',16);
  [[610,70],[645,135],[760,160],[800,95]].forEach(p=>v+=dot(...p,0));
 }else if(type==='kernel'){
  v+=`<circle cx="220" cy="130" r="87" fill="none" stroke="#ae553a" stroke-width="3"/>`;
  for(let i=0;i<8;i++){let a=i*Math.PI/4;v+=dot(220+85*Math.cos(a),130+85*Math.sin(a),1)}
  [[210,120],[235,140],[205,147]].forEach(p=>v+=dot(...p,0));
  v+=label(415,100,'직선 하나로 어려운 구조',24)+label(415,142,'K(x, x′) = 다른 공간의 내적',23)+label(415,185,'좌표를 직접 펼치지 않는 커널 트릭',17);
 }else{
  let texts=type==='split'?['원본 분할','개발 데이터 · CV','테스트 잠금']:type==='compare'?['평균 ± 표준편차','훈련–검증 격차','선택 근거']:['예측 / 판단','실제 코드 실행','학생의 설계'];
  texts.forEach((t,i)=>{v+=`<rect x="${30+i*300}" y="70" width="260" height="106" fill="${i===2?'#dcebe0':'#f7f5ee'}" stroke="#a9bdb0"/>`+label(48+i*300,128,t,21);if(i<2)v+=label(297+i*300,132,'→',22)});
  v+=label(35,226,type==='split'?'개발 데이터 내부: 훈련 폴드 fit → 검증 폴드 transform':'선택은 학생이, 검증은 실행으로',16);
 }
 return `<svg viewBox="0 0 930 265" role="img" aria-label="${esc(type)} 개념 설명 그림"><title>${esc(type)} 개념 설명 그림</title>${v}</svg>`;
}
async function action(action,data={}){
 if(busy)return;busy=true;$('status').className='';$('status').textContent=action==='run'||action==='attempt'||action==='finalize'?'실제 계산 중입니다. 창을 유지하세요.':'기록 중…';
 document.querySelectorAll('button').forEach(b=>b.disabled=true);
 try{const res=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':document.querySelector('meta[name="csrf-token"]').content},body:JSON.stringify({action,data})});const body=await res.json();if(!res.ok)throw Error(body.error);state=body;render();$('status').textContent=action==='clarification'?'질문을 기록했습니다. 진행자의 답변을 기다리세요.':'';}
 catch(e){render();$('status').className='error';$('status').textContent=e.message;}
 finally{busy=false;}
}
function render(){
 $('title').textContent=state.title;$('tag').textContent=state.tag;$('script').textContent=state.text;$('takeaway').textContent=state.takeaway||'';
 $('mode').textContent=state.mode==='student'?'학생 세션 · 로컬 저장':`${state.mode.toUpperCase()} · 학생 수행 아님`;
 $('visual').innerHTML=state.diagram?diagram(state.diagram):'';
 $('progress').innerHTML=`<i style="width:${(state.index+1)/state.total*100}%"></i>`;$('progress').setAttribute('aria-valuenow',state.index+1);$('progress').setAttribute('aria-valuemin',1);$('progress').setAttribute('aria-valuemax',state.total);
 $('position').textContent=`${String(state.index+1).padStart(2,'0')} / ${state.total}`;
 $('interaction').innerHTML='';$('output').innerHTML='';
 $('next').hidden=state.index===18;$('next').disabled=!state.can_next;
 $('run').hidden=!state.cell;$('run').disabled=!state.can_run;$('ask').disabled=false;
 if(state.question){
  $('interaction').innerHTML=`<div class="question"><p class="eyebrow">${esc(state.question.id)} · 판단하고 이유 쓰기</p><h2>${esc(state.question.prompt)}</h2>${state.answer?`<p><strong>기록한 답변</strong><br>${esc(state.answer)}</p>`:`<label for="answer">나의 판단과 근거</label><textarea id="answer" rows="3" placeholder="자신의 생각을 입력하세요."></textarea><button id="submitAnswer">답변 기록</button><button id="hint" class="secondary">힌트</button><button id="unsure" class="secondary">모르겠어요 · 힌트 후 다시 생각</button>`}${state.hint?`<p class="hint">힌트: ${esc(state.hint)}</p>`:''}</div>`;
  if(!state.answer){$('submitAnswer').onclick=()=>action('answer',{text:$('answer').value});$('hint').onclick=()=>action('hint');$('unsure').onclick=()=>action('unsure',{text:'모르겠어요'});}
  if(state.feedback&&!state.cell)$('interaction').innerHTML+=`<div class="feedback"><h3>해설 · 답변 후 공개</h3><p>${esc(state.feedback.explanation)}</p><ul>${state.feedback.rubric.map(r=>`<li>${esc(r)}</li>`).join('')}</ul><p class="small">${esc(state.feedback.grading)}</p></div>`;
 }
 if(state.cell){
  $('interaction').insertAdjacentHTML('afterbegin',`<p class="eyebrow">CELLS/CELL${state.cell}.PY · 원본 코드</p><pre><code>${esc(state.code)}</code></pre><section class="code-explanation"><h2>코드 설명</h2><p>${esc(state.theory_link)}</p><ol>${state.code_explanation.map(x=>`<li>${esc(x)}</li>`).join('')}</ol></section>`);
  if(state.result)$('output').innerHTML=`<h2>실제 실행 결과</h2><section class="result-explanation"><h3>실행 숫자로 읽는 결과</h3><p>${esc(state.result_explanation)}</p></section><p class="small">${state.result.elapsed}s · source SHA256 ${esc(state.result.source_sha256.slice(0,16))}…</p><pre>${esc(state.result.stdout)}</pre>${state.result.images.map(n=>`<img src="/outputs/${esc(n)}" alt="셀 ${state.cell} 실제 모델 실행 시각화 ${esc(n)}">`).join('')}`;
 }
 if(state.cell&&state.feedback)$('output').insertAdjacentHTML('beforeend',`<div class="feedback"><h3>예측 확인 · 실제 실행 후 공개</h3><p>${esc(state.feedback.explanation)}</p><ul>${state.feedback.rubric.map(r=>`<li>${esc(r)}</li>`).join('')}</ul><p class="small">${esc(state.feedback.grading)}</p></div>`);
 $('threads').innerHTML=state.clarifications.map(q=>`<h3>추가 질문 #${q.seq}</h3><p>${esc(q.text)}</p><p>${q.reply?esc(q.reply):'진행자 답변 대기 중 · 자동 응답 없음'}</p>`).join('');
 $('continuation').textContent=state.continuation;
 if(state.index===18){
  let table=state.attempts.length?`<h2>내 설계 이력 · 개발 데이터만</h2><div class="tablewrap"><table><thead><tr><th>시도</th><th>kernel</th><th>C</th><th>gamma</th><th>CV 평균 ± SD</th><th>훈련 평균</th></tr></thead><tbody>${state.attempts.map(a=>`<tr><td>${a.id}</td><td>${esc(a.params.kernel)}</td><td>${a.params.C}</td><td>${esc(a.params.gamma)}</td><td>${a.cv_mean.toFixed(4)} ± ${a.cv_std.toFixed(4)}</td><td>${a.train_mean.toFixed(4)}</td></tr>`).join('')}</tbody></table></div>`:'';
  $('interaction').innerHTML=table+(state.final?`<h2>확정된 최종 테스트</h2><pre>${esc(JSON.stringify(state.final,null,2))}</pre><p>${esc(state.reflection)}</p><h2>내보내기와 이메일</h2><p>먼저 서버를 Ctrl+C로 종료하세요. README의 export 명령으로 학번·이름·수신자를 지정해 기록과 이메일 초안을 만듭니다. 파일을 직접 확인한 뒤, 보내기를 원할 때만 별도 send 명령과 정확한 동의 문구를 사용합니다. 제출하지 않아도 로컬 기록은 남습니다.</p>`:`<h2>새 설계 · 자동 입력 없음</h2><div class="fields"><label>kernel<select id="kernel"><option value="">직접 선택</option><option value="linear">linear</option><option value="rbf">rbf</option></select></label><label>C<input id="C" type="number" min="0.001" max="1000" step="any"></label><label class="wide">gamma (linear: not_applicable / rbf: scale 또는 수치)<input id="gamma"></label><label class="wide">선택 이유<textarea id="reason" rows="2"></textarea></label></div><button id="attempt">개발 데이터 CV 실행</button><h2>비교 후 확정 · 테스트는 한 번</h2><label>최종으로 선택한 시도 번호<input type="number" id="chosen" min="1"></label><label>비교 성찰: 무엇을 바꾸었고, CV의 평균·변동·격차를 어떻게 해석했나요?<textarea id="reflection" rows="3"></textarea></label><button id="finalize" ${state.attempts.length<2?'disabled':''}>이 설계 확정 및 최종 평가</button>`);
  if(!state.final){$('attempt').onclick=()=>action('attempt',{kernel:$('kernel').value,C:$('C').value,gamma:$('gamma').value,reason:$('reason').value});$('finalize').onclick=()=>{if(confirm('확정 뒤에는 추가 시도와 테스트 재평가가 잠깁니다. 이 설계로 확정할까요?'))action('finalize',{id:Number($('chosen').value),reflection:$('reflection').value})};}
 }
}
$('next').onclick=()=>action('next');$('run').onclick=()=>action('run');$('ask').onclick=()=>action('clarification',{text:$('clarification').value});
document.addEventListener('keydown',e=>{if(e.key==='ArrowRight'&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)&&state?.can_next)action('next')});
fetch('/api/state').then(r=>{if(!r.ok)throw Error('서버 연결 실패');return r.json()}).then(s=>{state=s;render()}).catch(e=>{$('status').textContent=e.message});
// CLI/agent transitions update this same live panel. Unchanged state never destroys typed drafts.
let polling=false;
setInterval(async()=>{
 if(busy||polling||!state)return;polling=true;
 try{const response=await fetch('/api/state');if(!response.ok)return;const incoming=await response.json();if(!busy&&JSON.stringify(incoming)!==JSON.stringify(state)){state=incoming;render();$('status').textContent='';}}
 catch(_){/* Offline does not alter saved state or invent a successful action. */}
 finally{polling=false;}
},1000);
