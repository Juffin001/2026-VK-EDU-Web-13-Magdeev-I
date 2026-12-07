from .sidebar import get_best_users, get_popular_tags


def sidebar(request):
    return {
        "popular_tags": get_popular_tags(),
        "best_users": get_best_users(),
    }