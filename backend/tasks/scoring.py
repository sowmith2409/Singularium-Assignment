from datetime import datetime, timedelta
from math import inf

def detect_circular_dependencies(tasks):
    # tasks: dict id->task dict with 'dependencies' list of ids
    graph = {t['id']: set(t.get('dependencies') or []) for t in tasks.values()}
    visited = {}
    cycle_nodes = set()
    def dfs(node, stack):
        if node in visited:
            return visited[node]
        visited[node] = False
        stack.add(node)
        for nei in graph.get(node, []):
            if nei not in graph:
                continue
            if nei in stack or dfs(nei, stack):
                cycle_nodes.add(node)
                visited[node] = True
        stack.remove(node)
        return visited[node]
    for n in graph:
        dfs(n, set())
    return list(cycle_nodes)

def normalize(x, minv, maxv):
    if maxv == minv:
        return 0.0
    return (x - minv) / (maxv - minv)

def compute_scores(task_list, strategy='smart_balance', weights=None, today=None):
    """Compute priority scores for tasks.

    task_list: list of task dicts. Each task may have:
      id, title, due_date (YYYY-MM-DD), estimated_hours (number), importance (1-10), dependencies (list)
    strategy: one of 'fastest', 'impact', 'deadline', 'smart_balance'
    weights: optional dict to override weights
    """
    if today is None:
        today = datetime.utcnow().date()
    # normalize tasks, ensure ids
    tasks = {}
    for i, t in enumerate(task_list):
        t2 = dict(t)  # copy
        if 'id' not in t2:
            t2['id'] = str(t2.get('title','task')[:10]) + '-' + str(i)
        t2.setdefault('dependencies', [])
        # parse due_date
        due_date = None
        try:
            if 'due_date' in t2 and t2['due_date']:
                due_date = datetime.strptime(t2['due_date'], '%Y-%m-%d').date()
        except Exception:
            due_date = None
        t2['_due_date_parsed'] = due_date
        t2['estimated_hours'] = float(t2.get('estimated_hours') or 0)
        t2['importance'] = float(t2.get('importance') or 5)
        tasks[t2['id']] = t2

    # compute dependents count
    dependents = {tid: 0 for tid in tasks}
    for tid, t in tasks.items():
        for dep in t.get('dependencies') or []:
            if dep in dependents:
                dependents[dep] += 1

    # detect cycles
    cycles = detect_circular_dependencies(tasks)

    # prepare ranges for normalization
    days_list = []
    for t in tasks.values():
        if t['_due_date_parsed'] is None:
            days_list.append(365)
        else:
            days = (t['_due_date_parsed'] - today).days
            days_list.append(days)
    min_days, max_days = min(days_list), max(days_list)
    min_hours = min(t['estimated_hours'] for t in tasks.values()) if tasks else 0
    max_hours = max(t['estimated_hours'] for t in tasks.values()) if tasks else 1
    max_dependents = max(dependents.values()) if dependents else 1

    # default weights
    default_weights = {
        'urgency': 0.35,
        'importance': 0.35,
        'effort': 0.15,
        'dependency': 0.15
    }
    if weights:
        default_weights.update(weights)

    results = []
    for t in tasks.values():
        # urgency: closer due -> higher. Past due gets boosted.
        if t['_due_date_parsed'] is None:
            urgency = 0.2
        else:
            days = (t['_due_date_parsed'] - today).days
            if days < 0:
                # past due: boost between 1.0 and 2.0 depending how overdue up to 30 days
                urgency = 1.0 + min(abs(days)/30.0, 1.0)
            else:
                # normalize inverse: smaller days -> higher urgency
                # map days from [min_days..max_days] to [1..0]
                if max_days == min_days:
                    urgency = 0.5
                else:
                    urgency = 1.0 - normalize(days, min_days, max_days)
                    urgency = max(0.0, min(1.0, urgency))
        importance = max(0.0, min(1.0, t['importance'] / 10.0))
        # effort: lower hours -> higher quick-win score
        effort = 1.0 / (1.0 + t['estimated_hours'])  # in (0,1]
        dependency = dependents.get(t['id'], 0) / max(1, max_dependents)

        # adjust by strategy
        w = dict(default_weights)
        if strategy == 'fastest':
            w['effort'] += 0.4
            w['importance'] -= 0.2
        elif strategy == 'impact':
            w['importance'] += 0.4
            w['effort'] -= 0.2
        elif strategy == 'deadline':
            w['urgency'] += 0.5
            w['importance'] -= 0.2

        # clamp weights to >=0
        for k in w:
            if w[k] < 0: w[k] = 0.0
        total_w = sum(w.values()) or 1.0

        raw_score = (w['urgency']*urgency + w['importance']*importance +
                     w['effort']*effort + w['dependency']*dependency) / total_w

        # penalize tasks in circular deps a bit so user inspects them (we'll add flag)
        if t['id'] in cycles:
            raw_score += 0.25  # boost to draw attention; we'll report cycle

        # cap to 0-1
        score = max(0.0, min(1.0, raw_score))

        explanation = []
        if t['_due_date_parsed']:
            explanation.append(f"Urgency={urgency:.2f}")
        else:
            explanation.append("Urgency=unknown")
        explanation.append(f"Importance={importance:.2f}")
        explanation.append(f"EffortScore={effort:.2f}")
        explanation.append(f"Dependents={dependents.get(t['id'],0)}")

        results.append({
            'id': t['id'],
            'title': t.get('title'),
            'due_date': t.get('due_date'),
            'estimated_hours': t.get('estimated_hours'),
            'importance': t.get('importance'),
            'dependencies': t.get('dependencies'),
            'score': round(score, 4),
            'explanation': '; '.join(explanation),
            'in_cycle': t['id'] in cycles
        })
    # sort
    results.sort(key=lambda x: x['score'], reverse=True)
    return results, cycles
