const tasks = [];
function renderTasks() {
    document.getElementById('tasks-json').textContent = JSON.stringify(tasks, null, 2);
}
document.getElementById('add-task').addEventListener('click', ()=>{
    const title = document.getElementById('title').value.trim();
    if(!title) return alert('Title required');
    const due_date = document.getElementById('due_date').value.trim() || null;
    const estimated_hours = parseFloat(document.getElementById('estimated_hours').value) || 0;
    const importance = parseFloat(document.getElementById('importance').value) || 5;
    const deps = document.getElementById('dependencies').value.split(',').map(s=>s.trim()).filter(Boolean);
    const id = title.toLowerCase().replace(/\s+/g,'-') + '-' + (tasks.length+1);
    tasks.push({id, title, due_date, estimated_hours, importance, dependencies: deps});
    renderTasks();
});
document.getElementById('analyze').addEventListener('click', async ()=>{
    const bulk = document.getElementById('bulk').value.trim();
    let payloadTasks = tasks.slice();
    if(bulk){
        try{ const parsed = JSON.parse(bulk); if(Array.isArray(parsed)) payloadTasks = parsed; else alert('Bulk JSON must be an array'); }catch(e){ alert('Invalid JSON'); return; }
    }
    const strategy = document.getElementById('strategy').value;
    const resp = await fetch('/api/tasks/analyze/', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({tasks: payloadTasks, strategy})
    });
    if(!resp.ok){ alert('API error: ' + resp.status); return; }
    const data = await resp.json();
    showResults(data.results);
});
document.getElementById('suggest').addEventListener('click', async ()=>{
    const bulk = document.getElementById('bulk').value.trim();
    let payloadTasks = tasks.slice();
    if(bulk){
        try{ const parsed = JSON.parse(bulk); if(Array.isArray(parsed)) payloadTasks = parsed; else alert('Bulk JSON must be an array'); }catch(e){ alert('Invalid JSON'); return; }
    }
    const strategy = document.getElementById('strategy').value;
    const resp = await fetch('/api/tasks/suggest/?strategy='+encodeURIComponent(strategy)+'&tasks='+encodeURIComponent(JSON.stringify(payloadTasks)));
    if(!resp.ok){ alert('API error: ' + resp.status); return; }
    const data = await resp.json();
    showSuggestions(data.suggestions);
});

function showResults(results){
    const container = document.getElementById('results');
    container.innerHTML = '';
    results.forEach(r=>{
        const div = document.createElement('div');
        div.className = 'task ' + (r.score>=0.7 ? 'high' : (r.score>=0.4 ? 'medium' : 'low'));
        div.innerHTML = `<strong>${r.title || r.id}</strong> — score: ${r.score}<br>
        <small>${r.explanation}</small><br>
        <em>Due: ${r.due_date || '—'} | Effort: ${r.estimated_hours}h | Importance: ${r.importance}</em>`;
        container.appendChild(div);
    });
}
function showSuggestions(sugs){
    const container = document.getElementById('results');
    container.innerHTML = '<h3>Top suggestions</h3>';
    sugs.forEach(s=>{
        const div = document.createElement('div');
        div.className = 'task ' + (s.score>=0.7 ? 'high' : (s.score>=0.4 ? 'medium' : 'low'));
        div.innerHTML = `<strong>${s.title || s.id}</strong> — score: ${s.score}<br>
        <small>Why: ${ (s.why||[]).join(', ') }</small>`;
        container.appendChild(div);
    });
}
renderTasks();