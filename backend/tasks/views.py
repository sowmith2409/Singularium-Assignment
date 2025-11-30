import json
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from .scoring import compute_scores

@csrf_exempt
def analyze_tasks(request):
    if request.method != 'POST':
        return HttpResponseBadRequest(json.dumps({'error': 'POST required'}), content_type='application/json')
    try:
        body = json.loads(request.body.decode('utf-8'))
    except Exception:
        return HttpResponseBadRequest(json.dumps({'error': 'invalid json'}), content_type='application/json')
    tasks = body.get('tasks') or body.get('data') or body
    # tasks might be a dict or list
    if isinstance(tasks, dict) and 'tasks' in tasks:
        tasks = tasks['tasks']
    if not isinstance(tasks, list):
        return HttpResponseBadRequest(json.dumps({'error': 'expected a list of tasks under key "tasks" or raw list'}), content_type='application/json')
    strategy = body.get('strategy', 'smart_balance')
    weights = body.get('weights')
    results, cycles = compute_scores(tasks, strategy=strategy, weights=weights)
    return JsonResponse({'results': results, 'cycles': cycles}, safe=False)

def suggest_tasks(request):
    # GET - return top 3 suggestions
    # optional query param strategy
    strategy = request.GET.get('strategy', 'smart_balance')
    # For simplicity, read tasks from query param 'tasks' as JSON encoded, or return error
    tasks_param = request.GET.get('tasks')
    if not tasks_param:
        return JsonResponse({'error': 'Please supply tasks as JSON in ?tasks=[...] query parameter'}, status=400)
    try:
        tasks = json.loads(tasks_param)
    except Exception:
        return JsonResponse({'error': 'invalid tasks json'}, status=400)
    results, cycles = compute_scores(tasks, strategy=strategy)
    top3 = results[:3]
    # add human-readable explanations
    suggestions = []
    for r in top3:
        reasons = []
        if r['in_cycle']:
            reasons.append('Part of circular dependency — investigate')
        if r['due_date']:
            reasons.append('Close to or past due date')
        if r['estimated_hours'] is not None and float(r['estimated_hours']) <= 2:
            reasons.append('Quick win (low effort)')
        if float(r.get('importance') or 5) >= 8:
            reasons.append('High importance')
        suggestions.append({
            'id': r['id'],
            'title': r['title'],
            'score': r['score'],
            'why': reasons or ['Recommended based on composite score']
        })
    return JsonResponse({'suggestions': suggestions, 'cycles': cycles})