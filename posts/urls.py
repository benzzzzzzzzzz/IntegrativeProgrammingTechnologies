from django.urls import path
from .views import UserListCreate, PostListCreate, CommentListCreate, CommentDetailView
from .views import GoogleLogin, PostListCreate

from django.urls import path
from posts.views import NewsFeedView, UserFollowView

from .views import (
    TaskListCreateView, 
    TaskAssignView, 
    TaskShareView,
    UserListCreate, 
    PostListCreate, 
    PostDetailView,
    PostLikeView,      # New
    PostCommentView,   # New
    ProtectedView,
    GoogleLogin
)

urlpatterns = [
    path('users/', UserListCreate.as_view(), name='user-list-create'),
    path('', PostListCreate.as_view(), name='post-list-create'), # GET /posts/
    path('comments/', CommentListCreate.as_view(), name='comment-list-create'),
    path('<int:pk>/', PostDetailView.as_view(), name='post-detail'),
    path('<int:pk>/like/', PostLikeView.as_view(), name='post-like'), # POST /posts/1/like/
    path('<int:pk>/comment/', PostCommentView.as_view(), name='post-comment-create'), # POST /posts/1/comment/
    path('<int:pk>/comments/', PostCommentView.as_view(), name='post-comment-list'), # GET /posts/1/comments/
    path('protected/', ProtectedView.as_view(), name='protected-view'),
    path('feed/', NewsFeedView.as_view(), name='news-feed'),
    path('comments/<int:pk>/', CommentDetailView.as_view(), name='comment-detail'),
    path('tasks/', TaskListCreateView.as_view(), name='task-list-create'), # View all tasks or create a new one
    path('tasks/<int:pk>/assign/', TaskAssignView.as_view(), name='task-assign'), # Assign a specific task to a follower (e.g., tasks/5/assign/)
    path('tasks/<int:pk>/share/', TaskShareView.as_view(), name='task-share'), # Share a task as a post on the Connectly feed (e.g., tasks/5/share/)
    path('users/<int:pk>/follow/', UserFollowView.as_view(), name='user-follow'),
]
