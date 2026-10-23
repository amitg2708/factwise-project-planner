import json
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from user import User
from team import Team
from project_board import ProjectBoard

user_service = User()
team_service = Team()
board_service = ProjectBoard()

def _get_body_str(request):
    if request.body:
        return request.body.decode("utf-8")
    return "{}"

# --- User Endpoints ---

@csrf_exempt
def user_create(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = user_service.create_user(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=201)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def user_list(request):
    if request.method != "GET":
        return JsonResponse({"error": "Method not allowed. Use GET."}, status=405)
    try:
        res = user_service.list_users()
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def user_describe(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = user_service.describe_user(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def user_update(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = user_service.update_user(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def user_teams(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = user_service.get_user_teams(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

# --- Team Endpoints ---

@csrf_exempt
def team_create(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = team_service.create_team(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=201)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def team_list(request):
    if request.method != "GET":
        return JsonResponse({"error": "Method not allowed. Use GET."}, status=405)
    try:
        res = team_service.list_teams()
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def team_describe(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = team_service.describe_team(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def team_update(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = team_service.update_team(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def team_add_users(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = team_service.add_users_to_team(_get_body_str(request))
        return HttpResponse(res or "{}", content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def team_remove_users(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = team_service.remove_users_from_team(_get_body_str(request))
        return HttpResponse(res or "{}", content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def team_users(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = team_service.list_team_users(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

# --- Board Endpoints ---

@csrf_exempt
def board_create(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = board_service.create_board(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=201)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def board_close(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = board_service.close_board(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def board_add_task(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = board_service.add_task(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=201)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def board_update_task_status(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = board_service.update_task_status(_get_body_str(request))
        return HttpResponse(res or "{}", content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def board_list(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = board_service.list_boards(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)

@csrf_exempt
def board_export(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed. Use POST."}, status=405)
    try:
        res = board_service.export_board(_get_body_str(request))
        return HttpResponse(res, content_type="application/json", status=200)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)
