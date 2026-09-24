document.addEventListener("DOMContentLoaded", () => {
  const page = document.getElementById("program-types-page"); if (!page) return;
  const api = page.dataset.apiUrl, orgUrl = page.dataset.organizationsUrl;
  const canAdd = page.dataset.canAdd === "1", canChange = page.dataset.canChange === "1", canDelete = page.dataset.canDelete === "1";
  const body = document.getElementById("program-types-body"), errorBox = document.getElementById("program-types-error");
  const status = document.getElementById("program-type-status"), orgFilter = document.getElementById("program-type-org-filter");
  const form = document.getElementById("program-type-form"), modalEl = document.getElementById("program-type-modal"), modal = modalEl ? new bootstrap.Modal(modalEl) : null;
  const idEl = document.getElementById("program-type-id"), nameEl = document.getElementById("program-type-name"), activeEl = document.getElementById("program-type-active"), orgEl = document.getElementById("program-type-org"), formError = document.getElementById("program-type-form-error");
  let rows = [];
  const csrf = () => document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";
  const esc = v => { const d=document.createElement("div"); d.textContent=v??""; return d.innerHTML; };
  const results = data => Array.isArray(data) ? data : (data.results || []);
  const errText = data => typeof data === "string" ? data : Object.values(data || {}).flat(Infinity).join(" ");
  async function request(url, options={}) { const r=await fetch(url,{credentials:"same-origin",...options,headers:{"Content-Type":"application/json",...options.headers}}); let d={}; try{d=await r.json()}catch{} if(!r.ok) throw new Error(errText(d)||"خطایی رخ داد."); return d; }
  function show(el,msg){ if(!el)return; el.textContent=msg; el.classList.remove("d-none"); } function hide(el){ if(!el)return; el.classList.add("d-none"); el.textContent=""; }
  async function loadOrgs(){ if(!orgUrl)return; const data=results(await request(`${orgUrl}?page_size=100`)); const opts='<option value="">انتخاب کنید</option>'+data.map(o=>`<option value="${o.id}">${esc(o.name)}</option>`).join(""); if(orgEl) orgEl.innerHTML=opts; if(orgFilter) orgFilter.innerHTML='<option value="">همه مجموعه‌ها</option>'+data.map(o=>`<option value="${o.id}">${esc(o.name)}</option>`).join(""); }
  async function load(){ hide(errorBox); const q=new URLSearchParams({page_size:"100"}); if(status.value)q.set("is_active",status.value); if(orgFilter?.value)q.set("organization",orgFilter.value); try{ rows=results(await request(`${api}?${q}`)); render(); }catch(e){show(errorBox,e.message);} }
  function render(){ body.innerHTML=""; if(!rows.length){ body.innerHTML=`<tr><td colspan="${orgUrl?5:4}" class="text-center text-secondary py-4">نوعی ثبت نشده است.</td></tr>`; return; }
    rows.forEach((r,i)=>{ const tr=document.createElement("tr"); tr.dataset.id=r.id; tr.innerHTML=`<td><div class="btn-group btn-group-sm">${canChange?`<button class="btn btn-outline-secondary move-up" ${i===0?"disabled":""}>↑</button><button class="btn btn-outline-secondary move-down" ${i===rows.length-1?"disabled":""}>↓</button>`:`${i+1}`}</div></td>${orgUrl?`<td>${esc(r.organization?.name||"—")}</td>`:""}<td>${esc(r.name)}</td><td>${r.is_active?'<span class="badge text-bg-success">فعال</span>':'<span class="badge text-bg-secondary">غیرفعال</span>'}</td><td class="text-end">${canChange?'<button class="btn btn-sm btn-outline-primary edit-type">ویرایش</button> ':''}${canDelete?'<button class="btn btn-sm btn-outline-danger delete-type">حذف/بایگانی</button>':''}</td>`; body.appendChild(tr); }); }
  async function reorder(){ const payload={ordered_ids:rows.map(r=>r.id)}; if(orgFilter?.value) payload.organization_id=Number(orgFilter.value); else if(orgUrl){ show(errorBox,"برای مرتب‌سازی ابتدا یک مجموعه را انتخاب کنید."); await load(); return; } await request(`${api}reorder/`,{method:"POST",headers:{"X-CSRFToken":csrf()},body:JSON.stringify(payload)}); render(); }
  document.getElementById("create-program-type")?.addEventListener("click",()=>{ form.reset(); idEl.value=""; activeEl.checked=true; if(orgEl)orgEl.disabled=false; hide(formError); modal.show(); });
  body.addEventListener("click",async e=>{ const tr=e.target.closest("tr[data-id]"); if(!tr)return; const idx=rows.findIndex(r=>String(r.id)===tr.dataset.id); const row=rows[idx]; try{
    if(e.target.closest(".edit-type")){ idEl.value=row.id; nameEl.value=row.name; activeEl.checked=row.is_active; if(orgEl){orgEl.value=row.organization.id;orgEl.disabled=true;} hide(formError); modal.show(); }
    else if(e.target.closest(".delete-type")){ if(!confirm(`نوع «${row.name}» حذف/بایگانی شود؟`))return; await request(`${api}${row.id}/`,{method:"DELETE",headers:{"X-CSRFToken":csrf()}}); await load(); }
    else if(e.target.closest(".move-up") && idx>0){ [rows[idx-1],rows[idx]]=[rows[idx],rows[idx-1]]; await reorder(); }
    else if(e.target.closest(".move-down") && idx<rows.length-1){ [rows[idx+1],rows[idx]]=[rows[idx],rows[idx+1]]; await reorder(); }
  }catch(err){show(errorBox,err.message);} });
  form?.addEventListener("submit",async e=>{e.preventDefault();hide(formError); const id=idEl.value; const payload={name:nameEl.value.trim(),is_active:activeEl.checked}; if(!id&&orgEl)payload.organization_id=Number(orgEl.value); try{ await request(id?`${api}${id}/`:api,{method:id?"PATCH":"POST",headers:{"X-CSRFToken":csrf()},body:JSON.stringify(payload)}); modal.hide(); await load(); }catch(err){show(formError,err.message);} });
  status.addEventListener("change",load); orgFilter?.addEventListener("change",load); loadOrgs().then(load).catch(e=>show(errorBox,e.message));
});
